-- Scene definitions for warp.lua: what each scene name writes, presses and must show to count as reached.
local D = {}

-- scene id -> vtable of the scene object the manager holds
D.vtables = { 0x020AF980, 0x020B7B4C, 0x020B7D70, 0x020B7EEC, 0x020B8058, 0x020B95CC, 0x020B91FC, 0x020B9C48 }
local BATTLE, MAP, TALK = 1, 2, 4

-- stage number -> scenario that runs at the start of the battle (u16 at 0x11 of the stage file)
local START = { [0] = 5, 11, 17, 19, 23, 29, 31, 34, 36, 42, 49, 51, 53, 59, 65, 70, 72, 79, 80, 82, 88, 94, 99, 101,
  108, 110, 116, 122, 127, 129 }
for n = 30, 70 do START[n] = 138 + 4 * (n - 30) end
for n = 71, 79 do START[n] = 301 + n - 71 end
for n = 80, 93 do START[n] = 311 + n - 80 end
D.start = START

-- scenarios the game opens on the talk screen (scene 4); every other one that is not a battle's runs on the map
local TALKS = {}
for _, n in ipairs({ 9, 15, 27, 40, 47, 57, 63, 68, 77, 86, 92, 97, 106, 114, 120, 125, 136 }) do TALKS[n] = true end

-- event commands (docs/re/scenario.md); numbers are big-endian
local function u16(n) return string.char(math.floor(n / 256), n % 256) end
local function join(id, lv) return string.char(0x0F, id, 0, lv) end
local function flag(i, v) return string.char(0x06, i, v, 0) end
local END = string.char(0x34)
local function battle(n) return string.char(0x1B, n) end
local function goto_scenario(n, where) return string.char(0x19) .. u16(n) .. string.char(where) end -- where: 0 map, 1 talk

local function party(lv)
  local t = {}
  for id = 1, 8 do t[#t + 1] = join(id, lv or 30) end
  return t
end
local function with_party(flags, last)
  return function(lv)
    local t = party(lv)
    for _, f in ipairs(flags or {}) do t[#t + 1] = flag(f[1], f[2]) end
    t[#t + 1] = last
    t[#t + 1] = END
    return t
  end
end

-- Named scenes: scene = the scene id to end on; event = bootstrap event; keys = input once there.
D.named = {
  boot = { scene = 6, title = true },
}

function D.get(name)
  local n = name:match("^stg(%d+)$")
  if n then
    n = tonumber(n)
    return { scene = BATTLE, stage = n, scenario = START[n], event = with_party(nil, battle(n)) }
  end
  n = name:match("^scn(%d+)$")
  if n then
    n = tonumber(n)
    local talk = TALKS[n]
    return { scene = talk and TALK or MAP, scenario = n, event = with_party(nil, goto_scenario(n, talk and 1 or 0)) }
  end
  return D.named[name]
end

-- GOD=1: every party member's HP back to its maximum, each frame (filled in once the battle HP fields are known)
function D.god() end

return D
