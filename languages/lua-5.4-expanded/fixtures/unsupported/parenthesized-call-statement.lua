-- Valid Lua 5.4: a statement may begin with a parenthesized call prefix. This
-- profile excludes it because admitting it alongside the call continuation is not
-- LR(1)-decidable; see the note above PrefixStatement in grammar.pyglot.
local function make()
  return function() return 1 end
end
(make())()
;(function() return 2 end)()
return make
