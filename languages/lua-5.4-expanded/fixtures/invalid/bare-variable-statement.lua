-- A bare variable is not a statement in Lua: a statement that starts with a name
-- must be an assignment or a call.
local store = {value = 1}
store.value
