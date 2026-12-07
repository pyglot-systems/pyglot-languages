-- Call sugar and suffix chains: no parentheses around a string or table argument,
-- method call with implicit self, and a call on a parenthesized expression used as
-- an expression (the statement `(function() ... end)()` is a different shape and is
-- declared unsupported -- see fixtures/unsupported/parenthesized-call-statement.lua).
local receiver = {values = {1, 2}}
function receiver:add(value)
  self.values[#self.values + 1] = value
  return self
end
receiver:add(3)
print"paren-less"
print{1, 2, 3}
local joined = ("a" .. "b"):upper()
local length = joined:len()
return receiver.values, joined, length
