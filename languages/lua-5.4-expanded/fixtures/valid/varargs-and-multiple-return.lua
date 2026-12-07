-- Varargs collected into a table, multiple assignment, and forwarding `...`.
local function record(...)
  local captured = {...}
  return captured[1], captured[#captured], #captured
end
local first, last, count = record("a", "b", "c")
local swapped, original = last, first
return first, last, count, swapped, original
