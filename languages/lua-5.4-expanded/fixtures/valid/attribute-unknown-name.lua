-- Valid Lua 5.4 *syntax*, rejected by `luac -p` as a compile-time semantic check
-- ("unknown attribute 'accumulative'"): Lua's own grammar takes any NAME between `<`
-- and `>` and resolves the meaningful ones (`const`, `close`) later. This profile is a
-- syntax profile, so it accepts; README.md records this as the one place where the
-- constrained Lua oracle is deliberately not authoritative.
local cache <accumulative> = {}
return cache
