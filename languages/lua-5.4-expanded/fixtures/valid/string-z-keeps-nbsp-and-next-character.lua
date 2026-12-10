-- NBSP is not Lua whitespace, so `\z` stops in front of it and it survives in the value,
-- and a non-whitespace character after `\z` is simply the next character of the string.
local nbsp = "a\z b"
local nextchar = "a\zbc"
assert(#nbsp == 4, #nbsp)
assert(#nextchar == 3, #nextchar)
