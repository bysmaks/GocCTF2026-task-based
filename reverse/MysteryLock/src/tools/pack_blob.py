from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from common.calculator import (
    build_full_key_material,
    find_resources_root,
    generate_sequence,
    get_pack_locale,
    validate_sequence,
)
from common.challenge import (
    BLOCK_SIZE,
    COMMAND_KEY_SIZE,
    PE_STUB_SCAN_LIMIT,
    SEQUENCE_LENGTH,
)


def encrypt(data: bytes, key_material: bytes) -> bytes:
    command_key = key_material[:COMMAND_KEY_SIZE]
    key_count = COMMAND_KEY_SIZE // BLOCK_SIZE
    output = bytearray(len(data))

    for offset in range(0, len(data), BLOCK_SIZE):
        block = data[offset:offset + BLOCK_SIZE]
        key_offset = ((offset // BLOCK_SIZE) % key_count) * BLOCK_SIZE
        key_value = int.from_bytes(command_key[key_offset:key_offset + BLOCK_SIZE], 'little')
        plain_value = int.from_bytes(block.ljust(BLOCK_SIZE, b'\x00'), 'little')
        cipher_value = (plain_value + key_value) & ((1 << 128) - 1)
        cipher_block = bytearray(cipher_value.to_bytes(BLOCK_SIZE, 'little')[:len(block)])

        if offset >= PE_STUB_SCAN_LIMIT:
            mask = hashlib.sha512(key_material + offset.to_bytes(8, 'little')).digest()
            for index in range(len(cipher_block)):
                cipher_block[index] ^= mask[index]

        output[offset:offset + len(block)] = cipher_block

    return bytes(output)


def build_package(payload: bytes) -> tuple[bytes, int]:
    digest = hashlib.sha256(payload).digest()
    return payload + digest


def render_csharp(encrypted_blob: bytes) -> str:
    rows = []
    for index in range(0, len(encrypted_blob), 16):
        chunk = ', '.join(f'0x{byte:02X}' for byte in encrypted_blob[index:index + 16])
        rows.append(f'        {chunk},')
    body = '\n'.join(rows)

    return f'''namespace PMysteryLock;

internal static class GeneratedChallengeData
{{
    internal static readonly byte[] EncryptedBlob =
    [
{body}
    ];
}}
'''


def parse_sequence(sequence_text: str) -> list[int]:
    sequence = [int(part.strip(), 10) for part in sequence_text.split(',') if part.strip()]
    if len(sequence) != SEQUENCE_LENGTH:
        raise ValueError
    validate_sequence(sequence)
    return sequence


def main() -> None:
    parser = argparse.ArgumentParser(description='Pack a stage2 blob for the payload.')
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--sequence', help='Comma-separated 16-command sequence')
    parser.add_argument('--locale', help='Calculator resource locale to use for transcript generation')
    parser.add_argument('--number-locale', help='Locale to use for numeric formatting in transcript generation')
    parser.add_argument('--resources', type=Path, help='Calculator Resources directory')
    args = parser.parse_args()

    payload = args.input.read_bytes()
    resources_root = find_resources_root(args.resources)
    locale_spec = get_pack_locale(resources_root, args.locale, args.number_locale)

    if args.sequence:
        sequence = parse_sequence(args.sequence)
    else:
        sequence = generate_sequence()

    key_material = build_full_key_material(sequence, locale_spec)
    package = build_package(payload)
    encrypted_blob = encrypt(package, key_material)

    args.output.write_text(render_csharp(encrypted_blob), encoding='utf-8')
    print('Commands: ' + ','.join(str(command_id) for command_id in sequence))
    print('Key: ' + key_material[:COMMAND_KEY_SIZE].hex())


if __name__ == '__main__':
    main()
