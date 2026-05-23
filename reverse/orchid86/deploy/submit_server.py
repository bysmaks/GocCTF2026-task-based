from __future__ import annotations

import argparse
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PUBLIC_ROOT = ROOT / "public"
DEPLOY_ROOT = ROOT
DEFAULT_TOKEN = "FRV-8841-RECERT"
DEFAULT_FLAG = "GOCTF{orchid86_dev_checker_flag}"

BANNER = """ORCHID-86 transcript checker

Expected transcript format:
- plain text
- one command per line
- UTF-8 or ASCII
- blank lines are ignored
- lines starting with # are ignored
- finish interactive input with a single line: EOF

BEGIN TRANSCRIPT
"""


def default_mame_bin() -> Path:
    candidates = [
        PUBLIC_ROOT / "mame" / "mame.exe",
        PUBLIC_ROOT / "mame" / "mame",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("missing public/mame binary")


def windows_to_wsl_path(path: Path) -> str:
    resolved = path.resolve()
    drive = resolved.drive.rstrip(":").lower()
    tail = resolved.as_posix().split(":", 1)[-1]
    if drive:
        return f"/mnt/{drive}{tail}"
    return resolved.as_posix()


def lint_transcript(transcript: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, str(DEPLOY_ROOT / "solve_transcript_lint.py"), str(transcript)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return False, (proc.stdout + proc.stderr).strip()
    return True, proc.stdout.strip()


def contains_token(text: str, token: str) -> bool:
    normalized = re.sub(r"\[:[^\]]*\]", "", text)
    normalized = re.sub(r"\s+", "", normalized)
    normalized = normalized.upper()
    needle = f"REVIEWTOKEN:{token}".replace(" ", "").upper()
    return needle in normalized


def run_mame(transcript: Path, token: str, seconds: int, wsl_distro: str) -> tuple[bool, str]:
    mame_bin = default_mame_bin().resolve()
    env = os.environ.copy()
    env["SDL_VIDEODRIVER"] = "dummy"
    env["SDL_AUDIODRIVER"] = "dummy"
    env["ORCHID86_TRANSCRIPT"] = str(transcript.resolve())

    rompath = (PUBLIC_ROOT / "roms").resolve()
    replay = (DEPLOY_ROOT / "mame_replay.lua").resolve()

    with tempfile.TemporaryDirectory(prefix="orchid86-submit-") as tmp:
        if os.name == "nt" and mame_bin.suffix.lower() != ".exe":
            tmp_path = Path(tmp).resolve()
            cmd = " ".join(
                [
                    shlex.quote(windows_to_wsl_path(mame_bin)),
                    "orchid86",
                    "-log",
                    "-rompath",
                    shlex.quote(windows_to_wsl_path(rompath)),
                    "-skip_gameinfo",
                    "-seconds_to_run",
                    str(seconds),
                    "-nothrottle",
                    "-sound",
                    "none",
                    "-video",
                    "none",
                    "-autoboot_delay",
                    "1",
                    "-autoboot_script",
                    shlex.quote(windows_to_wsl_path(replay)),
                ]
            )
            shell_cmd = " && ".join(
                [
                    f"cd {shlex.quote(windows_to_wsl_path(tmp_path))}",
                    f"export SDL_VIDEODRIVER=dummy",
                    f"export SDL_AUDIODRIVER=dummy",
                    f"export ORCHID86_TRANSCRIPT={shlex.quote(windows_to_wsl_path(transcript))}",
                    cmd,
                ]
            )
            proc = subprocess.run(
                ["wsl", "-d", wsl_distro, "bash", "-lc", shell_cmd],
                capture_output=True,
                text=True,
                check=False,
            )
        else:
            proc = subprocess.run(
                [
                    str(mame_bin),
                    "orchid86",
                    "-log",
                    "-rompath",
                    str(rompath),
                    "-skip_gameinfo",
                    "-seconds_to_run",
                    str(seconds),
                    "-nothrottle",
                    "-sound",
                    "none",
                    "-video",
                    "none",
                    "-autoboot_delay",
                    "1",
                    "-autoboot_script",
                    str(replay),
                ],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
        text = proc.stdout + proc.stderr
        error_log = Path(tmp) / "error.log"
        if error_log.exists():
            text = error_log.read_text(encoding="utf-8", errors="ignore") + text
        if proc.returncode != 0:
            return False, text
        return contains_token(text, token), text


def receive_transcript(conn: socket.socket) -> str:
    conn.sendall(BANNER.encode("utf-8"))
    chunks: list[str] = []
    fp = conn.makefile("r", encoding="utf-8", newline=None)
    for line in fp:
        if line.rstrip("\r\n") == "EOF":
            break
        chunks.append(line)
    return "".join(chunks)


def handle_client(
    conn: socket.socket,
    addr: tuple[str, int],
    seconds: int,
    token: str,
    wsl_distro: str,
) -> None:
    try:
        transcript_text = receive_transcript(conn)
        if not transcript_text.strip():
            conn.sendall(b"ERR empty transcript\n")
            return

        with tempfile.TemporaryDirectory(prefix="orchid86-client-") as tmp:
            transcript = Path(tmp) / "solve.txt"
            transcript.write_text(transcript_text, encoding="utf-8")

            ok, lint_msg = lint_transcript(transcript)
            if not ok:
                conn.sendall(f"ERR lint failed\n{lint_msg}\n".encode("utf-8", errors="replace"))
                return

            ok, mame_output = run_mame(transcript, token, seconds, wsl_distro)
            if not ok:
                tail = "\n".join(mame_output.splitlines()[-25:])
                conn.sendall(f"ERR transcript invalid\n{tail}\n".encode("utf-8", errors="replace"))
                return

            flag = os.getenv("ORCHID86_FLAG", DEFAULT_FLAG)
            conn.sendall(f"OK transcript valid\nFLAG {flag}\n".encode("utf-8"))
    except Exception as exc:  # pragma: no cover - deployment path
        conn.sendall(f"ERR internal failure\n{exc}\n".encode("utf-8", errors="replace"))
    finally:
        conn.close()


def serve(host: str, port: int, seconds: int, token: str, wsl_distro: str) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(8)
        print(f"ORCHID-86 submit server listening on {host}:{port}")
        while True:
            conn, addr = server.accept()
            print(f"[+] {addr[0]}:{addr[1]}")
            handle_client(conn, addr, seconds, token, wsl_distro)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the ORCHID-86 TCP transcript checker.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=31337)
    parser.add_argument("--seconds", type=int, default=35)
    parser.add_argument("--expect-token", default=DEFAULT_TOKEN)
    parser.add_argument("--wsl-distro", default=os.getenv("ORCHID86_WSL_DISTRO", "android"))
    args = parser.parse_args()

    serve(args.host, args.port, args.seconds, args.expect_token, args.wsl_distro)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
