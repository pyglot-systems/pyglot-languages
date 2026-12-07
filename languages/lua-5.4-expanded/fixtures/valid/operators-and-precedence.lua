-- The whole Lua 5.4 operator set, with the precedence facts the grammar claims.
local a, b = 12, 10
local bitwise = a & b
local bor = a | b
local bxor = a ~ b
local shifted_left = a >> 2
local shifted_right = b << 1
local integer_quotient = 9 // 2
local remainder = 9 % 4
local quotient = 9 / 2
-- `-2^2` is `-(2^2)` because power binds tighter than unary minus, and the power's
-- right operand is itself a unary expression, so `2^-2` is legal.
local negated_power = -2 ^ 2
local negative_exponent = 2 ^ -2
local power_chain = 2 ^ 3 ^ 2
local length = #"abcd"
local concatenated = "a" .. "b" .. "c"
local negated = -a
local complement = ~a
local logical = not (a < b) and (a >= b or a ~= b)
local equality = {a == b, a <= b, a >= b, a > b, a < b}
return bitwise + bor + bxor + shifted_left + shifted_right + integer_quotient
       + remainder + quotient + negated_power + negative_exponent + power_chain
       + length + #concatenated + negated + complement + (logical and 1 or 0), equality
