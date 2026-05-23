print("TBD")
#!/usr/bin/env python3

import argparse
import io
import lzma
import shutil
import struct
import subprocess
import sys
import tarfile
from pathlib import Path

CHALLENGE_EXTENT1_LEN = 448454
CHALLENGE_EXTENT2_OFFSET = 1627857798
CHALLENGE_EXTENT2_LEN = 1276


def read_nested_member(
    outer_archive: Path, inner_tar_name: str, member_name: str
) -> bytes:
    with tarfile.open(outer_archive, "r:*") as outer:
        inner_file = outer.extractfile(inner_tar_name)
        if inner_file is None:
            raise FileNotFoundError(f"missing {inner_tar_name} in {outer_archive}")

        inner_bytes = inner_file.read()
        with tarfile.open(fileobj=io.BytesIO(inner_bytes), mode="r:*") as inner:
            member_file = inner.extractfile(member_name)
            if member_file is None:
                raise FileNotFoundError(f"missing {member_name} in {inner_tar_name}")
            return member_file.read()


def iter_xz_chunks(xz_bytes: bytes, chunk_size: int = 1024 * 1024):
    with lzma.LZMAFile(io.BytesIO(xz_bytes)) as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                return
            yield chunk


def parse_part1_length(data: bytes) -> int | None:
    pos = 0
    while pos + 8 <= len(data):
        size = struct.unpack(">I", data[pos : pos + 4])[0]
        atom_type = data[pos + 4 : pos + 8]
        if size < 8:
            raise ValueError(f"invalid atom size {size} at offset {pos}")
        if atom_type == b"mdat":
            return pos + size
        if pos + size > len(data):
            return None
        pos += size
    return None


def extract_part1(xz_bytes: bytes) -> bytes:
    tail = b""
    stream_offset = 0
    start_offset = None
    target_length = None
    recovered = bytearray()

    for chunk in iter_xz_chunks(xz_bytes):
        combined = tail + chunk

        if start_offset is None:
            idx = combined.find(b"ftyp")
            if idx != -1:
                ftyp_pos = stream_offset - len(tail) + idx
                start_offset = ftyp_pos - 4
                if start_offset < 0:
                    raise ValueError("found ftyp too close to stream start")

        if start_offset is not None:
            chunk_start = max(0, start_offset - stream_offset)
            if chunk_start < len(chunk):
                recovered.extend(chunk[chunk_start:])

            if target_length is None and len(recovered) >= 128:
                target_length = parse_part1_length(recovered)

            if target_length is not None and len(recovered) >= target_length:
                return bytes(recovered[:target_length])

        stream_offset += len(chunk)
        tail = combined[-32:]

    raise RuntimeError("failed to recover MP4 head/mdat chunk from ceph-1")


def extract_fixed_extent1(xz_bytes: bytes) -> bytes:
    tail = b""
    stream_offset = 0
    start_offset = None
    recovered = bytearray()

    for chunk in iter_xz_chunks(xz_bytes):
        combined = tail + chunk

        if start_offset is None:
            idx = combined.find(b"ftyp")
            if idx != -1:
                ftyp_pos = stream_offset - len(tail) + idx
                start_offset = ftyp_pos - 4
                if start_offset < 0:
                    raise ValueError("found ftyp too close to stream start")

        if start_offset is not None:
            chunk_start = max(0, start_offset - stream_offset)
            if chunk_start < len(chunk):
                recovered.extend(chunk[chunk_start:])
            if len(recovered) >= CHALLENGE_EXTENT1_LEN:
                return bytes(recovered[:CHALLENGE_EXTENT1_LEN])

        stream_offset += len(chunk)
        tail = combined[-32:]

    raise RuntimeError("failed to recover fixed first extent from ceph-1")


def looks_like_moov_window(window: bytes, moov_idx: int) -> bool:
    if moov_idx < 4:
        return False

    size = struct.unpack(">I", window[moov_idx - 4 : moov_idx])[0]
    if size < 8 or size > 4 * 1024 * 1024:
        return False

    return b"mvhd" in window[moov_idx : moov_idx + 96]


def extract_part2(xz_bytes: bytes) -> bytes:
    tail = b""
    stream_offset = 0
    start_offset = None
    target_length = None
    recovered = bytearray()

    for chunk in iter_xz_chunks(xz_bytes):
        combined = tail + chunk

        if start_offset is None:
            search_from = 0
            while True:
                idx = combined.find(b"moov", search_from)
                if idx == -1:
                    break
                if looks_like_moov_window(combined, idx):
                    moov_pos = stream_offset - len(tail) + idx
                    start_offset = moov_pos - 4
                    target_length = struct.unpack(">I", combined[idx - 4 : idx])[0]
                    break
                search_from = idx + 1

        if start_offset is not None:
            chunk_start = max(0, start_offset - stream_offset)
            if chunk_start < len(chunk):
                recovered.extend(chunk[chunk_start:])

            if len(recovered) >= target_length:
                atom = bytes(recovered[:target_length])
                if b"mvhd" not in atom or b"trak" not in atom or b"stco" not in atom:
                    raise RuntimeError("candidate moov atom failed validation")
                return atom

        stream_offset += len(chunk)
        tail = combined[-256:]

    raise RuntimeError("failed to recover moov chunk from ceph-2")


def extract_stream_slice(xz_bytes: bytes, start_offset: int, length: int) -> bytes:
    stream_offset = 0
    recovered = bytearray()

    for chunk in iter_xz_chunks(xz_bytes):
        chunk_end = stream_offset + len(chunk)
        if chunk_end <= start_offset:
            stream_offset = chunk_end
            continue

        take_start = max(0, start_offset - stream_offset)
        take_end = min(len(chunk), start_offset + length - stream_offset)
        if take_start < take_end:
            recovered.extend(chunk[take_start:take_end])
            if len(recovered) >= length:
                return bytes(recovered[:length])

        stream_offset = chunk_end

    raise RuntimeError(
        f"failed to recover slice at offset {start_offset} with length {length}"
    )


def write_archive_listing(outer_archive: Path, output_path: Path) -> None:
    with (
        tarfile.open(outer_archive, "r:*") as outer,
        output_path.open("w", encoding="utf-8") as handle,
    ):
        handle.write(f"{outer_archive.name}\n")
        for member in outer.getmembers():
            handle.write(f"  {member.name}\n")

        for inner_name in ("give1.tar", "give2.tar", "give3.tar"):
            handle.write(f"\n[{inner_name}]\n")
            inner_file = outer.extractfile(inner_name)
            if inner_file is None:
                raise FileNotFoundError(f"missing {inner_name} in {outer_archive}")

            inner_bytes = inner_file.read()
            with tarfile.open(fileobj=io.BytesIO(inner_bytes), mode="r:*") as inner:
                for member in inner.getmembers():
                    handle.write(f"  {member.name}\n")


def maybe_extract_frame(media_path: Path, frame_path: Path) -> bool:
    if shutil.which("ffmpeg") is None:
        return False

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(media_path),
        "-frames:v",
        "1",
        str(frame_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0 and frame_path.exists()


def solve(outer_archive: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    ceph1_xz = read_nested_member(outer_archive, "give1.tar", "give1/ceph-1.img.xz")
    ceph2_xz = read_nested_member(outer_archive, "give2.tar", "give2/ceph-2.img.xz")

    try:
        part1 = extract_part1(ceph1_xz)
        part2 = extract_part2(ceph2_xz)
    except RuntimeError:
        part1 = extract_fixed_extent1(ceph1_xz)
        part2 = extract_stream_slice(
            ceph2_xz, CHALLENGE_EXTENT2_OFFSET, CHALLENGE_EXTENT2_LEN
        )

    (output_dir / "part1.bin").write_bytes(part1)
    (output_dir / "part2.bin").write_bytes(part2)

    testfile_path = output_dir / "testfile.bmp"
    testfile_path.write_bytes(part1 + part2)

    write_archive_listing(outer_archive, output_dir / "archive-file-list.txt")
    maybe_extract_frame(testfile_path, output_dir / "testfile-frame.png")

    return testfile_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recover the hidden MP4 (named testfile.bmp)"
    )
    parser.add_argument(
        "archive",
        nargs="?",
        default="personalnasbackup.tar.xz",
        help="path to the outer challenge archive",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default="solved_output",
        help="directory where recovered files will be written",
    )
    args = parser.parse_args()

    archive = Path(args.archive)
    output_dir = Path(args.output_dir)

    if not archive.is_file():
        print(f"error: archive not found: {archive}", file=sys.stderr)
        return 1

    try:
        media_path = solve(archive, output_dir)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Recovered media: {media_path}")
    print(f"Recovered size: {media_path.stat().st_size} bytes")

    frame_path = output_dir / "testfile-frame.png"
    if frame_path.exists():
        print(f"First frame: {frame_path}")

    print(f"Archive listing: {output_dir / 'archive-file-list.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
