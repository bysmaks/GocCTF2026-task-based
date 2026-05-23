using System.Runtime.InteropServices;

namespace PMysteryLock;

internal static unsafe class HookInstaller
{
    private static delegate* unmanaged<IntPtr, int, void> s_originalSendCommand;
    private static int s_backgroundLoopStarted;

    internal static int Install()
    {
        foreach (TargetSpec candidate in HookTargetCatalog.Candidates)
        {
            IntPtr moduleBase = FindLoadedModule(candidate.FnvHash);
            if (moduleBase == IntPtr.Zero)
            {
                continue;
            }

            int imageSize = PeImage.GetSizeOfImage(moduleBase);
            IntPtr patternMatch = PatternScanner.Find(moduleBase, imageSize, candidate.PatternBytes, candidate.WildcardMask);
            if (patternMatch == IntPtr.Zero)
            {
                continue;
            }

            IntPtr targetAddress = IntPtr.Add(patternMatch, candidate.Offset);

            MhStatus status = MinHookNative.Initialize();
            if (status is not (MhStatus.Ok or MhStatus.ErrorAlreadyInitialized))
            {
                return 10;
            }

            IntPtr detour = (IntPtr)(delegate* unmanaged<IntPtr, int, void>)&SendCommandDetour;
            status = MinHookNative.CreateHook(targetAddress, detour, out IntPtr original);
            if (status != MhStatus.Ok)
            {
                return 11;
            }

            s_originalSendCommand = (delegate* unmanaged<IntPtr, int, void>)original;

            status = MinHookNative.EnableHook(targetAddress);
            if (status != MhStatus.Ok)
            {
                return 12;
            }

            EnsureBackgroundLoopStarted();
            return 0;
        }

        EnsureBackgroundLoopStarted();
        return 2;
    }

    private static IntPtr FindLoadedModule(uint moduleFnvHash)
    {
        IntPtr snapshot = NativeMethods.CreateToolhelp32Snapshot(
            NativeMethods.TH32CS_SNAPMODULE | NativeMethods.TH32CS_SNAPMODULE32,
            NativeMethods.GetCurrentProcessId());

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

    [UnmanagedCallersOnly]
    private static void SendCommandDetour(IntPtr self, int commandId)
    {
        s_originalSendCommand(self, commandId);

        try
        {
            ChallengeState.ProcessCommand(self, commandId);
        }
        catch
        {
            // The original dispatch already ran.
        }
    }

    private static void EnsureBackgroundLoopStarted()
    {
        if (Interlocked.CompareExchange(ref s_backgroundLoopStarted, 1, 0) != 0)
        {
            return;
        }

        Thread worker = new(BackgroundLoop)
        {
            IsBackground = true,
            Name = "_1",
        };

        worker.Start();
    }

    private static void BackgroundLoop()
    {
        uint calcDllCRC32 = PeImage.GetCrc32(FindLoadedModule(FnvHash.CalculatorAppDll));
        uint calcViewDllCRC32 = PeImage.GetCrc32(FindLoadedModule(FnvHash.CalcViewModelDll));
        uint ourCRC32 = PeImage.GetCrc32(FindLoadedModule(FnvHash.MysteryLockDll));

        while (true)
        {
            uint newCalcDllCRC32 = PeImage.GetCrc32(FindLoadedModule(FnvHash.CalculatorAppDll));
            uint newCalcViewDllCRC32 = PeImage.GetCrc32(FindLoadedModule(FnvHash.CalcViewModelDll));
            uint newOurCRC32 = PeImage.GetCrc32(FindLoadedModule(FnvHash.MysteryLockDll));

            if (calcDllCRC32 != newCalcDllCRC32 || newCalcViewDllCRC32 != calcViewDllCRC32 || newOurCRC32 != ourCRC32)
            {
                break;
            }

            IntPtr snapshot = NativeMethods.CreateToolhelp32Snapshot(
                NativeMethods.TH32CS_SNAPMODULE | NativeMethods.TH32CS_SNAPMODULE32,
                NativeMethods.GetCurrentProcessId());

            if (snapshot == IntPtr.Zero || snapshot == new IntPtr(-1))
            {
                break;
            }

            bool suspiciousModuleLoaded = false;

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
                    break;
                }

                do
                {
                    if (entry.szModule.Contains("frida", StringComparison.OrdinalIgnoreCase))
                    {
                        suspiciousModuleLoaded = true;
                        break;
                    }
                }
                while (NativeMethods.Module32NextW(snapshot, ref entry));
            }
            finally
            {
                NativeMethods.CloseHandle(snapshot);
            }

            if (suspiciousModuleLoaded)
            {
                break;
            }

            Thread.Sleep(5000);
        }

        // oopsie.
        PayloadNative.AddThreadLocalStoragePointer(unchecked((nuint)Random.Shared.NextInt64()));
    }
}
