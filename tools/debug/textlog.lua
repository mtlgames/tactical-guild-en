-- Text hook for human QA sessions (humanqa.py play --hook): logs what the game shows, tools/debug/textcov.py names it.
--   BOX <scenario> <hex>    the message box, its lines joined by 0A
--   DRAW <scenario> <hex>   any other string given to the draw function
-- The bytes are hex because pool tokens (01 a b) and cp932 don't survive a text log. Reads only, writes nothing.
local r8, r32 = memory.readbyte, memory.readdword
local GAME, MANAGER = 0x020D17E0, 0x020D17E4 -- as in warp.lua
local G_SCENARIO = 0x23458
local DRAW_STRING = 0x02062B90
local BOX = { 0x37FC, 0xD58 } -- battle, map: where the scene object keeps the pointer to the message box
local VTABLES = dofile(ROOT .. "tools/debug/scene_defs.lua").vtables
local EVERY = 6-- frames between two looks at the box

local seen = {}
local function event(line)
  if L.event then L.event(line) return end -- humanqa: every read, so a report knows the newest
  if not seen[line] then L.log(line) end
  seen[line] = true
end

local function pointer(p) return p >= 0x02000000 and p < 0x02400000 end
local function scenario()
  local g = r32(GAME)
  return pointer(g) and r32(g + G_SCENARIO) or -1
end

local function hex(a, most)
  local b = {}
  for i = 0, most - 1 do
    local c = r8(a + i)
    if c == 0 then break end
    b[#b + 1] = string.format("%02X", c)
  end
  return table.concat(b), #b
end

L.on_exec(DRAW_STRING, function()
  local a = r32(memory.getregister("arm9.r13") + 4)
  -- main memory, or the stack in DTCM, where the game formats its strings
  if not pointer(a) and (a < 0x027E0000 or a >= 0x027E4000) then return end
  local s, n = hex(a, 128)
  if n > 2 then event("DRAW " .. scenario() .. " " .. s) end -- shorter: a message typed letter by letter
end)

L.on_frame(function(n)
  if n % EVERY ~= 0 then return end
  local m = r32(MANAGER)
  local obj = pointer(m) and r32(m) or 0
  if not pointer(obj) then return end
  local vt, at = r32(obj), nil -- the scene is told by its vtable: the manager's id is only the next scene's
  for id, offset in pairs(BOX) do if VTABLES[id] == vt then at = offset end end
  if not at then return end
  local box = r32(obj + at)
  if not pointer(box) or r32(box + 0xC) ~= 1 then return end
  local lines = {}
  for i = 0, 2 do
    local s, len = hex(box + 0x2DC + i * 0x40, 63)
    if len > 0 then lines[#lines + 1] = s end
  end
  if #lines > 0 then event("BOX " .. scenario() .. " " .. table.concat(lines, "0A")) end
end)
