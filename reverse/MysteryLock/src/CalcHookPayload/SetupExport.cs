using System.Runtime.InteropServices;

namespace PMysteryLock;

internal static class SetupExport
{
    [UnmanagedCallersOnly(EntryPoint = "_icall_0")]
    public static int _icall_0(nint outputDirectoryPtr)
    {
        return NativeExports.RunIcall0(outputDirectoryPtr);
    }
}
