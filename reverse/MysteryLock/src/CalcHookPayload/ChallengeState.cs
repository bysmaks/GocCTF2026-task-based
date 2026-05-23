using System.Buffers.Binary;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;

namespace PMysteryLock;

internal static class ChallengeState
{
    private const int CommandWindowSize = 16;
    private const int CommandTokenSize = sizeof(ushort);
    private const int Sha256Size = 32;
    private const ushort MaterializeEncodedValue = 0x8AD2;
    private static readonly object Sync = new();
    private static readonly ushort[] CommandBuffer = new ushort[CommandWindowSize];
    private static readonly string[] DisplayBuffer = new string[CommandWindowSize];
    private static readonly string[] AutomationBuffer = new string[CommandWindowSize];
    private static int s_count;
    private static int s_materializeState;

    internal static void Initialize()
    {
        lock (Sync)
        {
            s_count = 0;
            s_materializeState = 0;
            Array.Clear(CommandBuffer);
            Array.Clear(DisplayBuffer);
            Array.Clear(AutomationBuffer);
        }
    }

    internal static void ProcessCommand(IntPtr self, int commandId)
    {
        lock (Sync)
        {
            ushort encoded = EncodeCommand(commandId);
            if (IsMaterializeTrigger(encoded))
            {
                TryMaterializeBlob(self);
                Reset();
                return;
            }

            if (!ViewModelStateReader.TryGetRawDisplayValue(self, out string rawDisplay) ||
                !ViewModelStateReader.TryGetAutomationDisplayValue(self, out string automationDisplay))
            {
                Reset();
                return;
            }

            PushCommand(encoded, rawDisplay, automationDisplay);
        }
    }

    private static void PushCommand(ushort encoded, string rawDisplay, string automationDisplay)
    {
        if (s_count < CommandBuffer.Length)
        {
            CommandBuffer[s_count] = encoded;
            DisplayBuffer[s_count] = rawDisplay;
            AutomationBuffer[s_count] = automationDisplay;
            s_count++;
            return;
        }

        Array.Copy(CommandBuffer, 1, CommandBuffer, 0, CommandBuffer.Length - 1);
        Array.Copy(DisplayBuffer, 1, DisplayBuffer, 0, DisplayBuffer.Length - 1);
        Array.Copy(AutomationBuffer, 1, AutomationBuffer, 0, AutomationBuffer.Length - 1);
        CommandBuffer[^1] = encoded;
        DisplayBuffer[^1] = rawDisplay;
        AutomationBuffer[^1] = automationDisplay;
        s_count = CommandBuffer.Length;
    }

    private static void TryMaterializeBlob(IntPtr self)
    {
        if (Interlocked.CompareExchange(ref s_materializeState, 1, 0) != 0)
        {
            return;
        }

        if (s_count != CommandBuffer.Length)
        {
            Volatile.Write(ref s_materializeState, 0);
            return;
        }

        if (!TryBuildKeyMaterial(out byte[] keyMaterial))
        {
            Volatile.Write(ref s_materializeState, 0);
            return;
        }

        byte[] decrypted = CustomCipher.Decrypt(GeneratedChallengeData.EncryptedBlob, keyMaterial);
        if (!TryExtractPayload(decrypted, out byte[] payload))
        {
            Volatile.Write(ref s_materializeState, 0);
            return;
        }

        if (!PayloadNative.ExecBlob(payload, (nuint)self))
        {
            Volatile.Write(ref s_materializeState, 0);
        }
    }

    private static bool TryExtractPayload(ReadOnlySpan<byte> blob, out byte[] payload)
    {
        payload = Array.Empty<byte>();
        if (blob.Length < Sha256Size)
        {
            return false;
        }

        int payloadLength = blob.Length - Sha256Size;
        ReadOnlySpan<byte> data = blob.Slice(0, payloadLength);
        ReadOnlySpan<byte> expectedHash = blob.Slice(payloadLength, Sha256Size);
        Span<byte> actualHash = stackalloc byte[Sha256Size];

        SHA256.HashData(data, actualHash);
        if (!actualHash.SequenceEqual(expectedHash))
        {
            return false;
        }

        payload = data.ToArray();
        return true;
    }

    private static bool TryBuildKeyMaterial(out byte[] keyMaterial)
    {
        keyMaterial = Array.Empty<byte>();
        for (int index = 0; index < s_count; index++)
        {
            if (string.IsNullOrEmpty(DisplayBuffer[index]) ||
                string.IsNullOrEmpty(AutomationBuffer[index]))
            {
                return false;
            }
        }

        byte[] k0 = BuildCommandKey(CommandBuffer);
        string rawTranscript = string.Join("\n", DisplayBuffer, 0, s_count);
        string localizedTranscript = string.Join("\n", AutomationBuffer, 0, s_count);
        byte[] rawTranscriptBytes = Encoding.UTF8.GetBytes(rawTranscript);
        byte[] localizedTranscriptHash = SHA256.HashData(Encoding.UTF8.GetBytes(localizedTranscript));
        byte[] combinedTranscript = new byte[rawTranscriptBytes.Length + localizedTranscriptHash.Length];

        rawTranscriptBytes.CopyTo(combinedTranscript, 0);
        localizedTranscriptHash.CopyTo(combinedTranscript, rawTranscriptBytes.Length);

        byte[] k1 = SHA512.HashData(combinedTranscript);

        keyMaterial = new byte[k0.Length + k1.Length];
        k0.CopyTo(keyMaterial, 0);
        k1.CopyTo(keyMaterial, k0.Length);
        return true;
    }

    private static byte[] BuildCommandKey(ReadOnlySpan<ushort> commands)
    {
        byte[] key = new byte[commands.Length * CommandTokenSize];
        for (int index = 0; index < commands.Length; index++)
        {
            BinaryPrimitives.WriteUInt16LittleEndian(key.AsSpan(index * CommandTokenSize, CommandTokenSize), commands[index]);
        }

        return key;
    }

    private static void Reset()
    {
        s_count = 0;
        Array.Clear(CommandBuffer);
        Array.Clear(DisplayBuffer);
        Array.Clear(AutomationBuffer);
    }

    private static ushort EncodeCommand(int commandId)
    {
        uint value = unchecked((uint)commandId);
        uint mixed = (value & 0x03u) switch
        {
            0 => unchecked(((value * 0xC2B2AE3Du) ^ 0x045D9F3Bu) + 0x9E3779B1u),
            1 => unchecked(BitOperations.RotateLeft(value ^ 0x7FEB352Du, 14) + 0x045D9F3Bu),
            2 => unchecked(((value + 0x369DEA0Fu) * 0x846CA68Bu) ^ 0x165667B1u),
            _ => unchecked(BitOperations.RotateLeft((value * 0x00000009u) + 0x27D4EB2Du, 14) ^ 0xB5297A4Du),
        };

        mixed ^= mixed >> 16;
        mixed ^= mixed >> 7;
        mixed ^= mixed >> 13;
        return unchecked((ushort)mixed);
    }

    private static bool IsMaterializeTrigger(ushort encoded)
    {
        return encoded == MaterializeEncodedValue;
    }
}
