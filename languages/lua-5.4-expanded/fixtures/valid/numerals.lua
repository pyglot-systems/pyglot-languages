-- All Lua 5.4 numeral shapes the profile claims, plus the `..` corner.
local hex_exponent = 0x1p-2
local hex_fraction = 0x1.8p+1
local leading_dot = .5
local trailing_dot = 5.
local padded = 007
local decimal_exponent = 1.5e+3
local integer_division = 9 // 2
local concatenated = 1 .. 2
return hex_exponent + hex_fraction + leading_dot + trailing_dot + padded + decimal_exponent
