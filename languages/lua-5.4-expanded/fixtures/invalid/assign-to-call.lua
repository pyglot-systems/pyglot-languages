-- A call result is not an assignment target: `f()` is a functioncall, and Lua
-- accepts only variables on the left of `=`.
local f = function() return 1 end
f() = 2
