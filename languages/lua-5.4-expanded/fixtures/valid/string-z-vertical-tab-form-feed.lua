-- Vertical tab and form feed are Lua whitespace, so `\z` swallows them exactly as it
-- swallows spaces: the value keeps only the text around the run.
local packed = "a\zb"
local paged = "c\zd"
local mixed = "e\z 	f"
assert(#packed == 2 and #paged == 2 and #mixed == 2)
