#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import random
import socket
import struct
import time
from dataclasses import dataclass
from pathlib import Path


SITE_HOST = "portal.nimbusdrive.local"
SERVER_NAME = "NimbusDrive Gateway"
CLIENT_IP = "10.24.8.51"
SERVER_IP = "10.24.8.20"
CLIENT_MAC = "00:16:3E:51:33:10"
SERVER_MAC = "52:54:00:12:44:31"
CLIENT_MSS = 1360
SERVER_MSS = 1420
ACK_EVERY = 8
EXFIL_CHUNK_SIZE = 24

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/123.0.0.0 Safari/537.36",
]


def checksum(data: bytes) -> int:
    if len(data) % 2 == 1:
        data += b"\x00"
    words = struct.unpack(f"!{len(data) // 2}H", data)
    total = sum(words)
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def ip_to_bytes(ip: str) -> bytes:
    return socket.inet_aton(ip)


def mac_to_bytes(mac: str) -> bytes:
    return bytes(int(x, 16) for x in mac.split(":"))


def build_ethernet(src_mac: str, dst_mac: str, payload: bytes) -> bytes:
    return mac_to_bytes(dst_mac) + mac_to_bytes(src_mac) + struct.pack("!H", 0x0800) + payload


def build_ipv4(src_ip: str, dst_ip: str, payload: bytes, ident: int) -> bytes:
    version_ihl = (4 << 4) | 5
    total_len = 20 + len(payload)
    flags_fragment = 0x4000
    ip_header = struct.pack(
        "!BBHHHBBH4s4s",
        version_ihl,
        0,
        total_len,
        ident & 0xFFFF,
        flags_fragment,
        64,
        6,
        0,
        ip_to_bytes(src_ip),
        ip_to_bytes(dst_ip),
    )
    hdr_checksum = checksum(ip_header)
    return struct.pack(
        "!BBHHHBBH4s4s",
        version_ihl,
        0,
        total_len,
        ident & 0xFFFF,
        flags_fragment,
        64,
        6,
        hdr_checksum,
        ip_to_bytes(src_ip),
        ip_to_bytes(dst_ip),
    ) + payload


def build_tcp(
    src_ip: str,
    dst_ip: str,
    src_port: int,
    dst_port: int,
    seq: int,
    ack: int,
    flags: int,
    payload: bytes,
    window: int = 64240,
) -> bytes:
    offset_reserved_flags = (5 << 12) | (flags & 0x1FF)
    tcp_header = struct.pack(
        "!HHIIHHHH",
        src_port,
        dst_port,
        seq & 0xFFFFFFFF,
        ack & 0xFFFFFFFF,
        offset_reserved_flags,
        window,
        0,
        0,
    )
    pseudo_header = struct.pack(
        "!4s4sBBH",
        ip_to_bytes(src_ip),
        ip_to_bytes(dst_ip),
        0,
        6,
        len(tcp_header) + len(payload),
    )
    tcp_checksum = checksum(pseudo_header + tcp_header + payload)
    return struct.pack(
        "!HHIIHHHH",
        src_port,
        dst_port,
        seq & 0xFFFFFFFF,
        ack & 0xFFFFFFFF,
        offset_reserved_flags,
        window,
        tcp_checksum,
        0,
    )


class PcapWriter:
    def __init__(self, path: Path):
        self.path = path
        self.fp = path.open("wb")
        self.fp.write(struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 0xFFFF, 1))

    def write_packet(self, ts: float, frame: bytes) -> None:
        ts_sec = int(ts)
        ts_usec = int((ts - ts_sec) * 1_000_000)
        self.fp.write(struct.pack("<IIII", ts_sec, ts_usec, len(frame), len(frame)))
        self.fp.write(frame)

    def close(self) -> None:
        self.fp.close()


@dataclass
class Request:
    method: str
    path: str
    headers: dict[str, str]
    body: bytes = b""

    def as_http(self, host: str) -> bytes:
        lines = [
            f"{self.method} {self.path} HTTP/1.1",
            f"Host: {host}",
            "Connection: close",
        ]
        for key, value in self.headers.items():
            lines.append(f"{key}: {value}")
        if self.body:
            lines.append(f"Content-Length: {len(self.body)}")
        lines.extend(["", ""])
        return "\r\n".join(lines).encode("ascii") + self.body


@dataclass
class Response:
    status: int
    reason: str
    headers: dict[str, str]
    body: bytes = b""

    def as_http(self) -> bytes:
        lines = [
            f"HTTP/1.1 {self.status} {self.reason}",
            f"Server: {SERVER_NAME}",
            "Connection: close",
        ]
        for key, value in self.headers.items():
            lines.append(f"{key}: {value}")
        lines.append(f"Content-Length: {len(self.body)}")
        lines.extend(["", ""])
        return "\r\n".join(lines).encode("ascii") + self.body


@dataclass
class Exchange:
    label: str
    request: Request
    response: Response


@dataclass
class MultipartFile:
    field_name: str
    filename: str
    content_type: str
    data: bytes


def json_bytes(payload: object) -> bytes:
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def ascii_token(length: int) -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(random.choice(alphabet) for _ in range(length))


def guess_content_type(path: Path) -> str:
    content_type, _ = mimetypes.guess_type(path.name)
    return content_type or "application/octet-stream"


def slugify(name: str) -> str:
    slug = []
    for char in name.lower():
        if char.isalnum():
            slug.append(char)
        else:
            slug.append("-")
    compact = "".join(slug).strip("-")
    while "--" in compact:
        compact = compact.replace("--", "-")
    return compact or "asset"


def chunk_bytes(data: bytes, size: int) -> list[bytes]:
    if not data:
        return [b""]
    return [data[i : i + size] for i in range(0, len(data), size)]


def build_multipart_body(
    boundary: str,
    fields: list[tuple[str, str]],
    files: list[MultipartFile] | None = None,
) -> bytes:
    files = files or []
    buffer = bytearray()
    for name, value in fields:
        buffer.extend(f"--{boundary}\r\n".encode("ascii"))
        buffer.extend(
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("ascii")
        )
        buffer.extend(value.encode("utf-8"))
        buffer.extend(b"\r\n")

    for file_part in files:
        buffer.extend(f"--{boundary}\r\n".encode("ascii"))
        buffer.extend(
            (
                f'Content-Disposition: form-data; name="{file_part.field_name}"; '
                f'filename="{file_part.filename}"\r\n'
            ).encode("utf-8")
        )
        buffer.extend(f"Content-Type: {file_part.content_type}\r\n\r\n".encode("ascii"))
        buffer.extend(file_part.data)
        buffer.extend(b"\r\n")

    buffer.extend(f"--{boundary}--\r\n".encode("ascii"))
    return bytes(buffer)


def html_page() -> bytes:
    return (
        b"<!doctype html><html><head><title>NimbusDrive</title></head><body>"
        b"<h1>NimbusDrive</h1><p>Secure workspace portal.</p></body></html>"
    )


def app_js() -> bytes:
    return (
        b'window.portalBoot={env:"prod",version:"2026.4.2"};'
        b'window.routeHints=["/api/session","/api/files","/api/activity"];'
    )


def build_json_exchange(
    label: str,
    method: str,
    path: str,
    request_payload: object | None,
    response_payload: object,
    status: int = 200,
    reason: str = "OK",
) -> Exchange:
    body = b""
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json",
        "Cookie": f"nd_session={ascii_token(24)}",
    }
    if request_payload is not None:
        body = json_bytes(request_payload)
        headers["Content-Type"] = "application/json"

    request = Request(method=method, path=path, headers=headers, body=body)
    response = Response(
        status=status,
        reason=reason,
        headers={"Content-Type": "application/json"},
        body=json_bytes(response_payload),
    )
    return Exchange(label=label, request=request, response=response)


def build_asset_upload_exchange(attachment_path: Path, slot: int) -> Exchange:
    file_data = attachment_path.read_bytes()
    boundary = f"----WebKitFormBoundary{ascii_token(16)}"
    body = build_multipart_body(
        boundary,
        fields=[
            ("workspace", "finance"),
            ("folder", "quarterly-uploads"),
            ("note", f"uploaded via web portal slot {slot}"),
        ],
        files=[
            MultipartFile(
                field_name="file",
                filename=attachment_path.name,
                content_type=guess_content_type(attachment_path),
                data=file_data,
            )
        ],
    )
    request = Request(
        method="POST",
        path="/api/files/upload",
        headers={
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/json",
            "Origin": f"http://{SITE_HOST}",
            "Referer": f"http://{SITE_HOST}/app/files",
            "Cookie": f"nd_session={ascii_token(24)}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        body=body,
    )
    response = Response(
        status=201,
        reason="Created",
        headers={"Content-Type": "application/json"},
        body=json_bytes(
            {
                "ok": True,
                "uploadId": f"upl-{slot:02d}-{ascii_token(6)}",
                "storedAs": slugify(attachment_path.name),
                "bytes": len(file_data),
            }
        ),
    )
    return Exchange(label=f"upload:{attachment_path.name}", request=request, response=response)


def build_asset_download_exchange(attachment_path: Path, slot: int) -> Exchange:
    file_data = attachment_path.read_bytes()
    asset_id = f"asset-{slot:02d}-{slugify(attachment_path.stem)}"
    request = Request(
        method="GET",
        path=f"/api/files/{asset_id}/download?disposition=attachment",
        headers={
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "*/*",
            "Cookie": f"nd_session={ascii_token(24)}",
        },
        body=b"",
    )
    response = Response(
        status=200,
        reason="OK",
        headers={
            "Content-Type": guess_content_type(attachment_path),
            "Content-Disposition": f'attachment; filename="{attachment_path.name}"',
        },
        body=file_data,
    )
    return Exchange(label=f"download:{attachment_path.name}", request=request, response=response)


def build_head_exchange(attachment_path: Path | None, slot: int | None) -> Exchange:
    if attachment_path is not None and slot is not None:
        asset_id = f"asset-{slot:02d}-{slugify(attachment_path.stem)}"
        metadata_path = f"/api/files/{asset_id}/metadata"
        response_headers = {
            "Content-Type": "application/json",
            "ETag": f'"{ascii_token(12)}"',
            "X-Preview-State": "ready",
            "X-Asset-Name": attachment_path.name,
        }
    else:
        metadata_path = "/api/files/recent/metadata"
        response_headers = {
            "Content-Type": "application/json",
            "ETag": f'"{ascii_token(12)}"',
            "X-Preview-State": "ready",
        }

    request = Request(
        method="HEAD",
        path=metadata_path,
        headers={
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "*/*",
            "Cookie": f"nd_session={ascii_token(24)}",
        },
        body=b"",
    )
    response = Response(
        status=200,
        reason="OK",
        headers=response_headers,
        body=b"",
    )
    return Exchange(label="head:metadata", request=request, response=response)


def build_base_exchanges(attachment_dir: Path) -> list[Exchange]:
    attachments = sorted(path for path in attachment_dir.iterdir() if path.is_file())
    if not attachments:
        raise SystemExit(f"No attachments found in {attachment_dir}")

    transfer_builders = [build_asset_upload_exchange, build_asset_download_exchange, build_asset_upload_exchange]
    transfer_exchanges: list[Exchange] = []
    download_target: tuple[Path | None, int | None] = (None, None)
    for slot, attachment in enumerate(attachments, start=1):
        builder = transfer_builders[(slot - 1) % len(transfer_builders)]
        if builder is build_asset_download_exchange and download_target == (None, None):
            download_target = (attachment, slot)
        transfer_exchanges.append(builder(attachment, slot))

    exchanges = [
        Exchange(
            label="landing",
            request=Request(
                method="GET",
                path="/",
                headers={
                    "User-Agent": random.choice(USER_AGENTS),
                    "Accept": "text/html,application/xhtml+xml",
                },
            ),
            response=Response(
                status=200,
                reason="OK",
                headers={"Content-Type": "text/html; charset=utf-8"},
                body=html_page(),
            ),
        ),
        Exchange(
            label="static:app.js",
            request=Request(
                method="GET",
                path="/static/app.js",
                headers={
                    "User-Agent": random.choice(USER_AGENTS),
                    "Accept": "*/*",
                    "Referer": f"http://{SITE_HOST}/",
                },
            ),
            response=Response(
                status=200,
                reason="OK",
                headers={"Content-Type": "application/javascript"},
                body=app_js(),
            ),
        ),
        build_json_exchange(
            label="auth:login",
            method="POST",
            path="/api/auth/login",
            request_payload={"email": "olivia@nimbus.local", "password": "Summer2026!"},
            response_payload={"ok": True, "role": "ops_manager", "workspace": "finance"},
            status=200,
        ),
        build_json_exchange(
            label="get:session",
            method="GET",
            path="/api/session",
            request_payload=None,
            response_payload={"user": "olivia", "workspace": "finance", "features": ["upload", "share"]},
        ),
        build_json_exchange(
            label="get:files",
            method="GET",
            path="/api/files?folder=quarterly-uploads",
            request_payload=None,
            response_payload={"count": len(attachments), "folder": "quarterly-uploads"},
        ),
        build_head_exchange(*download_target),
        build_json_exchange(
            label="put:profile",
            method="PUT",
            path="/api/profile/preferences",
            request_payload={"timezone": "Europe/Moscow", "downloadPreference": "inline"},
            response_payload={"saved": True},
        ),
        build_json_exchange(
            label="patch:dashboard",
            method="PATCH",
            path="/api/dashboard/widgets/recent-files",
            request_payload={"collapsed": False, "limit": 12},
            response_payload={"updated": True, "widget": "recent-files"},
        ),
        build_json_exchange(
            label="delete:share",
            method="DELETE",
            path="/api/shares/tmp-2026-04",
            request_payload=None,
            response_payload={"deleted": True, "shareId": "tmp-2026-04"},
        ),
        build_json_exchange(
            label="get:activity",
            method="GET",
            path="/api/activity?limit=20",
            request_payload=None,
            response_payload={"events": ["login", "upload", "download", "share-delete"]},
        ),
    ]

    for offset, exchange in enumerate(transfer_exchanges):
        position = min(5 + (offset * 2), len(exchanges))
        exchanges.insert(position, exchange)

    return exchanges


def build_exfil_exchanges(hidden_path: Path) -> list[Exchange]:
    hidden_data = hidden_path.read_bytes()
    chunks = chunk_bytes(hidden_data, EXFIL_CHUNK_SIZE)
    exchanges: list[Exchange] = []

    for index, chunk in enumerate(chunks, start=1):
        token = base64.urlsafe_b64encode(chunk).decode("ascii").rstrip("=")
        boundary = f"----WebKitFormBoundary{token}"
        body = build_multipart_body(
            boundary,
            fields=[
                ("draftId", f"draft-{ascii_token(10)}"),
                ("subject", "Upload preview issue"),
                ("message", "Preview cache is stale after upload, saving draft for later."),
                ("severity", "low"),
            ],
        )
        request = Request(
            method="POST",
            path="/api/support/tickets/draft",
            headers={
                "User-Agent": random.choice(USER_AGENTS),
                "Accept": "application/json",
                "Origin": f"http://{SITE_HOST}",
                "Referer": f"http://{SITE_HOST}/app/support",
                "Cookie": f"nd_session={ascii_token(24)}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "X-Upload-Intent": "draft-save",
            },
            body=body,
        )
        response = Response(
            status=200,
            reason="OK",
            headers={"Content-Type": "application/json"},
            body=json_bytes(
                {
                    "saved": True,
                    "draftSeq": index,
                    "totalDraftBytes": len(body),
                    "ticketHint": "SUP-413",
                }
            ),
        )
        exchanges.append(
            Exchange(
                label=f"exfil:{hidden_path.name}:{index}",
                request=request,
                response=response,
            )
        )

    return exchanges


def weave_plan(base_exchanges: list[Exchange], exfil_exchanges: list[Exchange]) -> list[Exchange]:
    if not exfil_exchanges:
        return base_exchanges

    plan: list[Exchange] = []
    exfil_index = 0
    insert_after = {3, 6, 8, 10}

    for idx, exchange in enumerate(base_exchanges, start=1):
        plan.append(exchange)
        if idx in insert_after and exfil_index < len(exfil_exchanges):
            plan.append(exfil_exchanges[exfil_index])
            exfil_index += 1

    while exfil_index < len(exfil_exchanges):
        plan.append(exfil_exchanges[exfil_index])
        exfil_index += 1

    return plan


def tcp_conversation_packets(
    request_payload: bytes,
    response_payload: bytes,
    t0: float,
    src_port: int,
    dst_port: int = 80,
) -> list[tuple[float, bytes]]:
    fin = 0x01
    syn = 0x02
    psh = 0x08
    ack = 0x10

    packets: list[tuple[float, bytes]] = []
    ip_id = random.randint(1, 65535)
    client_seq = random.randint(100_000, 2_000_000_000)
    server_seq = random.randint(100_000, 2_000_000_000)

    def emit(ts: float, from_client: bool, seq: int, ack_num: int, flags: int, payload: bytes = b"") -> None:
        nonlocal ip_id
        if from_client:
            tcp_header = build_tcp(CLIENT_IP, SERVER_IP, src_port, dst_port, seq, ack_num, flags, payload)
            ip_packet = build_ipv4(CLIENT_IP, SERVER_IP, tcp_header + payload, ip_id)
            frame = build_ethernet(CLIENT_MAC, SERVER_MAC, ip_packet)
        else:
            tcp_header = build_tcp(SERVER_IP, CLIENT_IP, dst_port, src_port, seq, ack_num, flags, payload)
            ip_packet = build_ipv4(SERVER_IP, CLIENT_IP, tcp_header + payload, ip_id)
            frame = build_ethernet(SERVER_MAC, CLIENT_MAC, ip_packet)
        ip_id = (ip_id + 1) & 0xFFFF
        packets.append((ts, frame))

    emit(t0 + 0.0000, True, client_seq, 0, syn)
    emit(t0 + 0.0080, False, server_seq, client_seq + 1, syn | ack)
    emit(t0 + 0.0140, True, client_seq + 1, server_seq + 1, ack)

    current_ts = t0 + 0.0200
    client_seq += 1
    server_seq += 1

    request_chunks = chunk_bytes(request_payload, CLIENT_MSS)
    for idx, chunk in enumerate(request_chunks, start=1):
        flags = ack | (psh if idx == len(request_chunks) else 0)
        emit(current_ts, True, client_seq, server_seq, flags, chunk)
        client_seq += len(chunk)
        current_ts += random.uniform(0.0007, 0.0016)
        if idx % ACK_EVERY == 0 or idx == len(request_chunks):
            emit(current_ts, False, server_seq, client_seq, ack)
            current_ts += random.uniform(0.0004, 0.0010)

    current_ts += random.uniform(0.0020, 0.0040)
    response_chunks = chunk_bytes(response_payload, SERVER_MSS)
    for idx, chunk in enumerate(response_chunks, start=1):
        flags = ack | (psh if idx == len(response_chunks) else 0)
        emit(current_ts, False, server_seq, client_seq, flags, chunk)
        server_seq += len(chunk)
        current_ts += random.uniform(0.0007, 0.0017)
        if idx % ACK_EVERY == 0 or idx == len(response_chunks):
            emit(current_ts, True, client_seq, server_seq, ack)
            current_ts += random.uniform(0.0004, 0.0010)

    current_ts += random.uniform(0.0010, 0.0020)
    emit(current_ts, True, client_seq, server_seq, fin | ack)
    client_seq += 1
    current_ts += random.uniform(0.0005, 0.0010)
    emit(current_ts, False, server_seq, client_seq, fin | ack)
    server_seq += 1
    current_ts += random.uniform(0.0005, 0.0010)
    emit(current_ts, True, client_seq, server_seq, ack)
    return packets


def generate_pcap(input_file: Path, output_pcap: Path) -> tuple[int, int, int]:
    attachment_dir = Path(__file__).resolve().parent / "attachments"
    base_exchanges = build_base_exchanges(attachment_dir)
    exfil_exchanges = build_exfil_exchanges(input_file)
    plan = weave_plan(base_exchanges, exfil_exchanges)

    writer = PcapWriter(output_pcap)
    base_ts = time.time()
    packet_count = 0

    for index, exchange in enumerate(plan):
        request_payload = exchange.request.as_http(SITE_HOST)
        response_payload = exchange.response.as_http()
        src_port = 38000 + index
        start_ts = base_ts + (index * 0.350)
        for ts, frame in tcp_conversation_packets(request_payload, response_payload, start_ts, src_port):
            writer.write_packet(ts, frame)
            packet_count += 1

    writer.close()
    return len(plan), len(exfil_exchanges), packet_count


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a fake business HTTP PCAP with boundary-nonce exfiltration hidden in multipart POSTs."
    )
    parser.add_argument("input_file", type=Path, help="File to hide inside multipart boundary nonces.")
    parser.add_argument("output_pcap", type=Path, help="Output PCAP path.")
    return parser.parse_args()


def main() -> int:
    random.seed()
    args = parse_args()
    input_file: Path = args.input_file
    output_pcap: Path = args.output_pcap

    if not input_file.is_file():
        raise SystemExit(f"Input file not found: {input_file}")

    output_pcap.parent.mkdir(parents=True, exist_ok=True)
    exchange_count, exfil_posts, packet_count = generate_pcap(input_file, output_pcap)

    print(f"Generated: {output_pcap}")
    print(f"Hidden file: {input_file} ({os.path.getsize(input_file)} bytes)")
    print(f"HTTP exchanges: {exchange_count}")
    print(f"POST requests carrying boundary-nonce chunks: {exfil_posts}")
    print(f"Total packets written: {packet_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
