-- Viewer half of tools/debug/view.py, run after warp.lua with BLOB (the event) and PAGES (messages in it): waits until
-- each message is typed out, shoots page<n>.png, logs "PAGE <n> <line>" for every line the box holds, presses A.
-- Map scene: +D58 message box (+C open, +2DC three lines of 0x40 bytes after sprintf, +3A4 line being typed, 3 = done),
-- +D54 choice window: six labels at +19, 0x40 bytes each.
local r8, r32 = memory.readbyte, memory.readdword
local MANAGER, MAP = 0x020D17E4, 0x020B7B4C
local SHOWN = 8 -- frames a full page is held before the shot (some messages close by themselves after 10)
local CHOICE_SHOWN = 30

local function str(a)
  local b = {}
  for i = 0, 63 do
    local c = r8(a + i)
    if c == 0 then break end
    b[#b + 1] = string.char(c)
  end
  return table.concat(b)
end
local function pointer(p) return p >= 0x02000000 and p < 0x02400000 end

local page, held, leaving = 0, 0, false
L.on_frame(function()
  if HERO then -- the hero's name for %s, up to 11 bytes
    for i = 1, #HERO + 1 do memory.writebyte(r32(0x020D17E0) + 0x1700 + i - 1, HERO:byte(i) or 0) end
  end
  local m = r32(MANAGER)
  local o = pointer(m) and r32(m) or 0
  if not pointer(o) or r32(o) ~= MAP or r32(m + 12) ~= 0 then return end
  local box, win = r32(o + 0xD58), r32(o + 0xD54)
  local choice = pointer(win)
  local full = choice or (pointer(box) and r32(box + 0xC) == 1 and r32(box + 0x3A4) == 3)
  if not full then held, leaving = 0, false; return end
  local kind = "message"
  if choice then -- with its labels: another choice can follow at once
    for i = 0, 5 do kind = kind .. "/" .. str(win + 0x19 + i * 0x40) end
  end
  if leaving then
    if leaving ~= kind then held, leaving = 0, false -- the next page is up already
    elseif L.route_done() then L.press("a", 4); L.press("-", 12) end
    return
  end
  held = held + 1
  if held < (choice and CHOICE_SHOWN or SHOWN) then return end
  page = page + 1
  L.shot("page" .. page .. ".png")
  for i = 0, choice and 5 or 2 do
    local s = choice and str(win + 0x19 + i * 0x40) or str(box + 0x2DC + i * 0x40)
    if s ~= "" then L.log("PAGE " .. page .. " " .. s) end
  end
  leaving = kind
  if page == PAGES then L.stop() end
end)
