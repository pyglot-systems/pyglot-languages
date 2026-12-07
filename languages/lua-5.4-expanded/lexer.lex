# Lua 5.4 lexer for the `lua-5.4-expanded` syntax profile.
#
# Every rule except STRING is authored in native Pyglot lexical notation (quoted
# literals, character classes, reusable fragments, sequence/alternation/postfix).
# STRING keeps a whole-rule raw regex, and the reasons are recorded in README.md
# ("Lexical capability gaps"): native classes have no \xNN / \u{...} scalar escape
# for the exact `\xHH` and `\u{HHHH}` forms, there is no counted repetition for
# `\ddd` (one to three digits), and the `\z` skip-whitespace escape needs the
# vertical-tab and form-feed scalars, which native notation cannot name. A raw
# regex is a whole-rule pattern only, so those three facts force the entire rule
# raw even though its alternatives would otherwise be native.
#
# The keyword/identifier split is resolved by the dominance block at the bottom:
# without it `end` would scan as NAME whenever the keyword rule and NAME match the
# same span, and Lua identifiers may not be keywords in any case.

# --- keywords ----------------------------------------------------------------
LOCAL = "local" -> LOCAL
FUNCTION = "function" -> FUNCTION
IF = "if" -> IF
THEN = "then" -> THEN
ELSEIF = "elseif" -> ELSEIF
ELSE = "else" -> ELSE
WHILE = "while" -> WHILE
REPEAT = "repeat" -> REPEAT
UNTIL = "until" -> UNTIL
FOR = "for" -> FOR
IN = "in" -> IN
DO = "do" -> DO
END = "end" -> END
BREAK = "break" -> BREAK
GOTO = "goto" -> GOTO
RETURN = "return" -> RETURN
NIL = "nil" -> NIL
TRUE = "true" -> TRUE
FALSE = "false" -> FALSE
AND = "and" -> AND
OR = "or" -> OR
NOT = "not" -> NOT

# --- identifiers -------------------------------------------------------------
# Lua identifiers are ASCII-only: a non-ASCII letter in a name is a lexical
# failure, which matches lua (the reference implementation never accepts UTF-8
# letters in a name).
fragment ALPHA = [A-Za-z _]
fragment DIGIT = [0-9]
fragment ALNUM = [A-Za-z _ 0-9]
NAME = ALPHA ALNUM* -> NAME

# --- numerals ----------------------------------------------------------------
# Lua 5.4 numerals: decimal with optional fraction and `e` exponent, or hexadecimal
# with optional fraction and `p` exponent. A leading-dot form (`.5`) is legal, a
# trailing-dot form (`5.`) is legal, and neither has a leading-zero restriction --
# `007` and `00.5` are valid Lua numbers, unlike JSON.
#
# The rule is written to consume exactly what the reference lexer consumes for the
# forms it accepts; the interaction with `..` is the documented Lua corner case:
# `1 .. 2` concatenates, while `1..2` scans as `1.` then `.2`, exactly as `lua`
# reports a malformed numeral there.
fragment HEXDIGIT = [0-9A-Fa-f]
fragment SIGN = ["+" \-]
fragment DEC_EXPONENT = [eE] SIGN? DIGIT+
fragment HEX_EXPONENT = [pP] SIGN? DIGIT+
NUMBER = ("0" [xX] HEXDIGIT+ ("." HEXDIGIT*)? HEX_EXPONENT?
        | (DIGIT+ ("." DIGIT*)? | "." DIGIT+) DEC_EXPONENT?) -> NUMBER

# --- strings -----------------------------------------------------------------
# Raw regex retained deliberately. Both quote styles share one escape body; the
# escape set is Lua 5.4's: simple escapes, up to three decimal digits, \xHH,
# \u{...}, \z plus trailing whitespace, and a literal newline (which the class
# bodies forbid outside an escape).
STRING = /"(?:[^"\\\r\n]|\\(?:[abfnrtv"'\\]|[0-9]{1,3}|x[0-9A-Fa-f]{2}|u\{[0-9A-Fa-f]+\}|z[ \t\r\n\v\f]*|\r?\n|\r))*"|'(?:[^'\\\r\n]|\\(?:[abfnrtv"'\\]|[0-9]{1,3}|x[0-9A-Fa-f]{2}|u\{[0-9A-Fa-f]+\}|z[ \t\r\n\v\f]*|\r?\n|\r))*'/ -> STRING

# --- operators and punctuation ------------------------------------------------
# Longest-first matters here: ELLIPSIS before CONCAT before DOT, IDIV before
# SLASH, LE/GE/NE before their single-character parts. The scanner's own maximal
# munch resolves those pairs; the order below documents intent only.
ELLIPSIS = "..." -> ELLIPSIS
CONCAT = ".." -> CONCAT
DBLCOLON = "::" -> DBLCOLON
IDIV = "//" -> IDIV
LE = "<=" -> LE
GE = ">=" -> GE
NE = "~=" -> NE
SHL = "<<" -> SHL
SHR = ">>" -> SHR
EQ = "==" -> EQ
POW = "^" -> POW
BAND = "&" -> BAND
BOR = "|" -> BOR
BITWISE = "~" -> BITWISE
LT = "<" -> LT
GT = ">" -> GT
ASSIGN = "=" -> ASSIGN
PLUS = "+" -> PLUS
MINUS = "-" -> MINUS
STAR = "*" -> STAR
SLASH = "/" -> SLASH
MOD = "%" -> MOD
LENGTH = "#" -> LENGTH
LPAREN = "(" -> LPAREN
RPAREN = ")" -> RPAREN
LBRACKET = "[" -> LBRACKET
RBRACKET = "]" -> RBRACKET
LBRACE = "{" -> LBRACE
RBRACE = "}" -> RBRACE
COMMA = "," -> COMMA
DOT = "." -> DOT
COLON = ":" -> COLON
SEMI = ";" -> SEMI

# --- trivia ------------------------------------------------------------------
# Line comments run to end of line; the block comment `--[[ ... ]]` and the
# level-delimited `--[==[ ... ]==]` forms are NOT modelled (README, "Known
# unsupported"), which is why a `--` at the start of a block comment swallows only
# its first line and the corpus records the resulting failure instead of hiding it.
LINE_COMMENT = "-" "-" [^\r \n]* -> skip
WHITESPACE = [" " \t \r \n]+ -> skip

# --- dominance ---------------------------------------------------------------
LOCAL > NAME
FUNCTION > NAME
IF > NAME
THEN > NAME
ELSEIF > NAME
ELSE > NAME
WHILE > NAME
REPEAT > NAME
UNTIL > NAME
FOR > NAME
IN > NAME
DO > NAME
END > NAME
BREAK > NAME
GOTO > NAME
RETURN > NAME
NIL > NAME
TRUE > NAME
FALSE > NAME
AND > NAME
OR > NAME
NOT > NAME
