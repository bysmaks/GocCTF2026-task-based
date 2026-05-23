#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winstring.h>

#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define MISTY1_BLOCK_SIZE 8
#define MISTY1_KEY_SIZE 16
#define SELF_TO_OWNER_OFFSET 0x178

#include "FlagCheckerData.generated.h"
#include "xorstr.hpp"

static int try_apply_result_to_calc(uintptr_t self_pointer, int success);
static int run_flagchecker(void);
static int load_flag_value(uint8_t** flag_bytes, size_t* flag_size);

typedef HRESULT(__fastcall* CalcSetPrimaryDisplayFn)(void* self, HSTRING value, BYTE is_error);

typedef struct ModuleView
{
    BYTE* base;
    DWORD size;
    BYTE* text_base;
    SIZE_T text_size;
} ModuleView;

static const SIZE_T kSetPrimaryDisplayPatternOffset = 33;
static const uint8_t kSetPrimaryDisplayPattern[] = {
    0x45, 0x0F, 0xB6, 0xF0, 0x48, 0x8B, 0xEA, 0x48,
    0x8B, 0xF9, 0x33, 0xD2, 0x48, 0x8B, 0xCD, 0xE8,
};
static const uint8_t kSetPrimaryDisplayWildcardMask[] = {
    0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
    0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
};

static const uint8_t kS7[128] = {
    0x1B, 0x32, 0x33, 0x5A, 0x3B, 0x10, 0x17, 0x54, 0x5B, 0x1A, 0x72, 0x73, 0x6B, 0x2C, 0x66, 0x49,
    0x1F, 0x24, 0x13, 0x6C, 0x37, 0x2E, 0x3F, 0x4A, 0x5D, 0x0F, 0x40, 0x56, 0x25, 0x51, 0x1C, 0x04,
    0x0B, 0x46, 0x20, 0x0D, 0x7B, 0x35, 0x44, 0x42, 0x2B, 0x1E, 0x41, 0x14, 0x4B, 0x79, 0x15, 0x6F,
    0x0E, 0x55, 0x09, 0x36, 0x74, 0x0C, 0x67, 0x53, 0x28, 0x0A, 0x7E, 0x38, 0x02, 0x07, 0x60, 0x29,
    0x19, 0x12, 0x65, 0x2F, 0x30, 0x39, 0x08, 0x68, 0x5F, 0x78, 0x2A, 0x4C, 0x64, 0x45, 0x75, 0x3D,
    0x59, 0x48, 0x03, 0x57, 0x7C, 0x4F, 0x62, 0x3C, 0x1D, 0x21, 0x5E, 0x27, 0x6A, 0x70, 0x4D, 0x3A,
    0x01, 0x6D, 0x6E, 0x63, 0x18, 0x77, 0x23, 0x05, 0x26, 0x76, 0x00, 0x31, 0x2D, 0x7A, 0x7F, 0x61,
    0x50, 0x22, 0x11, 0x06, 0x47, 0x16, 0x52, 0x4E, 0x71, 0x3E, 0x69, 0x43, 0x34, 0x5C, 0x58, 0x7D,
};

static const uint16_t kS9[512] = {
    0x1C3, 0x0CB, 0x153, 0x19F, 0x1E3, 0x0E9, 0x0FB, 0x035, 0x181, 0x0B9, 0x117, 0x1EB, 0x133, 0x009, 0x02D, 0x0D3,
    0x0C7, 0x14A, 0x037, 0x07E, 0x0EB, 0x164, 0x193, 0x1D8, 0x0A3, 0x11E, 0x055, 0x02C, 0x01D, 0x1A2, 0x163, 0x118,
    0x14B, 0x152, 0x1D2, 0x00F, 0x02B, 0x030, 0x13A, 0x0E5, 0x111, 0x138, 0x18E, 0x063, 0x0E3, 0x0C8, 0x1F4, 0x01B,
    0x001, 0x09D, 0x0F8, 0x1A0, 0x16D, 0x1F3, 0x01C, 0x146, 0x07D, 0x0D1, 0x082, 0x1EA, 0x183, 0x12D, 0x0F4, 0x19E,
    0x1D3, 0x0DD, 0x1E2, 0x128, 0x1E0, 0x0EC, 0x059, 0x091, 0x011, 0x12F, 0x026, 0x0DC, 0x0B0, 0x18C, 0x10F, 0x1F7,
    0x0E7, 0x16C, 0x0B6, 0x0F9, 0x0D8, 0x151, 0x101, 0x14C, 0x103, 0x0B8, 0x154, 0x12B, 0x1AE, 0x017, 0x071, 0x00C,
    0x047, 0x058, 0x07F, 0x1A4, 0x134, 0x129, 0x084, 0x15D, 0x19D, 0x1B2, 0x1A3, 0x048, 0x07C, 0x051, 0x1CA, 0x023,
    0x13D, 0x1A7, 0x165, 0x03B, 0x042, 0x0DA, 0x192, 0x0CE, 0x0C1, 0x06B, 0x09F, 0x1F1, 0x12C, 0x184, 0x0FA, 0x196,
    0x1E1, 0x169, 0x17D, 0x031, 0x180, 0x10A, 0x094, 0x1DA, 0x186, 0x13E, 0x11C, 0x060, 0x175, 0x1CF, 0x067, 0x119,
    0x065, 0x068, 0x099, 0x150, 0x008, 0x007, 0x17C, 0x0B7, 0x024, 0x019, 0x0DE, 0x127, 0x0DB, 0x0E4, 0x1A9, 0x052,
    0x109, 0x090, 0x19C, 0x1C1, 0x028, 0x1B3, 0x135, 0x16A, 0x176, 0x0DF, 0x1E5, 0x188, 0x0C5, 0x16E, 0x1DE, 0x1B1,
    0x0C3, 0x1DF, 0x036, 0x0EE, 0x1EE, 0x0F0, 0x093, 0x049, 0x09A, 0x1B6, 0x069, 0x081, 0x125, 0x00B, 0x05E, 0x0B4,
    0x149, 0x1C7, 0x174, 0x03E, 0x13B, 0x1B7, 0x08E, 0x1C6, 0x0AE, 0x010, 0x095, 0x1EF, 0x04E, 0x0F2, 0x1FD, 0x085,
    0x0FD, 0x0F6, 0x0A0, 0x16F, 0x083, 0x08A, 0x156, 0x09B, 0x13C, 0x107, 0x167, 0x098, 0x1D0, 0x1E9, 0x003, 0x1FE,
    0x0BD, 0x122, 0x089, 0x0D2, 0x18F, 0x012, 0x033, 0x06A, 0x142, 0x0ED, 0x170, 0x11B, 0x0E2, 0x14F, 0x158, 0x131,
    0x147, 0x05D, 0x113, 0x1CD, 0x079, 0x161, 0x1A5, 0x179, 0x09E, 0x1B4, 0x0CC, 0x022, 0x132, 0x01A, 0x0E8, 0x004,
    0x187, 0x1ED, 0x197, 0x039, 0x1BF, 0x1D7, 0x027, 0x18B, 0x0C6, 0x09C, 0x0D0, 0x14E, 0x06C, 0x034, 0x1F2, 0x06E,
    0x0CA, 0x025, 0x0BA, 0x191, 0x0FE, 0x013, 0x106, 0x02F, 0x1AD, 0x172, 0x1DB, 0x0C0, 0x10B, 0x1D6, 0x0F5, 0x1EC,
    0x10D, 0x076, 0x114, 0x1AB, 0x075, 0x10C, 0x1E4, 0x159, 0x054, 0x11F, 0x04B, 0x0C4, 0x1BE, 0x0F7, 0x029, 0x0A4,
    0x00E, 0x1F0, 0x077, 0x04D, 0x17A, 0x086, 0x08B, 0x0B3, 0x171, 0x0BF, 0x10E, 0x104, 0x097, 0x15B, 0x160, 0x168,
    0x0D7, 0x0BB, 0x066, 0x1CE, 0x0FC, 0x092, 0x1C5, 0x06F, 0x016, 0x04A, 0x0A1, 0x139, 0x0AF, 0x0F1, 0x190, 0x00A,
    0x1AA, 0x143, 0x17B, 0x056, 0x18D, 0x166, 0x0D4, 0x1FB, 0x14D, 0x194, 0x19A, 0x087, 0x1F8, 0x123, 0x0A7, 0x1B8,
    0x141, 0x03C, 0x1F9, 0x140, 0x02A, 0x155, 0x11A, 0x1A1, 0x198, 0x0D5, 0x126, 0x1AF, 0x061, 0x12E, 0x157, 0x1DC,
    0x072, 0x18A, 0x0AA, 0x096, 0x115, 0x0EF, 0x045, 0x07B, 0x08D, 0x145, 0x053, 0x05F, 0x178, 0x0B2, 0x02E, 0x020,
    0x1D5, 0x03F, 0x1C9, 0x1E7, 0x1AC, 0x044, 0x038, 0x014, 0x0B1, 0x16B, 0x0AB, 0x0B5, 0x05A, 0x182, 0x1C8, 0x1D4,
    0x018, 0x177, 0x064, 0x0CF, 0x06D, 0x100, 0x199, 0x130, 0x15A, 0x005, 0x120, 0x1BB, 0x1BD, 0x0E0, 0x04F, 0x0D6,
    0x13F, 0x1C4, 0x12A, 0x015, 0x006, 0x0FF, 0x19B, 0x0A6, 0x043, 0x088, 0x050, 0x15F, 0x1E8, 0x121, 0x073, 0x17E,
    0x0BC, 0x0C2, 0x0C9, 0x173, 0x189, 0x1F5, 0x074, 0x1CC, 0x1E6, 0x1A8, 0x195, 0x01F, 0x041, 0x00D, 0x1BA, 0x032,
    0x03D, 0x1D1, 0x080, 0x0A8, 0x057, 0x1B9, 0x162, 0x148, 0x0D9, 0x105, 0x062, 0x07A, 0x021, 0x1FF, 0x112, 0x108,
    0x1C0, 0x0A9, 0x11D, 0x1B0, 0x1A6, 0x0CD, 0x0F3, 0x05C, 0x102, 0x05B, 0x1D9, 0x144, 0x1F6, 0x0AD, 0x0A5, 0x03A,
    0x1CB, 0x136, 0x17F, 0x046, 0x0E1, 0x01E, 0x1DD, 0x0E6, 0x137, 0x1FA, 0x185, 0x08C, 0x08F, 0x040, 0x1B5, 0x0BE,
    0x078, 0x000, 0x0AC, 0x110, 0x15E, 0x124, 0x002, 0x1BC, 0x0A2, 0x0EA, 0x070, 0x1FC, 0x116, 0x15C, 0x04C, 0x1C2,
};

static uint16_t load_be16(const uint8_t* data)
{
    return (uint16_t)(((uint16_t)data[0] << 8) | data[1]);
}

static uint32_t load_be32(const uint8_t* data)
{
    return ((uint32_t)data[0] << 24) | ((uint32_t)data[1] << 16) | ((uint32_t)data[2] << 8) | data[3];
}

static void store_be32(uint32_t value, uint8_t* data)
{
    data[0] = (uint8_t)(value >> 24);
    data[1] = (uint8_t)(value >> 16);
    data[2] = (uint8_t)(value >> 8);
    data[3] = (uint8_t)value;
}

static uint16_t misty1_fi(uint16_t input, uint16_t key)
{
    uint16_t d9 = (uint16_t)(input >> 7);
    uint16_t d7 = (uint16_t)(input & 0x7F);

    d9 = (uint16_t)(kS9[d9] ^ d7);
    d7 = (uint16_t)((kS7[d7] ^ d9) & 0x7F);
    d7 ^= (uint16_t)(key >> 9);
    d9 ^= (uint16_t)(key & 0x1FF);
    d9 = (uint16_t)(kS9[d9] ^ d7);

    return (uint16_t)((d7 << 9) | d9);
}

static void misty1_expand_key(const uint8_t key[MISTY1_KEY_SIZE], uint16_t expanded[32])
{
    int index = 0;
    for (index = 0; index < 8; ++index)
    {
        expanded[index] = load_be16(key + (index * 2));
    }

    for (index = 0; index < 8; ++index)
    {
        expanded[index + 8] = misty1_fi(expanded[index], expanded[(index + 1) % 8]);
        expanded[index + 16] = (uint16_t)(expanded[index + 8] & 0x1FF);
        expanded[index + 24] = (uint16_t)(expanded[index + 8] >> 9);
    }
}

static uint32_t misty1_fl(uint32_t value, const uint16_t expanded[32], int round_index)
{
    uint16_t d0 = (uint16_t)(value >> 16);
    uint16_t d1 = (uint16_t)value;

    if ((round_index & 1) == 0)
    {
        d1 ^= (uint16_t)(d0 & expanded[round_index / 2]);
        d0 ^= (uint16_t)(d1 | expanded[((round_index / 2) + 6) % 8 + 8]);
    }
    else
    {
        d1 ^= (uint16_t)(d0 & expanded[(((round_index - 1) / 2) + 2) % 8 + 8]);
        d0 ^= (uint16_t)(d1 | expanded[(((round_index - 1) / 2) + 4) % 8]);
    }

    return ((uint32_t)d0 << 16) | d1;
}

static uint32_t misty1_fo(uint32_t value, const uint16_t expanded[32], int round_index)
{
    uint16_t t0 = (uint16_t)(value >> 16);
    uint16_t t1 = (uint16_t)value;

    t0 ^= expanded[round_index];
    t0 = misty1_fi(t0, expanded[(round_index + 5) % 8 + 8]);
    t0 ^= t1;

    t1 ^= expanded[(round_index + 2) % 8];
    t1 = misty1_fi(t1, expanded[(round_index + 1) % 8 + 8]);
    t1 ^= t0;

    t0 ^= expanded[(round_index + 7) % 8];
    t0 = misty1_fi(t0, expanded[(round_index + 3) % 8 + 8]);
    t0 ^= t1;

    t1 ^= expanded[(round_index + 4) % 8];

    return ((uint32_t)t1 << 16) | t0;
}

static void misty1_encrypt_block(const uint16_t expanded[32], const uint8_t input[MISTY1_BLOCK_SIZE], uint8_t output[MISTY1_BLOCK_SIZE])
{
    uint32_t d0 = load_be32(input);
    uint32_t d1 = load_be32(input + 4);

    d0 = misty1_fl(d0, expanded, 0);
    d1 = misty1_fl(d1, expanded, 1);
    d1 ^= misty1_fo(d0, expanded, 0);
    d0 ^= misty1_fo(d1, expanded, 1);

    d0 = misty1_fl(d0, expanded, 2);
    d1 = misty1_fl(d1, expanded, 3);
    d1 ^= misty1_fo(d0, expanded, 2);
    d0 ^= misty1_fo(d1, expanded, 3);

    d0 = misty1_fl(d0, expanded, 4);
    d1 = misty1_fl(d1, expanded, 5);
    d1 ^= misty1_fo(d0, expanded, 4);
    d0 ^= misty1_fo(d1, expanded, 5);

    d0 = misty1_fl(d0, expanded, 6);
    d1 = misty1_fl(d1, expanded, 7);
    d1 ^= misty1_fo(d0, expanded, 6);
    d0 ^= misty1_fo(d1, expanded, 7);

    d0 = misty1_fl(d0, expanded, 8);
    d1 = misty1_fl(d1, expanded, 9);

    store_be32(d1, output);
    store_be32(d0, output + 4);
}

static int misty1_encrypt_cbc_pkcs7(
    const uint8_t key[MISTY1_KEY_SIZE],
    const uint8_t iv[MISTY1_BLOCK_SIZE],
    const uint8_t* plaintext,
    size_t plaintext_size,
    uint8_t** ciphertext,
    size_t* ciphertext_size)
{
    uint16_t expanded[32];
    uint8_t previous[MISTY1_BLOCK_SIZE];
    uint8_t block[MISTY1_BLOCK_SIZE];
    size_t padded_size = 0;
    size_t offset = 0;
    uint8_t padding_value = 0;

    *ciphertext = NULL;
    *ciphertext_size = 0;

    padding_value = (uint8_t)(MISTY1_BLOCK_SIZE - (plaintext_size % MISTY1_BLOCK_SIZE));
    if (padding_value == 0)
    {
        padding_value = MISTY1_BLOCK_SIZE;
    }

    padded_size = plaintext_size + padding_value;
    *ciphertext = (uint8_t*)malloc(padded_size);
    if (*ciphertext == NULL)
    {
        return 0;
    }

    misty1_expand_key(key, expanded);
    memcpy(previous, iv, sizeof(previous));

    for (offset = 0; offset < padded_size; offset += MISTY1_BLOCK_SIZE)
    {
        size_t inner = 0;
        for (inner = 0; inner < MISTY1_BLOCK_SIZE; ++inner)
        {
            size_t absolute_index = offset + inner;
            uint8_t plain_byte = padding_value;
            if (absolute_index < plaintext_size)
            {
                plain_byte = plaintext[absolute_index];
            }

            block[inner] = (uint8_t)(plain_byte ^ previous[inner]);
        }

        misty1_encrypt_block(expanded, block, (*ciphertext) + offset);
        memcpy(previous, (*ciphertext) + offset, MISTY1_BLOCK_SIZE);
    }

    SecureZeroMemory(expanded, sizeof(expanded));
    SecureZeroMemory(previous, sizeof(previous));
    SecureZeroMemory(block, sizeof(block));

    *ciphertext_size = padded_size;
    return 1;
}

static int resolve_module_view(const wchar_t* module_name, ModuleView* view)
{
    HMODULE module_handle = GetModuleHandleW(module_name);
    PIMAGE_DOS_HEADER dos_header = NULL;
    PIMAGE_NT_HEADERS nt_headers = NULL;
    PIMAGE_SECTION_HEADER section_header = NULL;
    WORD section_count = 0;
    WORD index = 0;

    SecureZeroMemory(view, sizeof(*view));
    if (module_handle == NULL)
    {
        return 0;
    }

    view->base = (BYTE*)module_handle;
    dos_header = (PIMAGE_DOS_HEADER)view->base;
    if (dos_header->e_magic != IMAGE_DOS_SIGNATURE)
    {
        return 0;
    }

    nt_headers = (PIMAGE_NT_HEADERS)(view->base + dos_header->e_lfanew);
    if (nt_headers->Signature != IMAGE_NT_SIGNATURE)
    {
        return 0;
    }

    view->size = nt_headers->OptionalHeader.SizeOfImage;
    section_header = IMAGE_FIRST_SECTION(nt_headers);
    section_count = nt_headers->FileHeader.NumberOfSections;
    for (index = 0; index < section_count; ++index)
    {
        if (memcmp(section_header[index].Name, xorstr_(".text"), 5) == 0)
        {
            view->text_base = view->base + section_header[index].VirtualAddress;
            view->text_size = section_header[index].Misc.VirtualSize;
            return 1;
        }
    }

    return 0;
}

static BYTE* find_pattern(
    const BYTE* base,
    SIZE_T size,
    const uint8_t* pattern,
    const uint8_t* wildcard_mask,
    SIZE_T pattern_size)
{
    const BYTE* end = NULL;
    const BYTE* cursor = NULL;

    if (pattern_size == 0 || size < pattern_size)
    {
        return NULL;
    }

    end = base + (size - pattern_size);
    cursor = base;

    while (cursor <= end)
    {
        int matched = 1;
        SIZE_T index = 0;

        for (index = 0; index < pattern_size; ++index)
        {
            if (wildcard_mask[index] != 0x00 && cursor[index] != pattern[index])
            {
                matched = 0;
                break;
            }
        }

        if (matched)
        {
            return (BYTE*)cursor;
        }

        cursor++;
    }

    return NULL;
}

static CalcSetPrimaryDisplayFn resolve_set_primary_display(const ModuleView* calc_view_model)
{
    BYTE* match = find_pattern(
        calc_view_model->text_base,
        calc_view_model->text_size,
        kSetPrimaryDisplayPattern,
        kSetPrimaryDisplayWildcardMask,
        sizeof(kSetPrimaryDisplayPattern));
    if (match == NULL)
    {
        return NULL;
    }

    return (CalcSetPrimaryDisplayFn)(match - kSetPrimaryDisplayPatternOffset);
}

static int try_apply_result_to_calc(uintptr_t self_pointer, int success)
{
    ModuleView calc_view_model;
    BYTE* owner = NULL;
    uintptr_t vtable = 0;
    HSTRING result_text = NULL;
    CalcSetPrimaryDisplayFn set_primary_display = NULL;
    HRESULT hr = S_OK;

    if (self_pointer == 0)
    {
        return 0;
    }

    if (!resolve_module_view(xorstr_(L"CalcViewModel.dll"), &calc_view_model))
    {
        return 0;
    }

    owner = (BYTE*)(self_pointer - SELF_TO_OWNER_OFFSET);
    __try
    {
        vtable = *(uintptr_t*)owner;
    }
    __except (EXCEPTION_EXECUTE_HANDLER)
    {
        return 0;
    }

    if (vtable < (uintptr_t)calc_view_model.base || vtable >= (uintptr_t)(calc_view_model.base + calc_view_model.size))
    {
        return 0;
    }

    set_primary_display = resolve_set_primary_display(&calc_view_model);
    if (set_primary_display == NULL)
    {
        return 0;
    }

    if (success)
    {
        hr = WindowsCreateString(xorstr_(L"Correct"), 7u, &result_text);
    }
    else
    {
        hr = WindowsCreateString(xorstr_(L"Incorrect"), 9u, &result_text);
    }

    if (FAILED(hr) || result_text == NULL)
    {
        return 0;
    }

    __try
    {
        hr = set_primary_display(owner, result_text, success ? 0 : 1);
    }
    __except (EXCEPTION_EXECUTE_HANDLER)
    {
        WindowsDeleteString(result_text);
        return 0;
    }
    WindowsDeleteString(result_text);
    return SUCCEEDED(hr);
}

static int run_flagchecker(void)
{
    uint8_t key_bytes[MISTY1_KEY_SIZE];
    uint8_t* flag_bytes = NULL;
    uint8_t* ciphertext = NULL;
    size_t flag_size = 0;
    size_t ciphertext_size = 0;
    int exit_code = 1;

    SecureZeroMemory(key_bytes, sizeof(key_bytes));
    memcpy(key_bytes, kEmbeddedKey, sizeof(key_bytes));

    if (!load_flag_value(&flag_bytes, &flag_size))
    {
        exit_code = 2;
        goto cleanup;
    }

    if (!misty1_encrypt_cbc_pkcs7(key_bytes, kInitializationVector, flag_bytes, flag_size, &ciphertext, &ciphertext_size))
    {
        exit_code = 3;
        goto cleanup;
    }

    if (ciphertext_size == EXPECTED_CIPHERTEXT_SIZE &&
        memcmp(ciphertext, kExpectedCiphertext, EXPECTED_CIPHERTEXT_SIZE) == 0)
    {
        exit_code = 0;
    }
    else
    {
        exit_code = 4;
    }

cleanup:
    if (ciphertext != NULL)
    {
        SecureZeroMemory(ciphertext, ciphertext_size);
        free(ciphertext);
    }

    if (flag_bytes != NULL)
    {
        SecureZeroMemory(flag_bytes, flag_size);
        free(flag_bytes);
    }

    SecureZeroMemory(key_bytes, sizeof(key_bytes));
    return exit_code;
}

extern "C" void __cdecl __security_init_cookie(void);

extern "C" __declspec(safebuffers) DWORD WINAPI FlagCheckerEntry(void* parameter)
{
    int exit_code = 0;

    __security_init_cookie();
    exit_code = run_flagchecker();
    try_apply_result_to_calc((uintptr_t)parameter, exit_code == 0);
    return (DWORD)exit_code;
}
static int load_flag_value(uint8_t** flag_bytes, size_t* flag_size)
{
    DWORD required = GetEnvironmentVariableA(xorstr_("MYSTERY_LOCK_FLAG"), NULL, 0);

    *flag_bytes = NULL;
    *flag_size = 0;

    if (required == 0)
    {
        return 0;
    }

    *flag_bytes = (uint8_t*)malloc(required - 1);
    if (*flag_bytes == NULL)
    {
        return 0;
    }

    if (GetEnvironmentVariableA(xorstr_("MYSTERY_LOCK_FLAG"), (LPSTR)*flag_bytes, required) != required - 1)
    {
        free(*flag_bytes);
        *flag_bytes = NULL;
        return 0;
    }

    *flag_size = required - 1;
    return 1;
}
