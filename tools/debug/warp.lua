-- Debug warp (docs/re/debug-tool.md): cold boot -> title -> start a new game, then turn the game's first scene change
-- into the scene asked for. Where a party, flags or money are needed, the event file the game loads next is replaced
-- in RAM by a small bootstrap event made of the game's own commands (join, set flag, start battle, go to scenario).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 3000 --sheet
-- Scene names: scnNNN (event scenario), stgNN (battle), winNN / loseNN (that battle's result), afterNN (the story scene
-- after winning it), chNN (map in chapter NN), or a named one in tools/debug/scene_defs.lua. tools/debug/scenes.tsv
-- lists them all.
-- Options, each --var NAME=VALUE: LV (party level, default 30), GOD=1 (our battle units keep their HP), TEXTLOG=1 (log
-- every string drawn as "TEXT <address> <string>"; 2: "AT <frame> <canvas> <x> <y> <flags> <string>"), BLOB='file' (event
-- built by tools/debug/view.py instead of a scene), STEPS='a > 120 L300' (more input once the scene is up; shorthand in
-- scene_defs.lua), STAY=1 (don't stop when the scene is reached), SCREEN=12 (on the title: the next change of
-- screen, made with STEPS, puts up that one, for a look at the versus menus; list in docs/re/debug-tool.md),
-- RAM=1500 (write main memory to ram.bin in that frame).
-- scene_states.py passes SCENE_FLAG=1 SCENE_VAL=1: "address" 1 is this script's own check result, 1 only while every
-- condition of the scene holds in the game's memory (scene object, scenario and stage number, screen state, windows).
-- No condition is a text, so the same list works on the original and on every build. Lua 5.1.

local r8, r32 = memory.readbyte, memory.readdword
local w8, w32 = memory.writebyte, memory.writedword
local function reg(n) return memory.getregister("arm9.r" .. n) end
local function setreg(n, v) memory.setregister("arm9.r" .. n, v) end

local GAME, MANAGER = 0x020D17E0, 0x020D17E4 -- pointers: saved game data, scene manager
local G_SCENARIO, G_STAGE = 0x23458, 0x2345C
local GOTO_SCENE, NEWGAME_LR = 0x020506D0, 0x0208796C
local LOAD_SCENARIO = 0x0207E7BC -- r1 = scenario number
local LOAD_BLOCK = 0x0207EEE0 -- r0 = block object, r1 = the block's bytes in the file buffer
local DRAW_STRING = 0x02062B90
local EVENT_RUNNING = 0x15C + 0xC00 + 0x6078C -- map scene: number of the running event block, negative = none
-- The JIT skips an exec hook the first time a piece of code runs, so the map is entered once with an event that does
-- nothing (PRIME) and then again with HOST, whose load the hooks do see.
local PRIME = 134
local HOST = 136 -- the largest scenario file, so any bootstrap event fits in its buffer
local NAMES = { [0] = "-", "battle", "map", "shop", "talk", "base", "title", "logo", "credits" }
local SETTLE = 90 -- frames a scene must hold before the run stops

local DEFS = dofile(ROOT .. "tools/debug/scene_defs.lua")
local def
if SCENE and SCENE ~= "" then def = DEFS.get(SCENE) or error("warp.lua: no scene " .. SCENE) end

-- one event block (type 0: starts by itself) of whole commands
local function event(cmds)
  return string.char(0, 0, 0, math.floor(#cmds / 256), #cmds % 256) .. table.concat(cmds)
end

local blob
if BLOB then
  local f = assert(io.open(BLOB:find(":") and BLOB or ROOT .. BLOB, "rb"))
  blob = f:read("*a")
  f:close()
elseif def and def.event then
  blob = event(def.event(LV))
end

local host = HOST -- the scenario whose file gets the next injected event
local scenario = -1 -- number of the last scenario loaded
local warped = not blob and not (def and not def.title)

L.on_exec(GOTO_SCENE, function()
  if reg(1) ~= r32(r32(MANAGER) + 4) then L.log("GOTO " .. reg(1) .. " frame " .. L.frame) end
  if warped or reg(14) ~= NEWGAME_LR then return end
  warped = true
  local g = r32(GAME)
  if def and def.setup then def.setup(g, w8, w32) end
  w32(g + G_SCENARIO, PRIME)
  setreg(1, 2)
  L.log("WARP " .. (SCENE or BLOB) .. " frame " .. L.frame)
end)

L.on_exec(LOAD_SCENARIO, function()
  scenario = reg(1)
  L.log("SCENARIO " .. scenario .. " frame " .. L.frame)
end)

L.on_exec(LOAD_BLOCK, function()
  if not (blob and warped) or scenario ~= host then return end
  local a = reg(1)
  for i = 1, #blob do w8(a + i - 1, blob:byte(i)) end
  w32(reg(0) - 4, 1) -- the loader's block count: only this one
  L.log("EVENT injected in scenario " .. scenario .. " at " .. string.format("%08X", a))
  blob = nil
  if def and def.battle_event and host == HOST then -- the battle's own opening event is replaced too
    blob, host = event(def.battle_event), def.scenario
  end
end)

local now = 0 -- frame
if TEXTLOG then
  local seen = {}
  L.on_exec(DRAW_STRING, function()
    local a = r32(reg(13) + 4)
    -- main memory, or the stack in DTCM, where the game formats its strings
    if (a < 0x02000000 or a >= 0x02400000) and (a < 0x027E0000 or a >= 0x027E4000) then return end
    local b = {}
    for i = 0, 127 do
      local c = r8(a + i)
      if c == 0 then break end
      b[#b + 1] = string.char(c)
    end
    local s = table.concat(b)
    if TEXTLOG == 2 then -- every place too: frame, canvas, x, y (tools/boxscan.py)
      local at = string.format("%08X %d %d %X", reg(0), reg(1), reg(2), r32(reg(13))) -- flags: 10h centred, 20h right
      if s ~= "" and #s > 2 and not seen[at .. s] then L.log("AT " .. now .. " " .. at .. " " .. s) end
      seen[at .. s] = true
      return
    end
    if s ~= "" and seen[a] ~= s then L.log(string.format("TEXT %08X %s", a, s)) end
    seen[a] = s
  end)
end

local function pointer(p) return p >= 0x02000000 and p < 0x02400000 end
local function current() -- scene id (0 while it changes), scene object
  local m = r32(MANAGER)
  if not pointer(m) then return 0, 0 end
  local obj = r32(m)
  if not pointer(obj) then return 0, 0 end
  local vt = r32(obj)
  for i, v in pairs(DEFS.vtables) do if v == vt then return i, obj end end
  return 0, 0
end
local function fading() return r32(r32(MANAGER) + 12) ~= 0 end
local function lit() -- neither screen mostly faded out (MASTER_BRIGHT, 16 = all the way): events fade on their own, and
  return r8(0x0400006C) % 32 < 8 and r8(0x0400106C) % 32 < 8 -- some hold a message on a slightly dimmed screen
end

local function chain(obj, c) -- { offset.., value }: follow the pointers, compare the last word
  local v = obj
  for i = 1, #c - 1 do
    if not pointer(v) then return false end
    v = r32(v + c[i])
  end
  return v == c[#c]
end

-- no SCENE: an edited save (scene_states.py --sav-cases): 1 once a save has been loaded and its scene is on screen;
-- the numbers the game holds are logged for tools/debug_check.py to compare with the file
local loaded
local function save_reached()
  local id = current()
  local g = r32(GAME)
  if id < 1 or id > 5 or fading() or r32(g + 0xC) ~= 1 or not L.route_done() then return false end
  if not loaded then
    loaded = string.format("LOADED scene=%d chapter=%d route=%d place=%d scenario=%d stage=%d money=%d sword=%d hero=%d",
      id, r8(g + 0x23086), r8(g + 0x23086 + 0x59), r8(g + 0x23086 + 0x5A), r32(g + G_SCENARIO), r8(g + G_STAGE),
      r32(g + 0x23080), r8(g + 0x23106), r8(g + 0x470 + 0x976))
    L.log(loaded)
  end
  return true
end

local hero
local function reached()
  if not SCENE then return save_reached() end
  if not def or not warped then return false end
  local id, obj = current()
  if id ~= def.scene or fading() or not lit() then return false end
  if def.scenario and (scenario == def.scenario) == (def.after or false) then return false end
  if def.stage and r8(r32(GAME) + G_STAGE) ~= def.stage then return false end
  if def.duel == true and not (hero and DEFS.level(hero) == (LV or 30) + 1) then return false end
  for _, c in ipairs(def.check or {}) do if not chain(obj, c) then return false end end
  return true
end

local KEY = { u = "up", d = "down", ["<"] = "left", [">"] = "right", s = "start" }
local function press(steps)
  for t in steps:gmatch("%S+") do
    if t:match("^%d+$") then L.press("-", tonumber(t))
    elseif t:match("^L%d+$") then L.press("l", tonumber(t:sub(2))); L.press("-", 20)
    else L.press(KEY[t] or t, 6); L.press("-", 45) end
  end
end

local function goto_scene(id, event_file) -- what the game's own "go to scene" does, minus the current brightness
  w32(r32(GAME) + G_SCENARIO, event_file)
  local m = r32(MANAGER)
  w32(m + 4, id)
  w32(m + 12, 1)
end

local swap
if SCREEN then -- the title's "set up the screen in +2B4": the next change goes to SCREEN instead
  L.on_exec(0x0208A0CC, function()
    if swap then w32(reg(0) + 0x2B4, swap) end
    swap = nil
  end)
end

-- TEXTLOG=2: a message typed to its end is drawn letter by letter, so its first line is logged from the message box
local BOX, typed = { 0x37FC, 0xD58 }, nil -- battle, map: where the scene object keeps the pointer to the box
local function log_typed(n, id, obj)
  local box = BOX[id] and r32(obj + BOX[id]) or 0
  if not pointer(box) or r32(box + 0xC) ~= 1 or r32(box + 0x3A4) ~= 3 then return end
  local b = {}
  for i = 0, 63 do
    local c = r8(box + 0x2DC + i)
    if c == 0 then break end
    b[#b + 1] = string.char(c)
  end
  local s = table.concat(b)
  if s ~= "" and s ~= typed then L.log("AT " .. n .. " 00000000 26 138 0 " .. s) end
  typed = s
end

local lastid, last, wait, held, primed, leaving, arrived = -1, nil, 0, 0, false, false, false
L.on_frame(function(n)
  now = n
  if n == RAM then L.dump_ram("ram.bin") end
  local id, obj = current()
  if TEXTLOG == 2 then log_typed(n, id, obj) end
  if id ~= lastid then
    L.log("AT " .. NAMES[id] .. " (" .. id .. ") frame " .. n)
    lastid = id
  end
  -- title: press A until "new game" goes through (a route file or --mash does it too)
  if not warped and not ROUTE and n > 200 and L.route_done() then L.press("a", 6); L.press("-", 26) end
  if warped and blob and id == 2 and not primed then -- second entry into the map, this time with HOST
    primed = true
    goto_scene(2, HOST)
  end
  -- a scene no event opens (idle map, shops, base): change to it when the bootstrap event is over
  if warped and not blob and def and def.via and not leaving then
    if id == 2 and not fading() and r32(obj + EVENT_RUNNING) >= 0x80000000 then
      leaving = true
      goto_scene(def.scene, 0)
      L.log("LEAVE for scene " .. def.scene .. " frame " .. n)
    end
    return
  end
  if warped and not blob and not arrived and id ~= 0 and not fading() and (not def or id == (def.from or def.scene)) then
    wait = wait + 1
    if wait == 60 then
      arrived = true
      L.log("ARRIVED frame " .. n)
      if def and def.steps then press(def.steps) end
      if STEPS and not SCREEN then press(STEPS) end
    end
  end
  if arrived and SCREEN and L.route_done() then
    swap, SCREEN = SCREEN, nil
    if STEPS then press(STEPS) end
  end
  if arrived and def and def.after and scenario == def.scenario and L.route_done() then
    L.press("a", 6)
    L.press("-", 34)
  end
  if arrived and def and def.duel and not hero and chain(obj, { 0x37F8, 0, 0x020B2050 }) then hero = DEFS.duel(obj) end
  if GOD and arrived and id == 1 then DEFS.god(obj) end
  if warped and def and def.poke and id == def.scene then w32(obj + def.poke[1], def.poke[2]) end
  if SCENE_FLAG then
    local ok = (reached() and 1 or 0) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
    held = ok and arrived and L.route_done() and held + 1 or 0
    if held >= (def and def.hold or SETTLE) and not STAY then L.stop() end
  end
end)
