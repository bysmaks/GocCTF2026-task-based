local transcript = os.getenv("ORCHID86_TRANSCRIPT")
local probe_addrs = os.getenv("ORCHID86_PROBE_ADDRS")
local probe_time = tonumber(os.getenv("ORCHID86_PROBE_TIME") or "5.0") or 5.0

if not transcript or transcript == "" then
    emu.print_error("ORCHID86_TRANSCRIPT is not set")
    return
end

local fh, err = io.open(transcript, "rb")
if not fh then
    emu.print_error("unable to open transcript: " .. err)
    return
end

local text = fh:read("*a")
fh:close()

if not text then
    emu.print_error("empty transcript read")
    return
end

local cleaned = {}
for line in text:gmatch("[^\r\n]+") do
    if not line:match("^%s*#") and not line:match("^%s*$") then
        cleaned[#cleaned + 1] = line
    end
end
text = table.concat(cleaned, "\r") .. "\r"

local nk = manager.machine.natkeyboard
emu.print_info(string.format("natkeyboard.can_post=%s", tostring(nk.can_post)))
emu.print_info(string.format("natkeyboard.empty(before)=%s", tostring(nk.empty)))
nk.in_use = true
nk:post(text)
emu.print_info(string.format("posted %d bytes from %s", #text, transcript))
emu.print_info(string.format("natkeyboard.empty(after)=%s", tostring(nk.empty)))

if probe_addrs and probe_addrs ~= "" then
    local cpu = manager.machine.devices[":maincpu"]
    local prog = cpu.spaces["program"]
    local done = false

    emu.register_frame_done(function ()
        if done or emu.time() < probe_time then
            return
        end
        done = true
        for token in probe_addrs:gmatch("[^,]+") do
            local addr = tonumber(token)
            if not addr then
                addr = tonumber(token:gsub("^0x", ""), 16)
            end
            if addr then
                emu.print_info(string.format("probe[%04X]=%02X", addr, prog:read_u8(addr)))
            end
        end
    end)
end
