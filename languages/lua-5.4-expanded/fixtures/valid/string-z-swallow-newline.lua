-- `\z` swallows a run of Lua whitespace, including the line break and the indentation of
-- a continuation line, so a long literal can be laid out over several lines.
local greeting = "hello \z
  	  world"
local crlf = "line\z
     break"
assert(#greeting == 11, #greeting)
assert(#crlf == 9, #crlf)
