-- Battle cheat for the agent playtest: our units and guests are back at full HP every frame, enemies fall to one hit.
--   play.py SESSION --rom ROM --state S --script tools/debug/cheat.lua
-- Enemies are lowered to 1 HP, never held there: the game's own write of 0 stands, so they die as usual.
-- Offsets: docs/re/savegame.md (unit), docs/re/debug-tool.md (battle scene). Lua 5.1.
local r16, r32, w16 = memory.readword, memory.readdword, memory.writeword
local MANAGER, BATTLE = 0x020D17E4, 0x020AF980
local OURS, GUEST, ENEMY = 2, 3, 4

local function pointer(p) return p >= 0x02000000 and p < 0x02400000 end

L.on_frame(function()
  local m = r32(MANAGER)
  local scene = pointer(m) and r32(m) or 0
  if not pointer(scene) or r32(scene) ~= BATTLE then return end
  for i = 0, 39 do
    local u = r32(scene + 0x2668 + 4 * i)
    if pointer(u) then
      local side, hp = r32(u + 0x9A8), r16(u + 0x98C)
      if side == ENEMY and hp > 1 then w16(u + 0x98C, 1)
      elseif (side == OURS or side == GUEST) and hp > 0 then w16(u + 0x98C, r16(u + 0x978)) end
    end
  end
end)
