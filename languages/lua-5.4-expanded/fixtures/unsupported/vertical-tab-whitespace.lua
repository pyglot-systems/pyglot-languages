-- Lua 5.4 treats this scalar as whitespace: it appears between `local` and its
-- name and between two statements. Valid Lua, rejected by this profile.
locala = 1
local b= 2
print(a + b)
