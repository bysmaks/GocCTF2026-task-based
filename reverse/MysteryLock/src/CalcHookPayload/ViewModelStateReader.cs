using System.Runtime.InteropServices;

namespace PMysteryLock;

internal static unsafe class ViewModelStateReader
{
    // Recovered from the current CalcViewModel.dll GUI database.
    private const int OwnerOffsetFromHookState = 0x178;
    private const int DisplayValueOffset = 0x40;
    private const int AutomationDisplayOffset = 0xD8;

    [DllImport("combase.dll", ExactSpelling = true)]
    private static extern IntPtr WindowsGetStringRawBuffer(IntPtr hstring, out uint length);

    internal static bool TryGetRawDisplayValue(IntPtr self, out string rawDisplayValue)
    {
        rawDisplayValue = string.Empty;
        return TryGetLocalizedDisplayValue(self, out rawDisplayValue);
    }

    internal static bool TryGetAutomationDisplayValue(IntPtr self, out string automationDisplayValue)
    {
        return TryReadStringField(GetOwner(self), AutomationDisplayOffset, out automationDisplayValue);
    }

    internal static bool TryGetLocalizedDisplayValue(IntPtr self, out string localizedDisplayValue)
    {
        return TryReadStringField(GetOwner(self), DisplayValueOffset, out localizedDisplayValue);
    }

    private static bool TryReadStringField(IntPtr self, int fieldOffset, out string value)
    {
        value = string.Empty;
        if (self == IntPtr.Zero)
        {
            return false;
        }

        IntPtr hstring = Marshal.ReadIntPtr(self, fieldOffset);
        if (hstring == IntPtr.Zero)
        {
            return false;
        }

        IntPtr buffer = WindowsGetStringRawBuffer(hstring, out uint length);
        if (buffer == IntPtr.Zero || length == 0)
        {
            return false;
        }

        value = new string((char*)buffer, 0, checked((int)length));
        return true;
    }

    private static IntPtr GetOwner(IntPtr self)
    {
        if (self == IntPtr.Zero)
        {
            return IntPtr.Zero;
        }

        return IntPtr.Subtract(self, OwnerOffsetFromHookState);
    }
}
