using System.Runtime.InteropServices;

namespace PMysteryLock;

internal static unsafe class PayloadNative
{
    private const uint ThreadLocalStoragePointerOffset = 0x58;

    [DllImport("MysteryLock.dll", EntryPoint = "_icall_1", ExactSpelling = true)]
    private static extern byte _icall_1(byte* data, int size, nuint context);

    [DllImport("MysteryLock.dll", EntryPoint = "_icall_2", ExactSpelling = true)]
    private static extern void _icall_2(uint offset, nuint value);

    internal static bool ExecBlob(ReadOnlySpan<byte> data, nuint context)
    {
        if (data.IsEmpty)
        {
            return false;
        }

        fixed (byte* buffer = data)
        {
            return _icall_1(buffer, data.Length, context) != 0;
        }
    }

    internal static void AddThreadLocalStoragePointer(nuint value)
    {
        _icall_2(ThreadLocalStoragePointerOffset, value);
    }
}
