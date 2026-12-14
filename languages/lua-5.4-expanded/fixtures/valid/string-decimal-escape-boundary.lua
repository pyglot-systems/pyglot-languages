-- Lua reads a decimal escape's digits greedily -- up to three of them -- and bounds the *value*
-- they spell. A longer digit run therefore leaves its surplus digits as ordinary string content,
-- and a three-digit run that spells more than 255 is refused by the reference lexer (see
-- fixtures/invalid/decimal-escape-too-large.lua). This fixture pins the accepted side of that
-- boundary and asserts the bytes that survive, so
--   lua5.4 languages/lua-5.4-expanded/fixtures/valid/string-decimal-escape-boundary.lua
-- re-checks the value-level claims against the reference interpreter while corpus.json pins the
-- recognition claim (each literal below is one STRING token, closing quote included).
local three_max = "\255"              -- 255: the largest value a decimal escape may spell
local surplus_digit = "\2555"         -- \255, then the literal character '5'
local surplus_run = "\255555"         -- \255, then the literal characters "555"
local one_digit = "\10"               -- value 10, not the two characters "10"
local leading_zero = "\110"           -- three digits with a leading zero: value 110
local zero = "\000"                   -- value 0, an embedded NUL in the value
local zero_then_digit = "\0000"       -- \000, then the literal character '0'
local stops_at_letter = "\25a"        -- a letter ends the digit run: value 25, then 'a'
local digits_after_escape = "\1a999"  -- \1, then the literal characters "a999"
local single_quoted = '\2555'         -- the single-quoted body carries the same boundary

assert(#three_max == 1 and string.byte(three_max, 1) == 255, "three_max")
assert(#surplus_digit == 2 and string.byte(surplus_digit, 1) == 255
    and string.byte(surplus_digit, 2) == string.byte("5"), "surplus_digit")
assert(#surplus_run == 4 and string.byte(surplus_run, 1) == 255
    and string.sub(surplus_run, 2) == "555", "surplus_run")
assert(#one_digit == 1 and string.byte(one_digit, 1) == 10, "one_digit")
assert(#leading_zero == 1 and string.byte(leading_zero, 1) == 110, "leading_zero")
assert(#zero == 1 and string.byte(zero, 1) == 0, "zero")
assert(#zero_then_digit == 2 and string.byte(zero_then_digit, 1) == 0
    and string.byte(zero_then_digit, 2) == string.byte("0"), "zero_then_digit")
assert(#stops_at_letter == 2 and string.byte(stops_at_letter, 1) == 25
    and string.sub(stops_at_letter, 2) == "a", "stops_at_letter")
assert(#digits_after_escape == 5 and string.byte(digits_after_escape, 1) == 1
    and string.sub(digits_after_escape, 2) == "a999", "digits_after_escape")
assert(#single_quoted == 2 and string.byte(single_quoted, 1) == 255
    and string.byte(single_quoted, 2) == string.byte("5"), "single_quoted")
