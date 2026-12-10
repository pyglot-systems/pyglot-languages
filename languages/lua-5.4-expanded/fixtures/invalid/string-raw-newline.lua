-- Lua 5.4 does not allow a raw line break inside a short literal; only `\z` or the
-- backslash-newline escape may cross a line. A comment line break above is irrelevant.
local bad = "abc
def"
