using System.Runtime.InteropServices;

namespace PMysteryLock;

internal static unsafe class PeImage
{
    private const uint Crc32PolynomialReflected = 0xEDB88320;
    private const int DosHeaderPeOffset = 0x3C;
    private const int SizeOfImageOffset = 0x50;
    private const int FileHeaderOffset = 4;
    private const int NumberOfSectionsOffset = 2;
    private const int SizeOfOptionalHeaderOffset = 16;
    private const int FileHeaderSize = 20;
    private const int SectionHeaderSize = 40;
    private const int SectionNameSize = 8;
    private const int SectionVirtualSizeOffset = 8;
    private const int SectionVirtualAddressOffset = 12;
    private const int SectionRawSizeOffset = 16;

    internal static int GetSizeOfImage(IntPtr moduleBase)
    {
        if (moduleBase == IntPtr.Zero)
        {
            throw new ArgumentException("10401");
        }

        int peOffset = Marshal.ReadInt32(moduleBase, DosHeaderPeOffset);
        return Marshal.ReadInt32(moduleBase, peOffset + SizeOfImageOffset);
    }

    internal static uint GetCrc32(IntPtr moduleBase)
    {
        int imageSize = GetSizeOfImage(moduleBase);
        if (imageSize <= 0)
        {
            throw new InvalidOperationException("10402");
        }

        ReadOnlySpan<byte> textSection = GetTextSection(moduleBase, imageSize);
        return ComputeCrc32(textSection);
    }

    private static ReadOnlySpan<byte> GetTextSection(IntPtr moduleBase, int imageSize)
    {
        int peOffset = Marshal.ReadInt32(moduleBase, DosHeaderPeOffset);
        int fileHeaderOffset = peOffset + FileHeaderOffset;
        ushort sectionCount = (ushort)Marshal.ReadInt16(moduleBase, fileHeaderOffset + NumberOfSectionsOffset);
        ushort optionalHeaderSize = (ushort)Marshal.ReadInt16(moduleBase, fileHeaderOffset + SizeOfOptionalHeaderOffset);
        int sectionTableOffset = fileHeaderOffset + FileHeaderSize + optionalHeaderSize;

        for (int index = 0; index < sectionCount; index++)
        {
            IntPtr sectionHeader = IntPtr.Add(moduleBase, sectionTableOffset + (index * SectionHeaderSize));
            if (!IsTextSection(sectionHeader))
            {
                continue;
            }

            int virtualAddress = Marshal.ReadInt32(sectionHeader, SectionVirtualAddressOffset);
            int virtualSize = Marshal.ReadInt32(sectionHeader, SectionVirtualSizeOffset);
            int rawSize = Marshal.ReadInt32(sectionHeader, SectionRawSizeOffset);
            int sectionSize = virtualSize != 0 ? virtualSize : rawSize;

            if (virtualAddress < 0 || virtualAddress >= imageSize)
            {
                throw new InvalidOperationException("10403");
            }

            int boundedSize = Math.Min(sectionSize, imageSize - virtualAddress);
            if (boundedSize <= 0)
            {
                throw new InvalidOperationException("10404");
            }

            return new ReadOnlySpan<byte>((byte*)moduleBase + virtualAddress, boundedSize);
        }

        throw new InvalidOperationException("10405");
    }

    private static bool IsTextSection(IntPtr sectionHeader)
    {
        ReadOnlySpan<byte> name = new((void*)sectionHeader, SectionNameSize);
        ReadOnlySpan<byte> textName = ".text"u8;
        int actualLength = name.IndexOf((byte)0);
        if (actualLength < 0)
        {
            actualLength = name.Length;
        }

        return actualLength == textName.Length && name[..actualLength].SequenceEqual(textName);
    }

    private static uint ComputeCrc32(ReadOnlySpan<byte> data)
    {
        uint crc = 0xFFFFFFFF;
        foreach (byte value in data)
        {
            crc ^= value;
            for (int bit = 0; bit < 8; bit++)
            {
                if ((crc & 1) != 0)
                {
                    crc = (crc >> 1) ^ Crc32PolynomialReflected;
                }
                else
                {
                    crc >>= 1;
                }
            }
        }

        return ~crc;
    }
}
