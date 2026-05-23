namespace PMysteryLock;

internal static class PatternScanner
{
    internal static unsafe IntPtr Find(
        IntPtr moduleBase,
        int imageSize,
        ReadOnlySpan<byte> patternBytes,
        ReadOnlySpan<byte> wildcardMask)
    {
        if (patternBytes.Length == 0 || patternBytes.Length != wildcardMask.Length)
        {
            return IntPtr.Zero;
        }

        ReadOnlySpan<byte> image = new((void*)moduleBase, imageSize);
        int end = image.Length - patternBytes.Length;

        for (int offset = 0; offset <= end; offset++)
        {
            bool matched = true;
            for (int index = 0; index < patternBytes.Length; index++)
            {
                if (wildcardMask[index] != 0x00 && image[offset + index] != patternBytes[index])
                {
                    matched = false;
                    break;
                }
            }

            if (matched)
            {
                return IntPtr.Add(moduleBase, offset);
            }
        }

        return IntPtr.Zero;
    }
}
