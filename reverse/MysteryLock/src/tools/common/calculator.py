from __future__ import annotations

import ctypes
import json
import secrets
import xml.etree.ElementTree as xml
from ctypes import wintypes
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, getcontext
from functools import lru_cache
from pathlib import Path

from common.challenge import COMMAND_KEY_SIZE, SEQUENCE_LENGTH

COMMAND_BASE = 80
COMMAND_BASE_WIDTH = 80
COMMAND_EQUALS = 121
DISPLAY_PRECISION = 16

COMMAND_SIGN = 80
COMMAND_CLEAR = 81
COMMAND_CLEAR_ENTRY = 82
COMMAND_BACK = 83
COMMAND_PNT = 84
COMMAND_DIV = 91
COMMAND_MUL = 92
COMMAND_ADD = 93
COMMAND_SUB = 94
COMMAND_SQRT = 110
COMMAND_SQR = 111
COMMAND_REC = 114
COMMAND_PERCENT = 118

COMMAND_NAMES = {
    80: 'CommandSIGN',
    81: 'CommandCLEAR',
    82: 'CommandCENTR',
    83: 'CommandBACK',
    84: 'CommandPNT',
    91: 'CommandDIV',
    92: 'CommandMUL',
    93: 'CommandADD',
    94: 'CommandSUB',
    110: 'CommandSQRT',
    111: 'CommandSQR',
    114: 'CommandREC',
    118: 'CommandPERCENT',
    130: 'Command0',
    131: 'Command1',
    132: 'Command2',
    133: 'Command3',
    134: 'Command4',
    135: 'Command5',
    136: 'Command6',
    137: 'Command7',
    138: 'Command8',
    139: 'Command9',
}

COMMAND_TOKEN_SIZE = COMMAND_KEY_SIZE // SEQUENCE_LENGTH
MATERIALIZE_ENCODED_VALUE = 0x87C9

DEFAULT_SEQUENCE_COMMANDS = tuple(COMMAND_NAMES)
RESOURCE_KEYS = (
    'Format_CalculatorResults',
    'Format_CalculatorResults_Decimal',
)
RESOURCE_MANIFEST_NAME = 'calculator_resources.json'

LOCALE_SDECIMAL = 0x0000000E
LOCALE_STHOUSAND = 0x0000000F
LOCALE_SNATIVEDIGITS = 0x00000013
LOCALE_NAME_MAX_LENGTH = 85

getcontext().prec = 80

_KERNEL32 = ctypes.WinDLL('kernel32', use_last_error=True)
_GET_LOCALE_INFO_EX = _KERNEL32.GetLocaleInfoEx
_GET_LOCALE_INFO_EX.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPWSTR, ctypes.c_int]
_GET_LOCALE_INFO_EX.restype = ctypes.c_int
_GET_USER_DEFAULT_LOCALE_NAME = _KERNEL32.GetUserDefaultLocaleName
_GET_USER_DEFAULT_LOCALE_NAME.argtypes = [wintypes.LPWSTR, ctypes.c_int]
_GET_USER_DEFAULT_LOCALE_NAME.restype = ctypes.c_int


@dataclass(frozen=True)
class CalculatorLocale:
    name: str
    number_name: str
    decimal_separator: str
    group_separator: str
    native_digits: tuple[str, ...]
    results_format: str
    decimal_results_format: str


@dataclass
class CalculatorState:
    display_text: str = '0'
    current_value_exact: Decimal = Decimal(0)
    stored_value: Decimal | None = None
    pending_operator: int | None = None
    awaiting_new_entry: bool = False
    trailing_decimal: bool = False

    def clone(self) -> 'CalculatorState':
        return CalculatorState(
            display_text=self.display_text,
            current_value_exact=self.current_value_exact,
            stored_value=self.stored_value,
            pending_operator=self.pending_operator,
            awaiting_new_entry=self.awaiting_new_entry,
            trailing_decimal=self.trailing_decimal,
        )

    def current_value(self) -> Decimal:
        return self.current_value_exact


def _rotate_left32(value: int, count: int) -> int:
    count &= 31
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def encode_command_token(command_id: int) -> int:
    value = command_id & 0xFFFFFFFF
    branch = value & 0x03
    if branch == 0:
        mixed = (((value * 0xC2B2AE3D) & 0xFFFFFFFF) ^ 0x045D9F3B) + 0x9E3779B1
    elif branch == 1:
        mixed = _rotate_left32(value ^ 0x7FEB352D, 14) + 0x045D9F3B
    elif branch == 2:
        mixed = (((value + 0x369DEA0F) & 0xFFFFFFFF) * 0x846CA68B) ^ 0x165667B1
    else:
        mixed = _rotate_left32(((value * 0x00000009) + 0x27D4EB2D) & 0xFFFFFFFF, 14) ^ 0xB5297A4D

    mixed &= 0xFFFFFFFF
    mixed ^= mixed >> 16
    mixed ^= mixed >> 7
    mixed ^= mixed >> 13
    return mixed & 0xFFFF


def is_materialize_trigger_command(command_id: int) -> bool:
    return encode_command_token(command_id) == MATERIALIZE_ENCODED_VALUE


def _build_encoded_command_map() -> dict[int, int]:
    encoded_commands: dict[int, int] = {}
    for command_id in COMMAND_NAMES:
        encoded = encode_command_token(command_id)
        if encoded in encoded_commands:
            raise ValueError(f'Duplicate encoded command token 0x{encoded:04X}')
        encoded_commands[encoded] = command_id
    return encoded_commands


ENCODED_COMMANDS = _build_encoded_command_map()


def encode_command(command_id: int) -> int:
    return encode_command_token(command_id)


def recover_sequence(command_key: bytes) -> list[int]:
    if len(command_key) != COMMAND_KEY_SIZE:
        raise ValueError('Command key must be exactly 32 bytes')

    sequence: list[int] = []
    for offset in range(0, len(command_key), COMMAND_TOKEN_SIZE):
        encoded = int.from_bytes(command_key[offset:offset + COMMAND_TOKEN_SIZE], 'little')
        try:
            sequence.append(ENCODED_COMMANDS[encoded])
        except KeyError as error:
            raise ValueError(f'Unmapped encoded token 0x{encoded:04X}') from error
    return sequence


def _normalize_locale_name(locale_name: str) -> str:
    normalized = locale_name.strip().replace('_', '-')
    if '.' in normalized:
        normalized = normalized.split('.', 1)[0]
    if '@' in normalized:
        normalized = normalized.split('@', 1)[0]
    return normalized


def find_resources_root(explicit_root: Path | None = None) -> Path:
    if explicit_root is not None:
        return explicit_root.resolve()

    bundled_manifest = Path(__file__).resolve().with_name(RESOURCE_MANIFEST_NAME)
    if bundled_manifest.is_file():
        return bundled_manifest

    location = Path(__file__).resolve()
    base_dir = location.parent
    repo_root = base_dir.parents[3] if base_dir.name == '__pycache__' else base_dir.parents[2]
    candidates = (
        repo_root / '_scratch' / 'calculator-source' / 'src' / 'Calculator' / 'Resources',
        repo_root / '_tmp_microsoft_calculator' / 'src' / 'Calculator' / 'Resources',
    )

    for candidate in candidates:
        if candidate.is_dir():
            return candidate

    raise FileNotFoundError('Calculator resources directory was not found')


@lru_cache(maxsize=None)
def _resource_locale_names(resources_root: str) -> tuple[str, ...]:
    root = Path(resources_root)
    if root.is_file():
        return tuple(sorted(_load_resource_manifest(resources_root)))
    return tuple(sorted(entry.name for entry in root.iterdir() if entry.is_dir()))


def iter_resource_locale_names(resources_root: Path) -> tuple[str, ...]:
    return _resource_locale_names(str(resources_root.resolve()))


def _resolve_resource_locale_name(resources_root: Path, locale_name: str) -> str:
    available = iter_resource_locale_names(resources_root)
    if not available:
        raise FileNotFoundError('No calculator resource locales were found')

    normalized = _normalize_locale_name(locale_name)
    by_lower = {name.lower(): name for name in available}

    exact = by_lower.get(normalized.lower())
    if exact is not None:
        return exact

    language = normalized.split('-', 1)[0].lower()
    for name in available:
        if name.split('-', 1)[0].lower() == language:
            return name

    return 'en-US' if 'en-US' in by_lower else available[0]


@lru_cache(maxsize=None)
def _load_resw_values(resw_path: str) -> dict[str, str]:
    tree = xml.parse(resw_path)
    root = tree.getroot()
    values: dict[str, str] = {}

    for data in root.findall('.//data'):
        name = data.get('name')
        value = data.findtext('value')
        if name and value is not None:
            values[name] = value

    return values


@lru_cache(maxsize=None)
def _load_resource_manifest(manifest_path: str) -> dict[str, dict[str, str]]:
    return json.loads(Path(manifest_path).read_text(encoding='utf-8'))


@lru_cache(maxsize=None)
def _load_resource_values(resources_root: str, locale_name: str) -> dict[str, str]:
    root = Path(resources_root)
    if root.is_file():
        manifest = _load_resource_manifest(resources_root)
        return manifest[locale_name]

    return _load_resw_values(str(root / locale_name / 'Resources.resw'))


def _get_locale_info(locale_name: str, lctype: int) -> str:
    buffer = ctypes.create_unicode_buffer(128)
    length = _GET_LOCALE_INFO_EX(locale_name, lctype, buffer, len(buffer))
    if length <= 0:
        raise OSError(ctypes.get_last_error(), f'GetLocaleInfoEx({locale_name}, 0x{lctype:X}) failed')
    return buffer.value


def get_user_default_locale_name() -> str:
    buffer = ctypes.create_unicode_buffer(LOCALE_NAME_MAX_LENGTH)
    length = _GET_USER_DEFAULT_LOCALE_NAME(buffer, len(buffer))
    if length <= 0:
        return 'en-US'
    return buffer.value


@lru_cache(maxsize=None)
def load_locale(resources_root: str | Path, locale_name: str, number_locale_name: str | None = None) -> CalculatorLocale:
    root = find_resources_root(Path(resources_root) if not isinstance(resources_root, Path) else resources_root)
    resolved_name = _resolve_resource_locale_name(root, locale_name)
    resolved_number_name = _resolve_resource_locale_name(root, number_locale_name or resolved_name)
    values = _load_resource_values(str(root), resolved_name)

    missing = [key for key in RESOURCE_KEYS if key not in values]
    if missing:
        missing_names = ', '.join(missing)
        raise KeyError(f'Missing resource keys for {resolved_name}: {missing_names}')

    decimal_separator = _get_locale_info(resolved_number_name, LOCALE_SDECIMAL)
    group_separator = _get_locale_info(resolved_number_name, LOCALE_STHOUSAND)
    native_digits_value = _get_locale_info(resolved_number_name, LOCALE_SNATIVEDIGITS)
    native_digits = tuple(native_digits_value[index] for index in range(min(10, len(native_digits_value))))
    if len(native_digits) != 10:
        native_digits = tuple('0123456789')

    return CalculatorLocale(
        name=resolved_name,
        number_name=resolved_number_name,
        decimal_separator=decimal_separator,
        group_separator=group_separator,
        native_digits=native_digits,
        results_format=values['Format_CalculatorResults'],
        decimal_results_format=values['Format_CalculatorResults_Decimal'],
    )


def iter_locales(
    resources_root: Path,
    preferred_locale: str | None = None,
    preferred_number_locale: str | None = None,
) -> list[CalculatorLocale]:
    root = find_resources_root(resources_root)
    locale_names = list(iter_resource_locale_names(root))

    ordered_names: list[str] = []
    if preferred_locale is not None:
        preferred_name = _resolve_resource_locale_name(root, preferred_locale)
        ordered_names.append(preferred_name)

    for locale_name in locale_names:
        if locale_name not in ordered_names:
            ordered_names.append(locale_name)

    return [load_locale(root, locale_name, preferred_number_locale) for locale_name in ordered_names]

def iter_locale_variants(
    resources_root: Path,
    preferred_locale: str | None = None,
    preferred_number_locale: str | None = None,
) -> list[CalculatorLocale]:
    root = find_resources_root(resources_root)
    locale_names = list(iter_resource_locale_names(root))
    ordered_resources: list[str] = []
    ordered_numbers: list[str] = []

    if preferred_locale is not None:
        ordered_resources.append(_resolve_resource_locale_name(root, preferred_locale))
    if preferred_number_locale is not None:
        ordered_numbers.append(_resolve_resource_locale_name(root, preferred_number_locale))

    for locale_name in locale_names:
        if locale_name not in ordered_resources:
            ordered_resources.append(locale_name)
        if locale_name not in ordered_numbers:
            ordered_numbers.append(locale_name)

    variants: list[CalculatorLocale] = []
    seen: set[tuple[str, str]] = set()

    for locale_name in ordered_resources:
        pair = (locale_name, locale_name)
        if pair not in seen:
            variants.append(load_locale(root, locale_name, locale_name))
            seen.add(pair)

    for locale_name in ordered_resources:
        for number_name in ordered_numbers:
            pair = (locale_name, number_name)
            if pair in seen:
                continue
            variants.append(load_locale(root, locale_name, number_name))
            seen.add(pair)

    return variants


def get_pack_locale(
    resources_root: Path,
    locale_name: str | None,
    number_locale_name: str | None = None,
) -> CalculatorLocale:
    root = find_resources_root(resources_root)
    target_name = locale_name or get_user_default_locale_name()
    return load_locale(root, target_name, number_locale_name)


def _localize_digits(text: str, locale_spec: CalculatorLocale) -> str:
    localized = []
    for character in text:
        if '0' <= character <= '9':
            localized.append(locale_spec.native_digits[ord(character) - ord('0')])
        else:
            localized.append(character)
    return ''.join(localized)


def format_display_value(value: Decimal) -> str:
    if value == 0:
        return '0'
    return format(float(value), f'.{DISPLAY_PRECISION}g')


def parse_display_value(display_text: str) -> Decimal:
    normalized = display_text.rstrip('.')
    if not normalized or normalized == '-':
        return Decimal(0)
    return Decimal(normalized)


def localize_display_text(display_text: str, locale_spec: CalculatorLocale) -> str:
    sign = ''
    if display_text.startswith('-'):
        sign = '-'
        display_text = display_text[1:]

    exponent = ''
    mantissa = display_text
    for marker in ('e', 'E'):
        exponent_index = display_text.find(marker)
        if exponent_index >= 0:
            mantissa = display_text[:exponent_index]
            exponent = display_text[exponent_index:]
            break

    trailing_decimal = mantissa.endswith('.')
    if trailing_decimal:
        mantissa = mantissa[:-1]

    integer_part, has_decimal, fractional_part = mantissa.partition('.')
    if not integer_part:
        integer_part = '0'

    groups: list[str] = []
    while len(integer_part) > 3:
        groups.append(integer_part[-3:])
        integer_part = integer_part[:-3]
    groups.append(integer_part)

    localized_integer = locale_spec.group_separator.join(
        _localize_digits(group, locale_spec) for group in reversed(groups)
    )
    localized_fractional = _localize_digits(fractional_part, locale_spec)

    localized = sign + localized_integer
    if has_decimal or trailing_decimal:
        localized += locale_spec.decimal_separator
    if localized_fractional:
        localized += localized_fractional

    if exponent:
        localized += exponent[:1] + _localize_digits(exponent[1:], locale_spec)

    return localized


def _apply_resource_format(template: str, *values: str) -> str:
    result = template
    for index, value in enumerate(values, start=1):
        result = result.replace(f'%{index}', value)
    return result


def to_transcript_display_text(display_text: str, locale_spec: CalculatorLocale) -> str:
    return localize_display_text(display_text, locale_spec)


def to_transcript_automation_text(display_text: str, locale_spec: CalculatorLocale) -> str:
    localized_display = localize_display_text(display_text, locale_spec)
    if localized_display.endswith(locale_spec.decimal_separator):
        without_separator = localized_display[: -len(locale_spec.decimal_separator)]
        return _apply_resource_format(locale_spec.decimal_results_format, without_separator)

    return _apply_resource_format(locale_spec.results_format, localized_display)


def decimal_sqrt(value: Decimal) -> Decimal:
    if value == 0:
        return Decimal(0)

    guess = Decimal(str(value.sqrt()))
    if guess == 0:
        guess = Decimal(1)

    two = Decimal(2)
    for _ in range(16):
        guess = (guess + (value / guess)) / two

    return +guess


def apply_binary_operator(left: Decimal, operator: int, right: Decimal) -> Decimal:
    if operator == COMMAND_ADD:
        return left + right
    if operator == COMMAND_SUB:
        return left - right
    if operator == COMMAND_MUL:
        return left * right
    if operator == COMMAND_DIV:
        if right == 0:
            raise ValueError('Division by zero')
        return left / right
    raise ValueError(f'Unsupported operator {operator}')


def simulate_command(state: CalculatorState, command_id: int) -> bool:
    if command_id < COMMAND_BASE or command_id >= COMMAND_BASE + COMMAND_BASE_WIDTH or command_id == COMMAND_EQUALS:
        return False

    if 130 <= command_id <= 139:
        digit = str(command_id - 130)
        if state.awaiting_new_entry:
            state.display_text = digit
            state.current_value_exact = Decimal(digit)
            state.awaiting_new_entry = False
            state.trailing_decimal = False
        elif state.display_text == '0':
            state.display_text = digit
            state.current_value_exact = Decimal(digit)
        else:
            state.display_text += digit
            state.current_value_exact = parse_display_value(state.display_text)
        return True

    if command_id == COMMAND_PNT:
        if state.awaiting_new_entry:
            state.display_text = '0.'
            state.current_value_exact = Decimal(0)
            state.awaiting_new_entry = False
            state.trailing_decimal = True
        elif '.' not in state.display_text:
            state.display_text += '.'
            state.trailing_decimal = True
        return True

    if command_id == COMMAND_CLEAR:
        state.display_text = '0'
        state.current_value_exact = Decimal(0)
        state.stored_value = None
        state.pending_operator = None
        state.awaiting_new_entry = False
        state.trailing_decimal = False
        return True

    if command_id == COMMAND_CLEAR_ENTRY:
        state.display_text = '0'
        state.current_value_exact = Decimal(0)
        state.awaiting_new_entry = False
        state.trailing_decimal = False
        return True

    if command_id == COMMAND_BACK:
        if state.awaiting_new_entry:
            return False

        if state.trailing_decimal and state.display_text.endswith('.'):
            state.display_text = state.display_text[:-1]
            state.trailing_decimal = False
            state.current_value_exact = parse_display_value(state.display_text)
            return True

        if len(state.display_text) <= 1 or (state.display_text.startswith('-') and len(state.display_text) <= 2):
            state.display_text = '0'
            state.current_value_exact = Decimal(0)
            return True

        state.display_text = state.display_text[:-1]
        if not state.display_text or state.display_text == '-':
            state.display_text = '0'
            state.current_value_exact = Decimal(0)
        else:
            state.current_value_exact = parse_display_value(state.display_text)
        return True

    current = state.current_value()

    if command_id == COMMAND_SIGN:
        if current == 0:
            state.display_text = '0'
            state.current_value_exact = Decimal(0)
            state.trailing_decimal = False
            return True

        state.display_text = state.display_text[1:] if state.display_text.startswith('-') else f'-{state.display_text}'
        state.current_value_exact = -state.current_value_exact
        return True

    if command_id == COMMAND_PERCENT:
        if state.pending_operator is not None and state.stored_value is not None:
            current = (state.stored_value * current) / Decimal(100)
        else:
            current = current / Decimal(100)
        state.current_value_exact = current
        state.display_text = format_display_value(current)
        state.awaiting_new_entry = False
        state.trailing_decimal = False
        return True

    if command_id == COMMAND_REC:
        if current == 0:
            return False
        state.current_value_exact = Decimal(1) / current
        state.display_text = format_display_value(state.current_value_exact)
        state.awaiting_new_entry = False
        state.trailing_decimal = False
        return True

    if command_id == COMMAND_SQR:
        state.current_value_exact = current * current
        state.display_text = format_display_value(state.current_value_exact)
        state.awaiting_new_entry = False
        state.trailing_decimal = False
        return True

    if command_id == COMMAND_SQRT:
        if current < 0:
            return False
        try:
            state.current_value_exact = decimal_sqrt(current)
            state.display_text = format_display_value(state.current_value_exact)
        except InvalidOperation:
            return False
        state.awaiting_new_entry = False
        state.trailing_decimal = False
        return True

    if command_id in (COMMAND_ADD, COMMAND_SUB, COMMAND_MUL, COMMAND_DIV):
        if state.pending_operator is not None and state.stored_value is not None and not state.awaiting_new_entry:
            try:
                state.stored_value = apply_binary_operator(state.stored_value, state.pending_operator, current)
            except ValueError:
                return False
        elif state.pending_operator is None:
            state.stored_value = current

        state.pending_operator = command_id
        state.awaiting_new_entry = True
        state.trailing_decimal = False
        if state.stored_value is not None:
            state.current_value_exact = state.stored_value
            state.display_text = format_display_value(state.stored_value)
        return True

    return False


def would_equal_be_safe(state: CalculatorState) -> bool:
    probe = state.clone()
    if probe.pending_operator is None or probe.stored_value is None:
        return True

    right = probe.current_value()
    try:
        apply_binary_operator(probe.stored_value, probe.pending_operator, right)
    except ValueError:
        return False
    return True


def validate_sequence(sequence: list[int]) -> None:
    state = CalculatorState()
    for command_id in sequence:
        if not simulate_command(state, command_id):
            raise ValueError(f'Unsafe sequence at command {command_id} ({COMMAND_NAMES.get(command_id, command_id)})')

    if not would_equal_be_safe(state):
        raise ValueError('Unsafe sequence on equals')


def generate_sequence() -> list[int]:
    for _ in range(1024):
        state = CalculatorState()
        sequence: list[int] = []

        for _ in range(SEQUENCE_LENGTH):
            safe_commands = []
            for command_id in DEFAULT_SEQUENCE_COMMANDS:
                probe = state.clone()
                if simulate_command(probe, command_id):
                    safe_commands.append((command_id, probe))

            if not safe_commands:
                break

            command_id, next_state = secrets.choice(safe_commands)
            sequence.append(command_id)
            state = next_state

        if len(sequence) == SEQUENCE_LENGTH and would_equal_be_safe(state):
            return sequence

    raise RuntimeError('Failed to generate a safe command sequence')


def build_command_key(sequence: list[int]) -> bytes:
    return b''.join(encode_command(command_id).to_bytes(COMMAND_TOKEN_SIZE, 'little') for command_id in sequence)


def build_raw_display_transcript(sequence: list[int], locale_spec: CalculatorLocale) -> str:
    state = CalculatorState()
    displays: list[str] = []

    for command_id in sequence:
        if not simulate_command(state, command_id):
            raise ValueError(f'Unsafe sequence at command {command_id} ({COMMAND_NAMES.get(command_id, command_id)})')
        displays.append(to_transcript_display_text(state.display_text, locale_spec))

    return '\n'.join(displays)


def build_automation_display_transcript(sequence: list[int], locale_spec: CalculatorLocale) -> str:
    state = CalculatorState()
    displays: list[str] = []

    for command_id in sequence:
        if not simulate_command(state, command_id):
            raise ValueError(f'Unsafe sequence at command {command_id} ({COMMAND_NAMES.get(command_id, command_id)})')
        displays.append(to_transcript_automation_text(state.display_text, locale_spec))

    return '\n'.join(displays)


def build_full_key_material(sequence: list[int], locale_spec: CalculatorLocale) -> bytes:
    import hashlib

    command_key = build_command_key(sequence)
    raw_transcript = build_raw_display_transcript(sequence, locale_spec)
    automation_transcript = build_automation_display_transcript(sequence, locale_spec)
    automation_hash = hashlib.sha256(automation_transcript.encode('utf-8')).digest()
    display_hash = hashlib.sha512(raw_transcript.encode('utf-8') + automation_hash).digest()
    return command_key + display_hash
