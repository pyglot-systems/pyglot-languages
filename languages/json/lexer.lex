# JSON lexer for the RFC 8259 + ECMA-404 (2nd edition) syntax profile.
#
# Authored in native Pyglot lexical notation (quoted literals, character classes,
# reusable fragments, sequence/alternation/postfix) for every rule except STRING.
# STRING is the one rule that keeps a whole-rule raw regex because native classes
# cannot name a control-character range (no \xNN / \uNNNN scalar escape) and a raw
# regex cannot be combined with native atoms or used inside a fragment, so the
# whole rule has to stay raw. See README.md ("Lexical capability gaps").
#
# There is no identifier-shaped rule in this profile, so no lexical dominance
# declarations are needed: no two rules can match the same input with equal length.

# --- structural characters ---------------------------------------------------
LBRACE = "{" -> LBRACE
RBRACE = "}" -> RBRACE
LBRACKET = "[" -> LBRACKET
RBRACKET = "]" -> RBRACKET
COMMA = "," -> COMMA
COLON = ":" -> COLON
TRUE = "true" -> TRUE
FALSE = "false" -> FALSE
NULL = "null" -> NULL

# --- number ------------------------------------------------------------------
# RFC 8259 number = [ minus ] int [ frac ] [ exp ].
# The integer part is `0` or a nonzero-leading digit sequence, so a leading zero
# (`01`) is not a token at all: the scanner stops after `0` and the parser then
# rejects the leftover digit, which is the lexical_failure/unexpected-token
# behaviour the corpus asserts.
fragment DIGIT = [0-9]
NUMBER = "-"? ("0" | [1-9] DIGIT*) ("." DIGIT+)? ([eE] ["+" "-"]? DIGIT+)? -> NUMBER

# --- string ------------------------------------------------------------------
# Raw regex retained deliberately. Three language facts drive it:
#   1. unescaped = any scalar except QUOT, REVERSE SOLIDUS and the C0 controls
#      U+0000-U+001F. Native classes list members as bare or quoted scalars and
#      support only the \t \n \r \\ \" \] \[ \- \^ escapes, so the range bounds
#      U+0000 and U+001F cannot be written;
#   2. \u requires exactly four hex digits. Native notation has ?, * and + only,
#      so a counted repeat has to be spelled out (four fragment references),
#      which is expressible but loses the stated cardinality;
#   3. a raw regex is a whole-rule pattern only, so (1) forces this entire rule
#      raw even though the escape alternatives alone would be native.
# Enumerating the escapes is what makes a malformed escape (`"\q"`, `"\u12g4"`)
# a scanning failure rather than a parser error, and the C0 range is what makes a
# raw control character inside a string a lexical failure. \uXXXX pairs are
# accepted without surrogate-pair validation: an escaped lone surrogate is
# syntactically valid per the RFC grammar (README, "Escape and surrogate policy").
STRING = /"(?:[^"\\\x00-\x1F]|\\["\\\/bfnrt]|\\u[0-9A-Fa-f]{4})*"/ -> STRING

# --- trivia ------------------------------------------------------------------
# Exactly the four JSON whitespace scalars. A broader \s class would accept
# characters (form feed, NEL, NBSP, U+2028/9) that RFC 8259 does not permit
# between structural characters, weakening the profile.
WHITESPACE = [" " \t \r \n]+ -> skip
