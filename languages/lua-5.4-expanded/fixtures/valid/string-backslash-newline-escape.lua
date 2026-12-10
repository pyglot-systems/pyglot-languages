-- A backslash directly before a line break is a newline escape of its own, distinct from
-- `\z`: the break itself becomes part of the value.
local joined = "a\
b"
assert(#joined == 3, #joined)
assert(joined:byte(2) == 10, joined:byte(2))
