-- Valid Lua 5.4: an attribute follows the name it binds to, and any name in the list
-- may be plain. Measured with the reference implementation (Lua 5.4.9): with
-- `local limit <const>, step, cache = 64, 2, {}` assigning `limit` later is refused
-- while `step` stays writable, and a plain name in front of an attributed one is
-- accepted as well. The Reference Manual's printed `namelist -> Name {',' Name}
-- attrib?` is looser than the implementation; this profile follows the implementation.
local limit <const>, step, cache = 64, 2, {}
for index = 1, step do
  cache[index] = index * limit
end
step = step + 1
return cache[1], step
