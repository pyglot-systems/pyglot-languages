-- Valid Lua 5.4: a to-be-closed local. The `<close>` attribute needs no lexical
-- state, only the attribute production, so this profile parses it; whether the value
-- actually has a __close metamethod is runtime semantics, outside recognition.
local handle <close> = io.open("trace.out", "w")
handle:write("x")
