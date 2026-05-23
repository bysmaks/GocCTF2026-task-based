using System.Diagnostics;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

namespace HMysteryLock;

internal static class RemoteInjector
{
    private const uint RequiredProcessAccess =
        NativeMethods.PROCESS_CREATE_THREAD |
        NativeMethods.PROCESS_QUERY_INFORMATION |
        NativeMethods.PROCESS_VM_OPERATION |
        NativeMethods.PROCESS_VM_WRITE |
        NativeMethods.PROCESS_VM_READ;

    internal static void WaitForRemoteModule(int processId, uint moduleFnvHash, TimeSpan timeout)
    {
        Stopwatch stopwatch = Stopwatch.StartNew();
        while (stopwatch.Elapsed < timeout)
        {
            if (FindRemoteModule(processId, moduleFnvHash) != IntPtr.Zero)
            {
                return;
            }

            Thread.Sleep(200);
        }

        throw new TimeoutException("10201");
    }

    internal static int InjectAndCall(int processId, string dllPath, string exportName, string pipeName)
    {
        uint exportRva = PeExportResolver.GetExportRva(dllPath, exportName);
        IntPtr processHandle = NativeMethods.OpenProcess(RequiredProcessAccess, inheritHandle: false, processId);
        if (processHandle == IntPtr.Zero)
        {
            throw new Win32Exception(Marshal.GetLastWin32Error(), "10202");
        }

        IntPtr remoteDllPath = IntPtr.Zero;
        IntPtr remotePipeName = IntPtr.Zero;
        IntPtr loadThread = IntPtr.Zero;
        IntPtr callThread = IntPtr.Zero;

        try
        {
            remoteDllPath = WriteRemoteUnicodeString(processHandle, dllPath);

            IntPtr kernel32 = NativeMethods.GetModuleHandleW("kernel32.dll");
            if (kernel32 == IntPtr.Zero)
            {
                throw new Win32Exception(Marshal.GetLastWin32Error(), "10203");
            }

            IntPtr loadLibrary = NativeMethods.GetProcAddress(kernel32, "LoadLibraryW");
            if (loadLibrary == IntPtr.Zero)
            {
                throw new Win32Exception(Marshal.GetLastWin32Error(), "10204");
            }

            loadThread = NativeMethods.CreateRemoteThread(
                processHandle,
                IntPtr.Zero,
                0,
                loadLibrary,
                remoteDllPath,
                0,
                out _);

            if (loadThread == IntPtr.Zero)
            {
                throw new Win32Exception(Marshal.GetLastWin32Error(), "10205");
            }

            int loadLibraryExitCode = WaitForThread(loadThread, "LoadLibraryW");

            uint injectedModuleFnvHash = FnvHash.OrdinalIgnoreCase(Path.GetFileName(dllPath));
            IntPtr remoteModule = WaitForRemoteModuleBase(processId, injectedModuleFnvHash, TimeSpan.FromSeconds(10), loadLibraryExitCode);
            remotePipeName = WriteRemoteUnicodeString(processHandle, pipeName);

            IntPtr remoteExport = IntPtr.Add(remoteModule, checked((int)exportRva));
            callThread = NativeMethods.CreateRemoteThread(
                processHandle,
                IntPtr.Zero,
                0,
                remoteExport,
                remotePipeName,
                0,
                out _);

            if (callThread == IntPtr.Zero)
            {
                throw new Win32Exception(Marshal.GetLastWin32Error(), "10206");
            }

            return WaitForThread(callThread, exportName);
        }
        finally
        {
            if (callThread != IntPtr.Zero)
            {
                NativeMethods.CloseHandle(callThread);
            }

            if (loadThread != IntPtr.Zero)
            {
                NativeMethods.CloseHandle(loadThread);
            }

            FreeRemote(processHandle, remotePipeName);
            FreeRemote(processHandle, remoteDllPath);
            NativeMethods.CloseHandle(processHandle);
        }
    }

    private static IntPtr WaitForRemoteModuleBase(int processId, uint moduleFnvHash, TimeSpan timeout, int loadLibraryExitCode)
    {
        Stopwatch stopwatch = Stopwatch.StartNew();
        while (stopwatch.Elapsed < timeout)
        {
            IntPtr moduleBase = FindRemoteModule(processId, moduleFnvHash);
            if (moduleBase != IntPtr.Zero)
            {
                return moduleBase;
            }

            Thread.Sleep(200);
        }

        throw new TimeoutException("10207");
    }

    private static IntPtr FindRemoteModule(int processId, uint moduleFnvHash)
    {
        IntPtr snapshot = NativeMethods.CreateToolhelp32Snapshot(
            NativeMethods.TH32CS_SNAPMODULE | NativeMethods.TH32CS_SNAPMODULE32,
            processId);

        if (snapshot == IntPtr.Zero || snapshot == new IntPtr(-1))
        {
            return IntPtr.Zero;
        }

        try
        {
            NativeMethods.MODULEENTRY32W entry = new()
            {
                dwSize = (uint)Marshal.SizeOf<NativeMethods.MODULEENTRY32W>(),
                szExePath = string.Empty,
                szModule = string.Empty,
            };

            if (!NativeMethods.Module32FirstW(snapshot, ref entry))
            {
                return IntPtr.Zero;
            }

            do
            {
                if (FnvHash.OrdinalIgnoreCase(entry.szModule) == moduleFnvHash)
                {
                    return entry.modBaseAddr;
                }
            }
            while (NativeMethods.Module32NextW(snapshot, ref entry));

            return IntPtr.Zero;
        }
        finally
        {
            NativeMethods.CloseHandle(snapshot);
        }
    }

    private static IntPtr WriteRemoteUnicodeString(IntPtr processHandle, string value)
    {
        byte[] bytes = Encoding.Unicode.GetBytes(value + "\0");
        IntPtr remoteBuffer = NativeMethods.VirtualAllocEx(
            processHandle,
            IntPtr.Zero,
            (nuint)bytes.Length,
            NativeMethods.MEM_COMMIT | NativeMethods.MEM_RESERVE,
            NativeMethods.PAGE_READWRITE);

        if (remoteBuffer == IntPtr.Zero)
        {
            throw new Win32Exception(Marshal.GetLastWin32Error(), "10208");
        }

        if (!NativeMethods.WriteProcessMemory(processHandle, remoteBuffer, bytes, (nuint)bytes.Length, out nuint bytesWritten)
            || bytesWritten != (nuint)bytes.Length)
        {
            int error = Marshal.GetLastWin32Error();
            NativeMethods.VirtualFreeEx(processHandle, remoteBuffer, 0, NativeMethods.MEM_RELEASE);
            throw new Win32Exception(error, "10209");
        }

        return remoteBuffer;
    }

    private static int WaitForThread(IntPtr threadHandle, string label)
    {
        uint waitResult = NativeMethods.WaitForSingleObject(threadHandle, 15_000);
        if (waitResult == NativeMethods.WAIT_TIMEOUT)
        {
            throw new TimeoutException("10210");
        }

        if (waitResult != NativeMethods.WAIT_OBJECT_0)
        {
            throw new Win32Exception(Marshal.GetLastWin32Error(), "10211");
        }

        if (!NativeMethods.GetExitCodeThread(threadHandle, out uint exitCode))
        {
            throw new Win32Exception(Marshal.GetLastWin32Error(), "10212");
        }

        return unchecked((int)exitCode);
    }

    private static void FreeRemote(IntPtr processHandle, IntPtr remoteBuffer)
    {
        if (remoteBuffer != IntPtr.Zero)
        {
            NativeMethods.VirtualFreeEx(processHandle, remoteBuffer, 0, NativeMethods.MEM_RELEASE);
        }
    }
}
