using System.Buffers.Binary;
using System.Security.Cryptography;

namespace PMysteryLock;

internal static class CustomCipher
{
    private const int BlockSize = 16;
    private const int CommandKeySize = 32;
    private const int CommandKeyBlockCount = CommandKeySize / BlockSize;
    private const int FullKeySize = 96;
    private const int MaskStartOffset = 0x100;

    internal static byte[] Decrypt(ReadOnlySpan<byte> input, ReadOnlySpan<byte> keyMaterial)
    {
        if (keyMaterial.Length != FullKeySize)
        {
            throw new ArgumentException("10301");
        }

        byte[] output = new byte[input.Length];
        UInt128[] keys =
        [
            ReadUInt128LittleEndian(keyMaterial[..BlockSize]),
            ReadUInt128LittleEndian(keyMaterial.Slice(BlockSize, BlockSize)),
        ];

        Span<byte> blockBuffer = stackalloc byte[BlockSize];
        Span<byte> plainBuffer = stackalloc byte[BlockSize];
        Span<byte> hashInput = stackalloc byte[FullKeySize + sizeof(ulong)];
        keyMaterial.CopyTo(hashInput);
        Span<byte> mask = stackalloc byte[64];

        for (int offset = 0; offset < input.Length; offset += BlockSize)
        {
            int blockLength = Math.Min(BlockSize, input.Length - offset);
            blockBuffer.Clear();
            plainBuffer.Clear();

            input.Slice(offset, blockLength).CopyTo(blockBuffer);
            if (offset >= MaskStartOffset)
            {
                BinaryPrimitives.WriteUInt64LittleEndian(hashInput[FullKeySize..], (ulong)offset);
                SHA512.HashData(hashInput, mask);
                for (int index = 0; index < blockLength; index++)
                {
                    blockBuffer[index] ^= mask[index];
                }
            }

            UInt128 cipherBlock = ReadUInt128LittleEndian(blockBuffer);
            UInt128 plainBlock = unchecked(cipherBlock - keys[(offset / BlockSize) % CommandKeyBlockCount]);
            WriteUInt128LittleEndian(plainBuffer, plainBlock);

            plainBuffer[..blockLength].CopyTo(output.AsSpan(offset, blockLength));
        }

        return output;
    }

    private static UInt128 ReadUInt128LittleEndian(ReadOnlySpan<byte> data)
    {
        if (data.Length < BlockSize)
        {
            throw new ArgumentException("10302");
        }

        UInt128 value = 0;
        for (int index = 0; index < BlockSize; index++)
        {
            value |= (UInt128)data[index] << (index * 8);
        }

        return value;
    }

    private static void WriteUInt128LittleEndian(Span<byte> destination, UInt128 value)
    {
        if (destination.Length < BlockSize)
        {
            throw new ArgumentException("10303");
        }

        for (int index = 0; index < BlockSize; index++)
        {
            destination[index] = (byte)(value >> (index * 8));
        }
    }
}
