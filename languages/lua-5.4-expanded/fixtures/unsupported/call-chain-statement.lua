-- Valid Lua 5.4: one functioncall statement whose prefix is itself a call. This
-- profile rejects it for the same reason it rejects a statement that begins with a
-- parenthesized expression: after `f()` the input continues with `(x)()`, and the
-- only way to read that as one statement is a statement beginning with a call
-- prefix. See the note above PrefixStatement in grammar.pyglot.
local trace = ""
local function f()
  trace = trace .. "f"
  return function(argument)
    trace = trace .. "g"
    return function() trace = trace .. "h" end
  end
end
local function x()
  trace = trace .. "x"
  return function() trace = trace .. "y" end
end
f()(x)()
print(trace)
