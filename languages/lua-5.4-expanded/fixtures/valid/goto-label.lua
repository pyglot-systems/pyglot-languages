-- goto plus a label placed at the end of its block, the one forward-jump shape
-- Lua's restrictions always allow.
local total = 0
for index = 1, 8 do
  if index % 2 == 0 then
    goto continue
  end
  total = total + index
  ::continue::
end
return total
