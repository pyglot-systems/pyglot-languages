-- Valid Lua 5.4: a local attribute. `<const>` is an ordinary NAME between `<` and
-- `>` in Lua's own syntax, so the profile parses the attribute production and leaves
-- the meaning of the attribute word to the program (see attribute-unknown-name.lua).
local MAX <const> = 64
return MAX
