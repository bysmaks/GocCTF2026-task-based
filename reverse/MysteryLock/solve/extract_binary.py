from __future__ import annotations

import argparse
import hashlib
import sys
import time
from pathlib import Path

import z3

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = REPO_ROOT / 'src' / 'tools'
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from common.calculator import (
    COMMAND_NAMES,
    build_full_key_material,
    encode_command,
    find_resources_root,
    iter_locale_variants,
    recover_sequence,
)
from common.challenge import (
    BLOCK_SIZE,
    COMMAND_KEY_SIZE,
    DOS_STUB,
    FULL_KEY_SIZE,
    PE_STUB_SCAN_LIMIT,
    SEQUENCE_LENGTH,
)

MASK_START_OFFSET = PE_STUB_SCAN_LIMIT
SHA256_SIZE = 32
COMMAND_TOKEN_VALUES = tuple(encode_command(command_id) for command_id in COMMAND_NAMES)
SHIP_DLL_BLOB_FILE_OFFSET = 0x1C5E38
SHIP_DLL_BLOB_SIZE = 0x2E20


def extract_blob(path: Path) -> bytes:
    if path.suffix.lower() == '.exe':
        path = path.with_suffix('.dll')

    data = path.read_bytes()
    return data[SHIP_DLL_BLOB_FILE_OFFSET:SHIP_DLL_BLOB_FILE_OFFSET + SHIP_DLL_BLOB_SIZE]


def decrypt(blob: bytes, key_material: bytes) -> bytes:
    if len(key_material) != FULL_KEY_SIZE:
        raise ValueError('Key material must be exactly 96 bytes')

    command_key = key_material[:COMMAND_KEY_SIZE]
    key_count = COMMAND_KEY_SIZE // BLOCK_SIZE
    output = bytearray(len(blob))

    for offset in range(0, len(blob), BLOCK_SIZE):
        block = blob[offset:offset + BLOCK_SIZE]
        cipher_block = bytearray(block)

        if offset >= MASK_START_OFFSET:
            mask = hashlib.sha512(key_material + offset.to_bytes(8, 'little')).digest()
            for index in range(len(cipher_block)):
                cipher_block[index] ^= mask[index]

        key_offset = ((offset // BLOCK_SIZE) % key_count) * BLOCK_SIZE
        key_value = int.from_bytes(command_key[key_offset:key_offset + BLOCK_SIZE], 'little')
        cipher_value = int.from_bytes(cipher_block.ljust(BLOCK_SIZE, b'\x00'), 'little')
        plain_value = (cipher_value - key_value) & ((1 << 128) - 1)
        plain_block = plain_value.to_bytes(BLOCK_SIZE, 'little')
        output[offset:offset + len(block)] = plain_block[:len(block)]

    return bytes(output)


def decrypt_k0_window(blob: bytes, command_key: bytes) -> bytes:
    if len(command_key) != COMMAND_KEY_SIZE:
        raise ValueError('Command key must be exactly 32 bytes')

    key_count = COMMAND_KEY_SIZE // BLOCK_SIZE
    output = bytearray(min(len(blob), MASK_START_OFFSET))

    for offset in range(0, len(output), BLOCK_SIZE):
        block = blob[offset:offset + BLOCK_SIZE]
        key_offset = ((offset // BLOCK_SIZE) % key_count) * BLOCK_SIZE
        key_value = int.from_bytes(command_key[key_offset:key_offset + BLOCK_SIZE], 'little')
        cipher_value = int.from_bytes(block.ljust(BLOCK_SIZE, b'\x00'), 'little')
        plain_value = (cipher_value - key_value) & ((1 << 128) - 1)
        plain_block = plain_value.to_bytes(BLOCK_SIZE, 'little')
        output[offset:offset + len(block)] = plain_block[:len(block)]

    return bytes(output)


def validate_plaintext(plain: bytes) -> bool:
    if len(plain) < SHA256_SIZE:
        return False

    payload = plain[:-SHA256_SIZE]
    if DOS_STUB not in payload[:PE_STUB_SCAN_LIMIT]:
        return False

    expected_hash = plain[-SHA256_SIZE:]
    return hashlib.sha256(payload).digest() == expected_hash


def validate_window(plain: bytes) -> bool:
    if len(plain) < 0x40:
        return False
    if plain[:2] != b'MZ':
        return False
    if DOS_STUB not in plain[:PE_STUB_SCAN_LIMIT]:
        return False

    e_lfanew = int.from_bytes(plain[0x3C:0x40], 'little')
    if e_lfanew <= 0 or e_lfanew > 0x1000:
        return False

    if e_lfanew + 4 > len(plain):
        return True

    return plain[e_lfanew:e_lfanew + 4] == b'PE\x00\x00'


def recover_key(blob: bytes, timeout_seconds: float) -> tuple[bytes, int]:
    deadline = time.monotonic() + timeout_seconds
    max_offset = PE_STUB_SCAN_LIMIT - len(DOS_STUB)
    solver_timeout = max(1, int(timeout_seconds * 1000))
    key_count = COMMAND_KEY_SIZE // BLOCK_SIZE

    for stub_offset in range(0, max_offset + 1):
        if time.monotonic() >= deadline:
            break

        keys = [z3.BitVec(f'key_{stub_offset}_{index}', 128) for index in range(key_count)]
        solver = z3.Solver()
        solver.set(timeout=solver_timeout)

        for word_index in range(SEQUENCE_LENGTH):
            key_index = word_index // (BLOCK_SIZE // 2)
            token_offset = (word_index % (BLOCK_SIZE // 2)) * 16
            token = z3.Extract(token_offset + 15, token_offset, keys[key_index])
            solver.add(z3.Or(*(token == z3.BitVecVal(value, 16) for value in COMMAND_TOKEN_VALUES)))

        start_block = stub_offset // BLOCK_SIZE
        end_block = (stub_offset + len(DOS_STUB) - 1) // BLOCK_SIZE

        for block_index in range(start_block, end_block + 1):
            chunk_start = block_index * BLOCK_SIZE
            cipher_chunk = blob[chunk_start:chunk_start + BLOCK_SIZE]
            if len(cipher_chunk) != BLOCK_SIZE:
                continue

            plain_bytes = [z3.BitVec(f'p_{stub_offset}_{block_index}_{byte_index}', 8) for byte_index in range(BLOCK_SIZE)]
            plain_block = z3.BitVecVal(0, 128)

            for byte_index, plain_byte in enumerate(plain_bytes):
                global_index = chunk_start + byte_index
                stub_index = global_index - stub_offset
                if 0 <= stub_index < len(DOS_STUB):
                    solver.add(plain_byte == DOS_STUB[stub_index])

                plain_block = plain_block | (z3.ZeroExt(120, plain_byte) << (byte_index * 8))

            cipher_value = int.from_bytes(cipher_chunk, 'little')
            solver.add(plain_block + keys[block_index % key_count] == z3.BitVecVal(cipher_value, 128))

        if solver.check() != z3.sat:
            continue

        model = solver.model()
        command_key = b''.join(model[key].as_long().to_bytes(BLOCK_SIZE, 'little') for key in keys)
        window = decrypt_k0_window(blob, command_key)
        if validate_window(window):
            return command_key, stub_offset

    raise RuntimeError('No valid key was recovered within the time budget')


def recover_payload(
    blob: bytes,
    command_key: bytes,
    resources_root: Path,
    preferred_locale: str | None,
    preferred_number_locale: str | None,
) -> tuple[bytes, list[int], str, str]:
    if len(command_key) != COMMAND_KEY_SIZE:
        raise ValueError('Command key must be exactly 32 bytes')

    sequence = recover_sequence(command_key)
    if len(sequence) != SEQUENCE_LENGTH:
        raise ValueError('Recovered sequence does not contain exactly 16 commands')

    for locale_spec in iter_locale_variants(resources_root, preferred_locale, preferred_number_locale):
        key_material = build_full_key_material(sequence, locale_spec)
        plain = decrypt(blob, key_material)
        if validate_plaintext(plain):
            return plain[:-SHA256_SIZE], sequence, locale_spec.name, locale_spec.number_name

    raise RuntimeError('Recovered command key but no locale transcript validated the payload')


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Recover the stage2 payload by brute-forcing the DOS-stub anchor and transcript locale.'
    )
    default_blob = REPO_ROOT / 'src' / 'dist' / 'Release' / 'win-x64' / 'MysteryLock.dll'
    parser.add_argument('--blob', type=Path, default=default_blob)
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('recovered-stage2.dat'))
    parser.add_argument('--timeout', type=float, default=30.0)
    parser.add_argument('--locale', help='Try this locale first')
    parser.add_argument('--number-locale', help='Try this numeric-format locale first')
    parser.add_argument('--resources', type=Path, help='Calculator Resources directory')
    args = parser.parse_args()

    resources_root = find_resources_root(args.resources)
    blob = extract_blob(args.blob)
    command_key, _ = recover_key(blob, args.timeout)
    payload, sequence, locale_name, number_locale_name = recover_payload(
        blob,
        command_key,
        resources_root,
        args.locale,
        args.number_locale,
    )
    args.out.write_bytes(payload)
    
    print(f'Locales: {locale_name}, {number_locale_name}')
    print(f'Key: {command_key.hex()}')
    print('Commands: ' + ','.join(COMMAND_NAMES.get(command_id, f'Command{command_id}') for command_id in sequence))


if __name__ == '__main__':
    main()
