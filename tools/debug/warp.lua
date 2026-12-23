-- Debug warp (docs/re/debug-tool.md): cold boot -> title -> start a new game, then turn the game's first scene change
-- into the scene asked for. Where a party, flags or money are needed, the event file the game loads next is replaced
-- in RAM by a small bootstrap event made of the game's own commands (join, set flag, start battle, go to scenario).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 1500 --sheet
-- Scene names: scnNNN (event scenario), stgNN (battle), or a named one in tools/debug/scene_defs.lua.
-- Options, each --var NAME=VALUE: LV (party level), GOD=1 (party HP pinned), TEXTLOG=1 (log every string drawn as
-- "TEXT <address> <string>"), BLOB='file' (bootstrap event built by tools/debug/view.py), KEYS='route' (extra input).
-- scene_states.py passes SCENE_FLAG=1 SCENE_VAL=1: "address" 1 is this script's own check result, 1 only while every
-- condition of the scene holds (scene object, scenario or stage number, screen state, text drawn). Lua 5.1.

local r8, r16, r32 = memory.readbyte, memory.readword, memory.readdword
local w8, w32 = memory.writebyte, memory.writedword
local function reg(n) return memory.getregister("arm9.r" .. n) end
local function setreg(n, v) memory.setregister("arm9.r" .. n, v) end

local GAME, MANAGER = 0x020D17E0, 0x020D17E4 -- pointers: saved game data, scene manager
local G_SCENARIO, G_STAGE, G_MONEY = 0x23458, 0x2345C, 0x23080
local GOTO_SCENE, NEWGAME_LR = 0x020506D0, 0x0208796C
local LOAD_SCENARIO = 0x0207E7BC -- r1 = scenario number
local LOAD_BLOCK = 0x0207EEE0 -- r0 = block object, r1 = the block's bytes in the file buffer
-- The JIT skips an exec hook the first time a piece of code runs, so the map is entered once with an event that does
-- nothing (PRIME) and then again with HOST, whose load the hooks do see.
local PRIME = 134
local DRAW_STRING = 0x02062B90
local HOST = 136 -- the largest scenario file, so any bootstrap event fits in its buffer
local NAMES = { "battle", "map", "guild", "talk", "shop", "title", "logo", "credits" }

local DEFS = dofile(ROOT .. "tools/debug/scene_defs.lua")
local def = nil
if SCENE and SCENE ~= "" then
  def = DEFS.get(SCENE)
  if not def then error("warp.lua: no scene " .. SCENE) end
end

-- Bootstrap event: one block (type 0: starts by itself) of single commands.
local function event(cmds)
  return string.char(0, 0, 0, math.floor(#cmds / 256), #cmds % 256) .. table.concat(cmds)
end
local function read_blob(path)
  local f = assert(io.open(ROOT .. path, "rb"))
  local s = f:read("*a")
  f:close()
  return s
end

local blob = nil
if BLOB then blob = read_blob(BLOB) elseif def and def.event then blob = event(def.event(LV)) end

local arrived, scenario, stageseen, drawn = false, -1, -1, {}
local warped = def == nil and not BLOB

L.on_exec(GOTO_SCENE, function()
  if reg(1) ~= r32(r32(MANAGER) + 4) then L.log("GOTO " .. reg(1) .. " frame " .. L.frame) end
  if warped or reg(14) ~= NEWGAME_LR then return end
  warped = true
  local g = r32(GAME)
  if blob then
    w32(g + G_SCENARIO, PRIME)
    setreg(1, 2)
  else
    w32(g + G_SCENARIO, def.scenario)
    setreg(1, def.scene)
  end
  L.log("WARP " .. (SCENE or BLOB) .. " frame " .. L.frame)
end)

L.on_exec(LOAD_SCENARIO, function()
  scenario = reg(1)
  L.log("SCENARIO " .. scenario .. " frame " .. L.frame)
end)

L.on_exec(LOAD_BLOCK, function()
  if not (blob and warped) or scenario ~= HOST then return end
  local a = reg(1)
  for i = 1, #blob do w8(a + i - 1, blob:byte(i)) end
  w32(reg(0) - 4, 1) -- the loader's block count: only this one
  blob = nil
  L.log("EVENT injected at " .. string.format("%08X", a))
end)

if TEXTLOG or def and def.text then
  L.on_exec(DRAW_STRING, function()
    local a = r32(reg(13) + 4)
    if a < 0x02000000 or a >= 0x02400000 then return end
    local b = {}
    for i = 0, 127 do
      local c = r8(a + i)
      if c == 0 then break end
      b[#b + 1] = string.char(c)
    end
    local s = table.concat(b)
    if TEXTLOG and s ~= "" and drawn[a] ~= s then L.log(string.format("TEXT %08X %s", a, s)) end
    drawn[a] = s
    if def and def.text and s:find(def.text, 1, true) then drawn.hit = true end
  end)
end

local function current()
  local m = r32(MANAGER)
  if m < 0x02000000 then return 0, 0 end
  local obj = r32(m)
  if obj < 0x02000000 then return 0, 0 end
  local vt = r32(obj)
  for i, v in pairs(DEFS.vtables) do if v == vt then return i, obj end end
  return 0, obj
end

-- every condition of the scene, checked on the game's own memory
local function reached()
  if not def or not warped then return false end
  local id, obj = current()
  if id ~= def.scene then return false end
  local g = r32(GAME)
  if def.scenario and scenario ~= def.scenario then return false end
  if def.stage and r8(g + G_STAGE) ~= def.stage then return false end
  if def.state and r32(obj + def.state[1]) ~= def.state[2] then return false end
  if def.text and not drawn.hit then return false end
  return r32(r32(MANAGER) + 12) == 0 -- no fade running
end

local function press_route(s)
  for step in s:gmatch("[^;]+") do
    local n, spec = step:match("^%s*(%d+)%s+(%S+)%s*$")
    L.press(spec, tonumber(n))
  end
end

local lastid, last, wait, primed = -1, nil, 0, false
L.on_frame(function(n)
  local id, obj = current()
  if id ~= lastid then
    L.log("AT " .. (NAMES[id] or "?") .. " (" .. id .. ") frame " .. n)
    lastid = id
  end
  -- title: press A until "new game" goes through (a route file or --mash does it too)
  if not warped and not ROUTE and n > 200 and L.route_done() then L.press("a", 6); L.press("-", 26) end
  if warped and blob and id == 2 and not primed then -- second entry into the map, this time with HOST
    primed = true
    local g, m = r32(GAME), r32(MANAGER)
    w32(g + G_SCENARIO, HOST)
    w32(m + 4, 2)
    w32(m + 12, 1)
  end
  if warped and not blob and not arrived and def and id == def.scene and r32(r32(MANAGER) + 12) == 0 then
    wait = wait + 1
    if wait == 60 then
      arrived = true
      L.log("ARRIVED frame " .. n)
      if def.money then w32(r32(GAME) + G_MONEY, def.money) end
      if def.keys then press_route(def.keys) end
      if KEYS then press_route(KEYS) end
    end
  end
  if GOD and arrived then DEFS.god(r32(GAME), r32, w32) end
  if STATELOG and obj ~= 0 then
    local s = r32(obj + STATELOG)
    if s ~= drawn.state then L.log("STATE " .. s .. " frame " .. n); drawn.state = s end
  end
  if SCENE_FLAG then
    local ok = (reached() and 1 or 0) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
