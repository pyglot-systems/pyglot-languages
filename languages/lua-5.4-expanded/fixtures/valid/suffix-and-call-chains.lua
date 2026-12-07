-- Suffix and call chains in expression position: Lua's prefixexp recursion lets a
-- field suffix, an index suffix and a call interleave in any order.
local store = {items = {10, 20, 30}, meta = {name = "store"}}
function store:add(item)
  self.items[#self.items + 1] = item
  return self
end
function store:rename(new_name)
  self.meta.name = new_name
  return self
end
store.items[2], store.meta.name = 21, "warehouse"
local added = store:add(40):rename("depot")
local first_count = #store:add(50).items
local nested = store.meta["name"]
local picked = ({7, 8, 9})[2]
local called = store:add(60).meta.name:len()
local wrapped = ("x" .. "y"):rep(2):upper()
return added, first_count, nested, picked, called, wrapped
