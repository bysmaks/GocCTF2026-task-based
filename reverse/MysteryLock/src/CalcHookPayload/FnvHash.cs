namespace PMysteryLock;

internal static class FnvHash
{
    private const uint OffsetBasis = 2166136261;
    private const uint Prime = 16777619;

    internal const uint CalculatorAppDll = 0x16DF655E;
    internal const uint CalcViewModelDll = 0xA946F118;
    internal const uint MysteryLockDll = 0xCBF25F1B;

    internal static uint OrdinalIgnoreCase(string value)
    {
        unchecked
        {
            uint hash = OffsetBasis;
            foreach (char raw in value)
            {
                char ch = raw is >= 'A' and <= 'Z' ? (char)(raw + 32) : raw;
                hash ^= ch;
                hash *= Prime;
            }

            return hash;
        }
    }
}
