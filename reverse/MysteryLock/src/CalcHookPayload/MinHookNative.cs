using System.Runtime.InteropServices;

namespace PMysteryLock;

internal enum MhStatus
{
    Unknown = -1,
    Ok = 0,
    ErrorAlreadyInitialized = 1,
    ErrorNotInitialized = 2,
    ErrorAlreadyCreated = 3,
    ErrorNotCreated = 4,
    ErrorEnabled = 5,
    ErrorDisabled = 6,
    ErrorNotExecutable = 7,
    ErrorUnsupportedFunction = 8,
    ErrorMemoryAlloc = 9,
    ErrorMemoryProtect = 10,
    ErrorModuleNotFound = 11,
    ErrorFunctionNotFound = 12,
}

internal static class MinHookNative
{
    [DllImport("MinHook", EntryPoint = "MH_Initialize", CallingConvention = CallingConvention.Winapi)]
    internal static extern MhStatus Initialize();

    [DllImport("MinHook", EntryPoint = "MH_CreateHook", CallingConvention = CallingConvention.Winapi)]
    internal static extern MhStatus CreateHook(IntPtr target, IntPtr detour, out IntPtr original);

    [DllImport("MinHook", EntryPoint = "MH_EnableHook", CallingConvention = CallingConvention.Winapi)]
    internal static extern MhStatus EnableHook(IntPtr target);
}
