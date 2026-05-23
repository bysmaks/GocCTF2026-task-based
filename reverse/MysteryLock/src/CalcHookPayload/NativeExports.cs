namespace PMysteryLock;

public static class NativeExports
{
    public static int RunIcall0(nint _)
    {
        try
        {
            ChallengeState.Initialize();
            return HookInstaller.Install();
        }
        catch
        {
            return -1;
        }
    }
}
