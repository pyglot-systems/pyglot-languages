# Lexer for the strict structural-query syntax.
#
# '#' is an ordinary name character here, not a comment: the raw syntax has no
# comment form. A consumer that reads queries from files may define its own
# line-comment stripping as an adapter concern (the pinned runner's
# --query-file path does exactly that); that adapter is outside this
# description, and inline --query inputs are never comment-stripped.
#
# Partition: N = any scalar except Unicode whitespace, '(' , ')' and '@';
# WORD = N+; FIELD_WORD = N+ ":"; EMPTY_CATEGORY = exactly 'terminal:' or
# 'component:'; CAPTURE = '@' N+. With C = {terminal:, component:}, the word
# classes satisfy C subset F subset W (W = WORD, F = FIELD_WORD).
#
# Longest match is essential and chooses the whole word: 'terminal:STRING' is
# one WORD (a qualified head), 'component::' is one FIELD_WORD (a head whose
# name is ':'), 'field::' is one FIELD_WORD (field name 'field:'), and a lone
# 'terminal:' ties with FIELD_WORD/WORD at length 9 and is resolved by the
# dominance block below into EMPTY_CATEGORY.
#
# The dominance block is written pairwise — FIELD_WORD > WORD,
# EMPTY_CATEGORY > WORD, EMPTY_CATEGORY > FIELD_WORD — rather than relying on
# transitivity: every pair of rules that can match the same input at the same
# length is ordered explicitly, so arbitration never depends on a dominance
# chain inferred through a third rule. It resolves equal-length overlaps
# only; longest match still decides every unequal-length overlap.
#
# Notation: every rule is native except the four that need the Unicode
# White_Space complement — see README.md ("Lexical capability gaps") for the
# capability gaps that force them and the fidelity reason WHITESPACE keeps
# the regex /\s+/ form. EMPTY_CATEGORY is native: an alternation of the two
# category literals, token-equivalent to the raw-regex original (verified by
# identical token streams over the whole fixture corpus and a boundary battery).
LPAREN = "(" -> LPAREN
RPAREN = ")" -> RPAREN
# \s is the Unicode White_Space set, matching Rust's char::is_whitespace used
# by the core compiler: NBSP (U+00A0) is trivia between tokens, while U+001C
# is not whitespace and is name material. The nbsp-trivia and
# control-scalar-in-name fixtures pin both sides of this boundary.
WORD = /[^\s()@]+/ -> WORD
FIELD_WORD = /[^\s()@]+:/ -> FIELD_WORD
# Native alternation of the two empty categories; no capability gap forces a
# raw regex here (unlike the four word rules below).
EMPTY_CATEGORY = ("terminal" | "component") ":" -> EMPTY_CATEGORY
# A capture is '@' immediately followed by a nonempty name: no whitespace is
# allowed between '@' and its name, so a separated '@ name' matches no rule
# here and fails lexically (the core compiler rejects the same input with a
# parse-stage message; both reject).
CAPTURE = /@[^\s()@]+/ -> CAPTURE
WHITESPACE = /\s+/ -> skip

FIELD_WORD > WORD
EMPTY_CATEGORY > WORD
EMPTY_CATEGORY > FIELD_WORD