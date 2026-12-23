-- Scene definitions for warp.lua: what each scene name writes, presses and must show to count as reached.
-- Fields: scene = scene id to end on; from = scene id where the input starts (default: scene); scenario, stage = numbers
-- that must be loaded; event = bootstrap event (list of commands, given LV); via = change to the scene after that event;
-- setup = RAM writes on the freshly cleared game data; battle_event = replaces the battle's opening event; steps = input;
-- duel = put an enemy with 1 HP beside the hero (true: reached only once the hero has gained a level); title = no new game;
-- poke = { offset, value } written to the scene object while it runs; hold = frames it must last (default 90);
-- check = { {offset.., value}.. }: follow the pointers from the scene object, the last word must equal value.
local D = {}

-- scene id -> vtable of the scene object the manager holds
D.vtables = { 0x020AF980, 0x020B7B4C, 0x020B7D70, 0x020B7EEC, 0x020B8058, 0x020B95CC, 0x020B91FC, 0x020B9C48 }
local BATTLE, MAP, SHOP, TALK, BASE, TITLE, CREDITS = 1, 2, 3, 4, 5, 6, 8

-- stage number -> scenario that runs at the start of the battle (u16 at 0x11 of the stage file)
local START = { [0] = 5, 11, 17, 19, 23, 29, 31, 34, 36, 42, 49, 51, 53, 59, 65, 70, 72, 79, 80, 82, 88, 94, 99, 101,
  108, 110, 116, 122, 127, 129 }
for n = 30, 70 do START[n] = 138 + 4 * (n - 30) end
for n = 71, 79 do START[n] = 301 + n - 71 end
for n = 80, 93 do START[n] = 311 + n - 80 end

-- scenarios the game opens on the talk screen (scene 4); every other one that is not a battle's runs on the map
local TALKS = {}
for _, n in ipairs({ 9, 15, 27, 40, 47, 57, 63, 68, 77, 86, 92, 97, 106, 114, 120, 125, 136 }) do TALKS[n] = true end

-- event commands (docs/re/scenario.md); numbers are big-endian
local function u16(n) return string.char(math.floor(n / 256), n % 256) end
local function join(id, lv) return string.char(0x0F, id, 0, lv) end
local function flag(i, v) return string.char(0x06, i, v, 0) end
local END = string.char(0x34)
local function battle(n) return string.char(0x1B, n) end
local function goto_scenario(n, where) return string.char(0x19) .. u16(n) .. string.char(where) end -- 0 map, 1 talk
local function outcome(won) return string.char(0x23, won and 0 or 1) end -- quest cleared / quest failed

local function with_party(flags, last)
  return function(lv)
    local t = {}
    for id = 1, 8 do t[#t + 1] = join(id, lv or 30) end
    for _, f in ipairs(flags or {}) do t[#t + 1] = flag(f[1], f[2]) end
    if last then t[#t + 1] = last end
    t[#t + 1] = END
    return t
  end
end

-- saved game data offsets (docs/re/savegame.md)
local ITEMS, QUESTS, MONEY, SHOP_KIND = 0x23106, 0x23460, 0x23080, 0x23454
local function stock(g, w8, w32) -- 9 of every weapon, armour, item and skill; every quest offered; a full purse
  for i = 0, 0x1A6 do w8(g + ITEMS + 2 * i, 9) end
  for i = 0, 0x37 do w32(g + QUESTS + 4 * i, 1) end
  w32(g + MONEY, 1234567)
end
local function shop_kind(k) -- 0 skills, 1 weapons
  return function(g, w8, w32) stock(g, w8, w32); w32(g + SHOP_KIND, k) end
end
-- chapter c on the map: flag 0 = chapter, 0x5A = place, 0x63.. and 0x79 = places open, 0x77 = shop level, 0x76 = the goal
-- shown at the base (next:3 * (flag - 1))
local function chapter(c, place)
  local f = { { 0, c }, { 0x5A, place or 0 }, { 0x79, 1 }, { 0x77, 16 }, { 0x76, c } }
  for i = 0, 17 do f[#f + 1] = { 0x63 + i, 1 } end
  return with_party(f)
end

-- vtables of windows
local YESNO, SETTINGS, SAVELOAD = 0x020B2210, 0x020B1FB8, 0x020B8FDC
local MENU = 0x37F8 -- battle: the open command menu; +4 its window, +0x1C the cursor
local UNITMENU, SYSMENU = 0x020B2050, 0x020B1F7C

-- input shorthand: a b x y l r, u d < > directions, s start (6 frames, then 45 idle); 120 = wait; L300 = hold L
-- from arrival in stage 1 to the hero's open command menu
local SORTIE = "L700 60"
local DEPLOY = SORTIE .. " d a d a d a d d d d a"
local TURN = DEPLOY .. " s a 240 a a L300 200 a 120 a 120 a 60"

local function town(scene, kind, steps, check)
  return { scene = scene, via = true, setup = kind and shop_kind(kind) or stock, event = chapter(5), steps = steps,
           check = check }
end
local function fight(steps, check, more)
  local d = { scene = BATTLE, stage = 1, scenario = START[1], event = with_party(nil, battle(1)), steps = steps,
              check = check }
  for k, v in pairs(more or {}) do d[k] = v end
  return d
end
local function title(steps, state) return { scene = TITLE, title = true, steps = "110 s 60 " .. steps, check = { { 0x2B4, state } } } end
local function ending(n)
  return { scene = CREDITS, from = MAP, event = with_party(nil, goto_scenario(n, 0)), steps = "L1500 a a a L1500 a a a L1500" }
end

D.named = {
  -- title screen
  title_menu = title("", 2),
  title_difficulty = title("a 60", 4),
  title_load = title("d a 60", 3),
  title_versus = title("d d d a 100", 5),
  title_rooms = title("d d d a 100 a 100", 6),
  title_download = title("d d d a 100 d a 100", 8),
  -- the logo scene, told that the save chip failed: "the data couldn't be read"
  card_error = { scene = 7, via = true, event = with_party(), poke = { 0x2B8, 1 }, check = { { 0x2B8, 1 } } },
  -- the roll fades between pages, so it never holds long; the endings below go on to the clear-data save after it
  staff_roll = { scene = CREDITS, scenario = 133, via = true, event = with_party(), steps = "150", hold = 30 },
  -- map
  map = town(MAP, nil, nil, { { 0x2B4, 0 } }),
  map_town = { scene = MAP, via = true, setup = stock, event = chapter(1), steps = "a 60", check = { { 0x2B4, 7 } } },
  name_entry = { scene = MAP, scenario = 4, event = with_party(nil, goto_scenario(4, 0)), steps = "L900 60",
                 check = { { 0x2B4, 6 } } },
  map_save = town(MAP, nil, "x a 60", { { 0xD54, 0, SAVELOAD } }),
  map_load = town(MAP, nil, "x > a 60", { { 0xD54, 0, SAVELOAD } }),
  map_settings = town(MAP, nil, "x > > a", { { 0xD54, 4, 0, SETTINGS } }),
  map_to_title = town(MAP, nil, "x > > > a", { { 0xD54, 4, 0, YESNO } }),
  -- home base
  base = town(BASE, nil, nil, { { 0x2B4, 0 } }),
  base_units = town(BASE, nil, "a", { { 0x2B4, 1 } }),
  base_unit_menu = town(BASE, nil, "a a", { { 0x2B4, 2 } }),
  base_equip = town(BASE, nil, "a a a", { { 0x2B4, 4 } }),
  base_equip_pick = town(BASE, nil, "a a a a", { { 0x2B4, 5 } }),
  base_job = town(BASE, nil, "a a > a", { { 0x2B4, 7 } }),
  base_job_pick = town(BASE, nil, "a a > a a", { { 0x2B4, 8 } }),
  base_items = town(BASE, nil, "> a", { { 0x2B4, 3 } }),
  -- shops
  weapon_shop = town(SHOP, 1, nil, { { 0x2B4, 0 } }),
  weapon_buy = town(SHOP, 1, "a", { { 0x2B4, 2 } }),
  weapon_buy_confirm = town(SHOP, 1, "a > a s", { { 0x2B4, 2 }, { 0x24E0, 0, YESNO } }),
  armour_buy = town(SHOP, 1, "> a", { { 0x2B4, 3 } }),
  item_buy = town(SHOP, 1, "> > a", { { 0x2B4, 4 } }),
  weapon_sell = town(SHOP, 1, "> > > a", { { 0x2B4, 7 } }),
  skill_shop = town(SHOP, 0, nil, { { 0x2B4, 1 } }),
  magic_buy = town(SHOP, 0, "a", { { 0x2B4, 6 } }),
  skill_buy = town(SHOP, 0, "> a", { { 0x2B4, 5 } }),
  -- guild
  guild = town(TALK, nil, nil, { { 0x2B4, 0 } }),
  guild_quests = town(TALK, nil, "a", { { 0x2B4, 1 } }),
  guild_accept = town(TALK, nil, "a a", { { 0x2B4, 1 }, { 0x2484, 0, YESNO } }),
  guild_hire = town(TALK, nil, "> a", { { 0x2B4, 2 } }),
  guild_hire_name = town(TALK, nil, "> a a", { { 0x2B4, 3 } }),
  -- battle: sortie, deployment, turn, menus
  battle_sortie = fight(SORTIE, { { 0x2B8, 14 } }),
  battle_deploy = fight(DEPLOY, { { 0x2B8, 13 } }),
  battle_begin = fight(DEPLOY .. " s a", { { 0x2B8, 11 } }),
  battle_commands = fight(TURN, { { MENU, 0, UNITMENU }, { MENU, 0x1C, 0 } }),
  battle_move = fight(TURN .. " a", { { 0x2B8, 0 }, { 0x2C0, 1 } }),
  battle_attack = fight(TURN .. " > a", { { 0x2B8, 0 }, { 0x2C0, 2 } }),
  battle_special = fight(TURN .. " > > a", { { MENU, 4, 0, 0x020B21A8 } }),
  battle_item = fight(TURN .. " > > > a", { { MENU, 4, 0, 0x020B216C } }),
  battle_wait = fight(TURN .. " > > > > a", { { MENU, 0, UNITMENU }, { MENU, 4, 0, YESNO } }),
  battle_ability = fight(TURN .. " > > > > > a", { { 0x2B8, 16 } }),
  battle_menu = fight(TURN .. " b x", { { MENU, 0, SYSMENU }, { MENU, 4, 0 } }),
  battle_end_turn = fight(TURN .. " b x a", { { MENU, 0, SYSMENU }, { MENU, 4, 0, YESNO }, { MENU, 0x1C, 0 } }),
  battle_units = fight(TURN .. " b x > a", { { 0x2B8, 15 } }),
  battle_settings = fight(TURN .. " b x > > a", { { MENU, 4, 0, SETTINGS } }),
  battle_suspend = fight(TURN .. " b x > > > a", { { MENU, 0, SYSMENU }, { MENU, 4, 0, YESNO }, { MENU, 0x1C, 3 } }),
  -- the hero kills an enemy and gains a level, which also clears the quest and hands out its reward
  battle_level_up = fight(TURN .. " > a > a a 200 L400 30 330", nil, { duel = true }),
  -- the loser's last words: L (skip) is let go before them, and they wait for a button. +37FC is the message box
  battle_dying = fight(TURN .. " > a > a a 200 L200 260", { { 0x37FC, 0xC, 1 } }, { duel = "no level up" }),
}
for _, n in ipairs({ 74, 75, 103, 104, 131, 132 }) do D.named["ending" .. n] = ending(n) end

function D.get(name)
  if D.named[name] then return D.named[name] end
  local how, n = name:match("^(%a+)(%d+)$")
  n = tonumber(n)
  if how == "stg" and START[n] then
    return { scene = BATTLE, stage = n, scenario = START[n], event = with_party(nil, battle(n)) }
  elseif (how == "win" or how == "lose") and START[n] then
    -- 0x65E18: 6 cleared, 7 failed; state 12 = the result banner
    return { scene = BATTLE, stage = n, scenario = START[n], event = with_party(nil, battle(n)),
             battle_event = { outcome(how == "win"), END },
             check = { { 0x65E18, how == "win" and 6 or 7 }, { 0x2B8, 12 } } }
  elseif how == "after" and n <= 70 then -- (71-93: versus maps, no text; 42 goes straight on to scn188) the story scene that follows a won battle, still in the battle scene
    return { scene = BATTLE, stage = n, scenario = START[n], after = true, event = with_party(nil, battle(n)),
             battle_event = { outcome(true), END } } -- warp.lua presses A through the banner and the rewards
  elseif how == "ch" and n >= 1 and n <= 14 then -- the map in that chapter
    return { scene = MAP, via = true, setup = stock, event = chapter(n), check = { { 0x2B4, 0 } } }
  elseif how == "place" and n <= 18 then -- the map with the marker on that place, its name and description above
    return { scene = MAP, via = true, setup = stock, event = chapter(5, n), check = { { 0x2B4, 0 } } }
  elseif how == "scn" then
    local talk = TALKS[n]
    return { scene = talk and TALK or MAP, scenario = n, event = with_party(nil, goto_scenario(n, talk and 1 or 0)) }
  end
end

-- battle units: pointer table at battle + 0x2668; x, y at +974, EXP +977, DEX +984, HP +98C, side +9A8 (2 ours, 4 enemy)
local function units(o, r32)
  local t = {}
  for i = 0, 39 do
    local u = r32(o + 0x2668 + 4 * i)
    if u >= 0x02000000 and u < 0x02400000 then t[#t + 1] = u end
  end
  return t
end
-- put the first enemy with 1 HP to the right of the hero, who can't miss and is 1 EXP short of a level
function D.duel(o)
  local r8, r32, w8, w32 = memory.readbyte, memory.readdword, memory.writebyte, memory.writedword
  local me, foe
  for _, u in ipairs(units(o, r32)) do
    local side = r32(u + 0x9A8)
    if side == 2 and not me then me = u elseif side == 4 and not foe then foe = u end
  end
  w8(me + 0x977, 99)
  memory.writeword(me + 0x984, 999)
  local x, y = r8(me + 0x974) + 1, r8(me + 0x975)
  w8(foe + 0x974, x)
  w8(foe + 0x975, y)
  w32(foe + 8, x * 24 * 4096)
  w32(foe + 12, y * 24 * 4096)
  memory.writeword(foe + 0x98C, 1)
  return me
end

-- @table:N:K in STEPS: record N of a data table in RAM gets the contents of record K, so any entry can be looked at in
-- the panel where the game shows N. @quests:N:K and @jobs:N:K do it to the open list's row N. @names:K gives the
-- party the names of units K..K+19, @goal:K sets the base's goal, @objects:K the objects of a running battle, @terrain:N:K
-- the name of its terrain N.
local TABLES = { quest = { 0x30, 0xDF }, unit = { 0x34, 0x35 }, chip = { 0x38, 0x0E }, item = { 0x3C, 0x6D },
  skill = { 0x40, 0x70 }, protector = { 0x44, 0x67 }, weapon = { 0x48, 0x6D }, job = { 0x4C, 0x5D },
  jobskill = { 0x50, 0x36 }, object = { 0x18, 0x47 } } -- pointer's place behind 020D17E8, record size (data-tables.md)
local LIVE = {
  quests = { table = "quest", at = { 0x66E6D, 0x67CC5, 0x68985 }, size = 0x198,
             fields = { { 0x0D, 0, 16, 1 }, { 0x1D, 0x20, 12, 1 }, { 0x2D, 0x53, 16, 2 }, { 0x4D, 0x93, 18, 8 } } },
  jobs = { table = "job", at = { 0x8DD0, 0xA030 }, size = 0xE0, fields = { { 0, 0, 12, 1 }, { 0x27, 0x20, 18, 3 } } },
}
local pristine, terrain = {}, nil
function D.swap(token)
  local r8, w8, r32 = memory.readbyte, memory.writebyte, memory.readdword
  local g = r32(0x020D17E0)
  local kind, a, b = token:match("^@(%a+):(%d+):?(%d*)$")
  a, b = tonumber(a), tonumber(b)
  local function record(name, n) return r32(0x020D17E8 + TABLES[name][1]) + n * TABLES[name][2] end
  if kind == "names" then
    for i = 0, 19 do
      for k = 0, 11 do w8(g + 0x1700 + i * 0x13DC + k, r8(record("unit", a + i) + k)) end
    end
  elseif kind == "goal" then w8(g + 0x23086 + 0x76, a)
  elseif kind == "objects" then -- the live objects of a battle, copied from the table when it began: name, three lines
    local scene, from = r32(r32(0x020D17E4)), record("object", a)
    for i = 0, 4 do
      local o = r32(scene + 0x6A250 + 4 * i)
      if o >= 0x02000000 and o < 0x02400000 then
        for k = 0, 16 do w8(o + 0x8DC + k, r8(from + k)) end
        for line = 0, 2 do
          for k = 0, 17 do w8(o + 0x8FC + 32 * line + k, r8(from + 0x11 + 18 * line + k)) end
        end
      end
    end
  elseif LIVE[kind] then -- the guild's quests, the jobs to choose from: copied when their scene opened, in several lists
    local live = LIVE[kind]
    local from = record(live.table, b)
    for _, base in ipairs(live.at) do
      for _, f in ipairs(live.fields) do -- { offset in the file, offset in the copy, bytes, lines }
        for line = 0, f[4] - 1 do
          for k = 0, f[3] - 1 do
            w8(r32(r32(0x020D17E4)) + base + a * live.size + f[2] + 32 * line + k, r8(from + f[1] + f[3] * line + k))
          end
        end
      end
    end
  elseif kind == "terrain" then -- likewise, two copies: terrain a gets the name of terrain b
    local scene = r32(r32(0x020D17E4))
    if not terrain then -- the second copy is on the heap, so its place differs between builds: look for terrains 1 and 2
      terrain = { scene + 0x96816 }
      local function same(p, n)
        for k = 0, 5 do if r8(p + 0x30 * n + k) ~= r8(record("chip", n) + k) then return false end end
        return true
      end
      for p = scene + 0xAA000, scene + 0xAB000 do if same(p, 1) and same(p, 2) then terrain[2] = p end end
    end
    for _, copy in ipairs(terrain) do
      for k = 0, 5 do w8(copy + 0x30 * a + k, r8(record("chip", b) + k)) end
    end
  else
    for i = 0, TABLES[kind][2] - 1 do -- record a itself may have been overwritten: keep its first contents
      pristine[a .. kind .. i] = pristine[a .. kind .. i] or r8(record(kind, a) + i)
      w8(record(kind, a) + i, a == b and pristine[a .. kind .. i] or r8(record(kind, b) + i))
    end
  end
end

function D.level(u)return memory.readbyte(u + 0x976) end
-- GOD=1: our units' HP back to 999 every frame
function D.god(o)
  for _, u in ipairs(units(o, memory.readdword)) do
    if memory.readdword(u + 0x9A8) == 2 then memory.writeword(u + 0x98C, 999) end
  end
end

return D
