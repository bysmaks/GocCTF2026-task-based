using System.Buffers.Binary;
using System.Text;

namespace HMysteryLock;

internal static class PeExportResolver
{
    internal static uint GetExportRva(string dllPath, string exportName)
    {
        byte[] image = File.ReadAllBytes(dllPath);

        uint peOffset = ReadUInt32(image, 0x3C);
        ushort sectionCount = ReadUInt16(image, peOffset + 6);
        ushort optionalHeaderSize = ReadUInt16(image, peOffset + 20);
        int optionalHeaderOffset = checked((int)peOffset + 24);

        ushort magic = ReadUInt16(image, optionalHeaderOffset);
        int dataDirectoryOffset = magic switch
        {
            0x20B => optionalHeaderOffset + 112,
            0x10B => optionalHeaderOffset + 96,
            _ => throw new InvalidOperationException("10101"),
        };

        uint exportDirectoryRva = ReadUInt32(image, dataDirectoryOffset);
        if (exportDirectoryRva == 0)
        {
            throw new InvalidOperationException("10102");
        }

        int sectionTableOffset = optionalHeaderOffset + optionalHeaderSize;
        int exportDirectoryOffset = RvaToOffset(image, exportDirectoryRva, sectionTableOffset, sectionCount);

        uint exportDirectorySize = ReadUInt32(image, dataDirectoryOffset + 4);
        uint numberOfNames = ReadUInt32(image, exportDirectoryOffset + 24);
        uint addressOfFunctions = ReadUInt32(image, exportDirectoryOffset + 28);
        uint addressOfNames = ReadUInt32(image, exportDirectoryOffset + 32);
        uint addressOfNameOrdinals = ReadUInt32(image, exportDirectoryOffset + 36);

        int namesOffset = RvaToOffset(image, addressOfNames, sectionTableOffset, sectionCount);
        int ordinalsOffset = RvaToOffset(image, addressOfNameOrdinals, sectionTableOffset, sectionCount);
        int functionsOffset = RvaToOffset(image, addressOfFunctions, sectionTableOffset, sectionCount);

        for (int index = 0; index < numberOfNames; index++)
        {
            uint nameRva = ReadUInt32(image, namesOffset + (index * 4));
            int nameOffset = RvaToOffset(image, nameRva, sectionTableOffset, sectionCount);
            string currentName = ReadAsciiZ(image, nameOffset);
            if (!string.Equals(currentName, exportName, StringComparison.Ordinal))
            {
                continue;
            }

            ushort ordinalIndex = ReadUInt16(image, ordinalsOffset + (index * 2));
            uint functionRva = ReadUInt32(image, functionsOffset + (ordinalIndex * 4));

            if (functionRva >= exportDirectoryRva && functionRva < exportDirectoryRva + exportDirectorySize)
            {
                throw new InvalidOperationException("10103");
            }

            return functionRva;
        }

        throw new InvalidOperationException("10104");
    }

    private static int RvaToOffset(byte[] image, uint rva, int sectionTableOffset, ushort sectionCount)
    {
        for (int index = 0; index < sectionCount; index++)
        {
            int headerOffset = sectionTableOffset + (index * 40);
            uint virtualSize = ReadUInt32(image, headerOffset + 8);
            uint virtualAddress = ReadUInt32(image, headerOffset + 12);
            uint rawSize = ReadUInt32(image, headerOffset + 16);
            uint rawPointer = ReadUInt32(image, headerOffset + 20);

            uint mappedSize = Math.Max(virtualSize, rawSize);
            if (rva < virtualAddress || rva >= virtualAddress + mappedSize)
            {
                continue;
            }

            return checked((int)(rawPointer + (rva - virtualAddress)));
        }

        throw new InvalidOperationException("10105");
    }

    private static string ReadAsciiZ(byte[] image, int offset)
    {
        int end = offset;
        while (end < image.Length && image[end] != 0)
        {
            end++;
        }

        return Encoding.ASCII.GetString(image, offset, end - offset);
    }

    private static ushort ReadUInt16(byte[] buffer, int offset)
    {
        return BinaryPrimitives.ReadUInt16LittleEndian(buffer.AsSpan(offset, sizeof(ushort)));
    }

    private static ushort ReadUInt16(byte[] buffer, uint offset)
    {
        return ReadUInt16(buffer, checked((int)offset));
    }

    private static uint ReadUInt32(byte[] buffer, int offset)
    {
        return BinaryPrimitives.ReadUInt32LittleEndian(buffer.AsSpan(offset, sizeof(uint)));
    }

    private static uint ReadUInt32(byte[] buffer, uint offset)
    {
        return ReadUInt32(buffer, checked((int)offset));
    }
}
