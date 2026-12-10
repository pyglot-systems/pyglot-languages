-- The run `\z` eats may be empty: at the end of a literal it swallows nothing and the
-- literal still closes.
local tail = "value\z"
assert(#tail == 5, #tail)
