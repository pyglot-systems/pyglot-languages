# Lua 5.4 — expanded syntax profile

Recognition of Lua 5.4 *syntax* for a deliberately expanded subset: the expression-and-statement workload that real
programs are written in, with the constructs that this profile cannot express named one by one below. Nothing here
evaluates a program, decodes a numeral or a string escape, or applies Lua's compile-time constraints — those are
consumer and target-language decisions, kept out of the description.

| Field | Value |
|---|---|
| Identity | `lua-5.4-expanded` / Lua `5.4` / profile `expanded-syntax` |
| Subset status | `subset`: a named part of Lua 5.4 syntax is out of scope (see *Known unsupported*) |
| Status | `candidate` (see *Status* below for what is missing before `usable`) |
| Description | `language.pyglot` — one combined concise source: a `lexer` section (native Pyglot lexical notation, **no** raw-regex rule) and a `parser` section (named terminals as emitted lexical rules, no lexical definitions) |
| Corpus | `corpus.json` — 18 valid + 16 invalid cases; `coverage-gaps.json` — 7 declared-unsupported cases |
| Oracle | PUC-Rio `luac5.4 -p` — compared by `scripts/check_lua_oracle.py`, **constrained** (see *Independent comparison*) |

## Files

```text
language.json          manifest: identity, declared scope, provenance, corpus and oracle metadata
language.pyglot        the description: a `lexer` section (keywords, names, numerals, short strings,
                       operators, line-comment + whitespace skips) and a `parser` section (axiom Chunk,
                       statements, expressions, precedence chain, suffix/call chains)
corpus.json            conformance runner manifest (valid + invalid Lua)
coverage-gaps.json     gap runner manifest: valid Lua that this profile rejects, with the current failure pinned
fixtures/valid/        18 inputs that must be recognised
fixtures/invalid/      16 inputs that must be rejected, each with an expected failure category and byte span
fixtures/unsupported/  7 inputs that are valid Lua 5.4 and are NOT recognised here
```

## Consuming this description

The directory is self-contained: both runner manifests resolve the one combined description and the fixtures inside
it, so a checkout, a vendor copy and a development override are used the same way — by explicit path.

```sh
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json
pyglot-lab corpus languages/lua-5.4-expanded/coverage-gaps.json
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json --evidence tokens --format json
python3 scripts/check_lua_oracle.py            # oracle differential, see below
```

`corpus` is the entry point that loads a combined source: a manifest names exactly one description entry, either a split
grammar+lexer pair or one section-marked combined file, and `--evidence tokens` adds the per-case scanner observations
(terminal identity, authored rule name, byte span, stop cause) that the claims below rest on. The other verbs of the
pinned runner (`tools/pyglot-pin.json`) still take the split forms — `check GRAMMAR.pyglot`,
`scan LEXER_SOURCE --input FILE`, `parse GRAMMAR.pyglot --lexer LEXER_SOURCE --input FILE` — so this file is not one of
their arguments: `check` reads it as a grammar and `scan` as a lexer source, and the two fail at the *same* byte — the
`lexer` section header read as a rule name, reported on the first token that follows it as
`Source(GrammarSourceError { kind: ExpectedEquals, … })` and `LexerSourceError { kind: ExpectedEquals, … }` — because
neither front end knows the other's section form; `parse` refuses the file outright without a separate `--lexer`. The
span is not quoted here because it is an absolute byte offset into a file this change keeps editing; what is stable is
that the two verbs name the same one. That retires the split pair's plan-health verb rather than hiding plan health: the
corpus run builds one scanner plan and one ELR(1) plan for the whole manifest before executing a case, and a description
whose plan cannot be built exits 1 with `grammar_conflict: parser generation found N conflict(s)` (measured with a
deliberately conflicted combined source) or a `combined_source: …` error carrying the byte span. A generator conflict is
never reported as a language fact: this collection does not ship a grammar whose plan does not build.

## Covered constructs

Specification support and tested scope are the same list here: every construct below is exercised by a fixture in
`corpus.json`, which the pinned runner executes through the real scanner and parser.

- A chunk is a block, and a block is statements with **at most one trailing `return`** — `return` then a statement is
  rejected, matching the reference parser (`fixtures/invalid/statement-after-return.lua`).
- Blocks and all five control-flow forms: `if`/`elseif`/`else`/`end`, `while … do … end`, `repeat … until`, numeric
  `for` (with an optional constant step), generic `for` over an explist, and `do … end`.
- `break`, `goto NAME`, labels `::NAME::`. Recognition only: label scoping and `break` placement are Lua compiler
  semantics, so `goto`-into-a-scope is not asserted either way.
- Local declarations with or without an explist, and Lua 5.4 **local attributes**: an attribute `<name>` follows the
  name it binds to and any name in the list may be plain. Measured against Lua 5.4.9 rather than taken from the
  manual's printed grammar, which is looser — see the note above `AttributedName` in `language.pyglot`.
- `local function` and global function definitions with dotted and colon names (`function a.b.c:d(…)`), including the
  `function (…) end` paren-less-parameters form.
- Calls in every Lua spelling: `f(…)`, `f"a"`, `f{1, 2}`, `o:m(…)`, and calls in expression position (`local x =
  record("a", "b")`, `("a" .. "b"):upper()`).
- The complete `prefixexp` suffix chain: a name or a parenthesized expression followed by any interleaving of `.name`,
  `[exp]` and call suffixes, `store:add(40):rename("depot").owner = "acme"` included.
- Table constructors with all three field forms and both separators, including a trailing separator.
- Multiple assignment with suffixed targets (`t.a[1], u.b = 1, 2`).
- The whole 5.4 operator set with Lua's precedence chain and the two right-associative operators (`..`, `^`), unary
  `not`/`-`/`#`/`~`, and the documented `2 ^ 3 ^ 2 == 512` versus `-2 ^ 2 == -4` interaction.
- Varargs as a parameter list and as an expression; multiple return values.
- Numerals: decimal with optional fraction and `e` exponent, hexadecimal with optional fraction and `p` exponent,
  leading-dot and trailing-dot forms, **no leading-zero restriction** (`007`, `00.5` are valid Lua numerals, unlike
  JSON), and the `1..2` scan split the reference lexer produces.
- Short strings with the Lua 5.4 escape set: simple escapes, up to three decimal digits **whose value is at most 255**
  (`\256` is a lexical failure, `\2555` is `\255` plus a content digit — see *The `\ddd` escape*), `\xHH`, `\u{…}`,
  `\z` plus trailing whitespace, and an escaped literal newline.
- Line comments `--` to end of line, and the four whitespace scalars space, tab, CR, LF as trivia.
- Exact UTF-8 byte spans for every token, and the authored rule identity that produced it
  (`pyglot-lab corpus … --evidence tokens`; the split-form `scan` verb no longer loads this file — see
  *Consuming this description*).

## Known unsupported / deliberately out of scope

Each item below is **valid Lua 5.4 that this profile rejects**, and each has a fixture in `fixtures/unsupported/`
executed by `coverage-gaps.json`. They are *not* in `corpus.json`: "this profile rejects it" is a coverage statement
about Pyglot, not a claim that the input is invalid Lua, and conflating the two would let a description look conformant
by moving real programs into the invalid column.

| Fixture | Why it is rejected | What is actually needed |
|---|---|---|
| `long-bracket-string.lua` | `[[ … ]]` and `[=[ … ]=]` require the closer to carry the opener's `=`-count | stateful token acquisition (see below) |
| `long-comment.lua` | same delimiter pairing, plus the line-comment skip rule wins first and swallows the rest of the opening line, so the *following* comment prose is lexed as code — the gap case pins the resulting mis-lex | stateful acquisition that can intercept a skipped construct |
| `interpreter-line.lua` | a `#` first line is a comment only at byte 0 | position-dependent rule participation |
| `call-chain-statement.lua` | `f()(x)()` — a statement whose prefix is itself a call | LR(1) boundary, see below |
| `parenthesized-call-statement.lua` | `(make())()` — a statement that begins with a parenthesized call prefix | LR(1) boundary, see below |
| `vertical-tab-whitespace.lua`, `form-feed-whitespace.lua` | U+000B and U+000C are trivia in Lua 5.4.9 (measured); this profile's `WHITESPACE` rule names four scalars, so the first of them fails as `lexical_failure` at its own byte | nothing is missing in notation: `STRING`'s own `\z` run names both scalars in a native class. Widening trivia is a change to the accepted language, deliberately not taken — see "Inter-token whitespace" below |

**The statement-prefix boundary, stated exactly.** Lua's `functioncall`-as-statement plus `expr -> expr args` means a
`(` after a completed prefix expression must *simultaneously* shift (as a call continuation, which Lua's greedy reading
of `f` newline `(x)()` requires) and reduce (so the next statement may begin with `(`). One lookahead token cannot do
both. The minimized witness, verified against the pinned generator:

```text
Chunk = Statement* ; Statement = Expr | ParenStatement ; Expr = NAME Args* ; Args = LPAREN RPAREN ;
ParenStatement = LPAREN NAME RPAREN Args
→ parser generation found 2 conflict(s): ShiftReduce on LPAREN, ShiftReduce on LPAREN
```

The full grammar reports 16 such conflicts. The profile keeps the call continuation — the whole corpus depends on
calls in expression position — and declares the parenthesized statement prefix unsupported. Shrinking the grammar to
silently drop `f(x)(y)` instead would have been the larger lie.

**Why finite scanning cannot express long brackets.** A bounded regex was tried, not assumed. Adding
`LONG_STRING = /[\[\[][\s\S]*[\]\]]]/ -> STRING` to the lexer and scanning two ordinary long strings:

```text
token STRING rule LexicalRuleId(25) bytes 10..35 lexeme "[[one]]\nlocal b = [[two]]"
```

One token swallowing a statement boundary: with the scanner's longest-match arbitration, the level-0 approximation
runs to the *last* `]]` in the file. The same rule on a level-1 construct truncates at the near-miss closer —
`[=[inner ]] still]=]` lexes as `STRING` `[=[inner ]]` (bytes 10..21) and the rest becomes garbage. A long-bracket
token is not a regular language: the opener's `=`-count must be remembered while scanning, and near-closers of other
levels are content. That is *stateful acquisition*, a different kind of scanner from a finite recognizer, and this
description does not pretend otherwise.

**Why finite scanning cannot express the interpreter line.** Adding the obvious skip rule
`INTERPRETER_LINE = "#" [^\r\n]* -> skip` does not even build: the scanner validator refuses the plan with a lexical
conflict witness `"#"` between `LENGTH` and `INTERPRETER_LINE` and no dominance edge able to settle it. Lua's rule is
"if byte 0 is `#`, the first line is a comment", which is a statement about one position, not a regular language over
the whole input — and `#` is also the length operator everywhere else (`#t`, `#"abcd"`).

**Outside recognition entirely.** Everything the reference *compiler* checks beyond syntax: `goto` into the scope of a
label, duplicate labels, `<const>` without an initializer, **unknown attribute names**, `break` not last in a block,
numeric-for step constants, varargs outside a vararg function. A syntax profile neither claims nor rejects them; no
fixture asserts either verdict, and *Independent comparison* explains where that makes the oracle non-authoritative.

## Lexical capability gaps

Two different kinds of gap, kept apart on purpose.

*Finite-expression gaps* (the rule is regular, the notation could not write it). **These three are closed**; they are
kept here because they are the reason `STRING` was a raw regex for so long, and because the *inter-token whitespace*
finding below is the same notation seen from a rule that still has not been rewritten.

| Gap | Was missing | Now |
|---|---|---|
| G1 | scalar escapes in native character classes (`\v`, `\f`, `\xNN`, `\u{…}`) | closed by core `78c5f7a1d191` (ancestor of the pinned revision); `STRING`'s `\z` run names all six scalars |
| G2 | counted repetition `{n}` / `{n,m}` | closed by core `9dba7d00b0a0`; `\xHH` is `HEXDIGIT{2}`, and the decimal escape still uses counted repeats (`DIGIT{1,2}`, `DIGIT{2}`) inside the value-bound shape explained in *The `\ddd` escape* |
| G3 | a raw regex is a whole-rule pattern only | no longer binding: `STRING` is one named rule over seven named fragments (`LONG_DECIMAL_ESCAPE`, `SHORT_DECIMAL_ESCAPE`, `NONDECIMAL_ESCAPE`, `DOUBLE_NONDIGIT_UNIT`, `SINGLE_NONDIGIT_UNIT`, `DOUBLE_QUOTED_BODY`, `SINGLE_QUOTED_BODY`), and this description ships **no** raw regex |

`language.json` therefore declares **no** required capability at all (`required_capabilities: []`): the raw-regex
declaration was this profile's only one. The validator's check runs in the other direction — a *declared*
`lexer-source.raw-regex` justification must be backed by raw rules that really exist in the description — so this
profile simply has nothing left to justify, and C# is now the only description in the collection carrying that
declaration.

*Acquisition gaps* (the construct is not regular, so no notation change fixes it): long-bracket strings and long
comments need remembered delimiter state; the interpreter line needs position-dependent participation.

This was tested rather than argued, in [`consumers/lua-long-bracket/`](../../consumers/lua-long-bracket/README.md): the
pinned core does expose host-driven acquisition (`ContextualScanner` takes an explicit cursor and a per-request rule
participation set, and its proposals carry scanner, plan and cursor identity), and with the delimiter count held in host
state the long-bracket cases below **parse through the real ELR(1) parser with exact global spans**. What the pinned API
still does not express is recorded there with its measurements — contexts are admitted only at plan construction, so a
*streaming* consumer cannot widen its level family; skip rules join every context and cannot be excluded, which is also
why long comments stay a gap here rather than becoming a consumer feature; and `Eof` after a speculative skip carries no
position, so `TokenSource::eof_location`'s post-whitespace position is not obtainable. Those are contract requirements
for the core lexical owner, reported with their discriminating experiments. They are not papered over with a Lua-specific
hook, a lexer mode, or a bounded regex.

### Inter-token whitespace: measured narrower than Lua 5.4

Measured with Lua 5.4.9 (`lua5.4` to run, `luac5.4 -p` to parse) using each candidate scalar between `local` and its
name *and* between two statements, so a scalar only counts as trivia if the program runs and prints `3`:

| Scalar between tokens | Lua 5.4.9 (run and parse) | This profile |
|---|---|---|
| U+0020 space, U+0009 tab, U+000A LF, U+000D CR | trivia | trivia |
| **U+000B vertical tab, U+000C form feed** | **trivia** | **rejected** (`lexical_failure` at the scalar's byte) |
| U+0000 NUL, U+001C file separator | rejected | rejected |
| U+00A0 NBSP, U+0085 NEL, U+2028 line separator, U+3000 ideographic space | rejected | rejected |

So this profile is narrower than the language by exactly two scalars, and the gap is declared rather than smoothed
over: `fixtures/unsupported/vertical-tab-whitespace.lua` and `form-feed-whitespace.lua` are valid Lua 5.4 — both
reference tools accept them, and the differential keeps asserting that — and pin the rejection and its span. The
faithful rule is `WHITESPACE = [" " \t \r \n \v \f]+ -> skip`. Nothing blocks writing it any more — `STRING`'s own
`\z` run names both scalars in a native class — so it is now a one-rule edit with no notation dependency at all, and
it is **deliberately not taken**: it widens the accepted language by exactly two inputs, and a spelling migration does
not smuggle a language change along with one. The two gap fixtures stay red for that reason, and they are the reason
the widening, when it is taken, will be taken on evidence.

The gap is confirmed to be *inter-token trivia only*: a raw U+000B or U+000C inside a short string and inside a line comment is accepted by Lua 5.4.9 and by this profile alike (measured), because `STRING` excludes only quote, backslash, CR and LF and `LINE_COMMENT` runs to the first CR or LF. So the migration touches one rule and nothing else.

**This is not an invitation to use a Unicode whitespace class.** Lua 5.4.9 rejects NBSP, NEL, U+2028 and U+3000
between tokens (measured above), so `\s`, `\p{White_Space}` or any host `" ".isspace()`-style notion would accept four
inputs the language rejects while trying to fix two. The target rule is exactly six named ASCII scalars.

### The `\z` escape: measured agreement, and what the corpus can actually pin

`STRING`'s escape set spells the non-decimal escapes as the fragment rule `NONDECIMAL_ESCAPE`, whose `\z` run is
`[" " \t \r \n \v \f]*`. That class is exactly the six-scalar set the trivia measurement above established, and it was
checked against the reference with a byte-level discriminator: each fixture computes the length of the string it builds
*and* the bytes that survived, so "the scalar was swallowed by `\z`" and
"the scalar was left in the value" are two different observations rather than a guess from acceptance.

| Input after `\z` | Lua 5.4.9 (measured value) | This profile | Pinned as |
|---|---|---|---|
| a line break plus continuation indentation | `"hello world"` | accepted | `string-z-swallow-newline` (valid) |
| CRLF then spaces | `"linebreak"` | accepted | same fixture |
| VT, FF, and a VT-space-tab-FF run | `"ab"`, `"cd"`, `"ef"` — 2 bytes each | accepted | `string-z-vertical-tab-form-feed` (valid) |
| end of the literal (`"value\z"`) | `"value"` — the eaten run may be empty | accepted | `string-z-end-of-string` (valid) |
| NBSP, then a plain letter | NBSP survives (4 bytes); `"abc"` | accepted | `string-z-keeps-nbsp-and-next-character` (valid) |
| a line break with no escape at all | **rejected**: `unfinished string` | rejected, `lexical_failure` 184..185 | `string-raw-newline` (invalid) |

**Which of those claims are executable and which are recorded measurements.** Acceptance discriminates for the
newline-swallowing rows: the string content class forbids a raw line break, so a `\z` that did not eat line breaks would
fail to lex rather than lex wrongly, and `"value\z"` fails outright if the quantifier is `+` instead of `*`. Those are
fixtures. VT and FF membership does *not* discriminate by acceptance, because raw VT and FF are legal short-string
content — a rule whose `\z` class omitted them would parse every fixture here and still decode different strings. Since
this profile deliberately models no value normalization, that claim cannot be asserted through the runner; it is recorded
as the measured byte lengths in the table, and the fixtures themselves assert those lengths with `assert(#s == …)`, so
`lua5.4 languages/lua-5.4-expanded/fixtures/valid/string-z-*.lua` re-checks them against the reference whenever anyone
cares to. NBSP surviving rather than being eaten is the same finding as in the trivia table, seen from the escape side:
`\z` has no Unicode whitespace notion.

**No raw line break in a short literal.** Lua 5.4 rejects a bare newline inside `"…"` — only `\z` or a backslash before
the break may cross a line — and this profile rejects it too, at 184..185 of the fixture. That agreement is pinned
because it is the assumption a reader is most likely to import from another language, and a fixture that fails says so
more reliably than a paragraph of prose.

### The `\ddd` escape: the value bound is a lexical fact

The reference reads a decimal escape in two steps and the order is the whole story. `lstring.c`'s `read_escape`
accumulates **at most three** digits, and only then refuses the escape when the accumulated value exceeds 255
(`decimal escape too large`). Both halves of that happen inside the scanner, before the parser is given a token — which
is why this belongs to a recognition profile at all: the description recognises which inputs start a `STRING` token and
which do not, and never decodes one. So the width and the bound are two separate constraints, and a rule that states one
and forgets the other is wrong in a direction a reader can predict:

| Input | Lua 5.4.9 (`luac5.4 -p`, values by `lua5.4`) | This description | Pinned as |
|---|---|---|---|
| `"\255"` | accepted — one byte, value 255 | accepted | `string-decimal-escape-boundary` |
| `"\2555"` | accepted — value 255 **then the character `5`** (2 bytes) | accepted, as **one `STRING` token of 7 bytes** | same fixture |
| `"\255555"` | accepted — 255 then `"555"` (4 bytes) | accepted, one `STRING` token of 9 bytes | same fixture |
| `"\10"`, `"\110"`, `"\000"`, `"\0000"` | accepted — values 10, 110, 0, and 0 then `'0'` | accepted | same fixture |
| `"\25a"`, `"\1a999"` | accepted — 25 then `a`; 1 then `a999` | accepted | same fixture |
| `'\2555'` (single quotes) | accepted — same boundary in the other body | accepted | same fixture |
| `"\256"`, `"\999"` | **rejected** — `decimal escape too large` | rejected, `lexical_failure` | `decimal-escape-too-large`, `decimal-escape-out-of-range` |
| `"\256x"` | **rejected** — a following non-digit does not rescue it | rejected, `lexical_failure` | `decimal-escape-digits-no-lookback` |
| `"\2567"` | **rejected** — the reader does not fall back to `\25` | rejected, `lexical_failure` | `decimal-escape-greedy-before-value` |
| `'\256'` (single quotes) | **rejected** | rejected, `lexical_failure` | `decimal-escape-too-large-single-quoted` |
| `"\u{110000}"`, `"\u{11011111}"` | **accepted** — the reference applies no *Unicode-range* check to this escape at compile time | accepted | `--probe-edges`, no fixture |
| `"\u{7FFFFFFF}"` | **accepted** — the reference's own ceiling for the escape's value | accepted | `--probe-edges`, no fixture |
| `"\u{80000000}"` | **rejected** — `UTF-8 value too large`; binary-searched ceiling 0x7FFFFFFF, leading zeros irrelevant | **accepted** — no value bound on this escape: the one remaining documented over-acceptance | `--probe-edges`, no fixture |

The accepted side is pinned at two levels on purpose. `corpus.json` asserts recognition, and the token evidence says
where the escape ends inside the token: `"\2555"` is a single `STRING` observation spanning its 7 bytes, so the surplus
digit did **not** end the literal, and `"\255555"` spans 9. What a token span cannot say is which bytes the escape
consumed, so the same fixture asserts its own byte lengths and values (`#s`, `string.byte`) and
`lua5.4 languages/lua-5.4-expanded/fixtures/valid/string-decimal-escape-boundary.lua` re-checks those against the
reference interpreter. The rejected side is pinned as a *lexical* failure at the byte the scanner stops on — the opening
quote, at 16..17 in `local too_big = "\256"` — which is the same failure shape `malformed-string-escape` and
`unterminated-string` already pin, and it is what rules out a rule that "fixes" the defect by rejecting at parse time.

**The body carries the boundary because the escape cannot.** This notation has no lookahead, and the reference's reading
depends on the characters *after* the digits. The shipped split is

```
fragment LONG_DECIMAL_ESCAPE  = "\\" ([01] DIGIT{2} | "2" [0-4] DIGIT | "25" [0-5])   # exactly 000-255
fragment SHORT_DECIMAL_ESCAPE = "\\" DIGIT{1,2}                                        # always in range
fragment DOUBLE_NONDIGIT_UNIT = [^0-9 \" \\ \r \n] | LONG_DECIMAL_ESCAPE | NONDECIMAL_ESCAPE
fragment DOUBLE_QUOTED_BODY   = (DIGIT | SHORT_DECIMAL_ESCAPE* DOUBLE_NONDIGIT_UNIT)* SHORT_DECIMAL_ESCAPE*
```

A short escape is admissible only in front of a non-digit unit, so a digit run is either consumed whole by the long
escape or it has no derivation at all, and the closing quote is what a short escape may end a literal in front of.
**Four spellings, one committed differential.**
[`scripts/decimal_escape_differential.py`](scripts/decimal_escape_differential.py) generates the inputs in nine families
whose sizes are arithmetic — `d1` every one-digit escape (10), `d1x` those ten followed by a letter (10), `d2` every
zero-padded two-digit escape, `\09` included (100), `d2x` those plus a letter (100), `d2tail` each two-digit escape
followed by `9`, `99`, `999` (100 × 3 = 300), `d3` every value 000-999 (1 000), `d3plus` those thousand with a fourth
digit appended (1 000), `d4` the four-digit runs with `v % 7 == 0` (1 429) union the band 2500..2600 (87 more) = 1 516,
and `mix` 1 500 seeded literals over a 26-unit escape alphabet (seed 20261214) — **5 536 cases**, of which 4 996 are
distinct bodies because `mix` samples with replacement and 21 of its bodies repeat an exhaustive family. Every expected
verdict comes from `luac5.4 -p` (2 334 accepted, 3 202 refused), so a runner failure *is* a description-versus-reference
disagreement, and the script asserts the counts in its own table rather than reporting them:

```sh
python3 languages/lua-5.4-expanded/scripts/decimal_escape_differential.py --lab "$PYGLOT_LAB" --shape all
```

| spelling of `\ddd` | disagreements with `luac5.4 -p` | direction |
|---|---|---|
| `DIGIT{1,3}` (what shipped before this change) | **3 202** | all over-acceptance: every run whose greedy value exceeds 255 |
| long escape alone (bound, no short escape) | **910** | all over-*rejection*: every one- and two-digit escape, `\0` and `\25` included |
| long escape + short escape, body unchanged | **3 202** — the *same input set* as the first row, verified name by name | all over-acceptance |
| the shipped split above, with the non-digit unit | **0** | — |

The three rejected spellings are derived from the shipped text by anchored rewrites of the escape fragments, so a
future edit to the rule makes a control fail to *derive* instead of quietly measuring something else. Two of those rows
are the trap a careful reader falls into. Putting the bound into the escape does not fix the split:
with a short escape beside it the rule rejects and accepts *exactly* the inputs the unbounded rule did — the two
disagreement sets are name-for-name identical — because `\256` there is simply `\25` plus a content digit. Removing the
short escape instead repairs `\256` by over-correcting: 910 of the inputs the reference accepts, every escape of one or
two digits, stop scanning at all. The bound and the greedy-longest reading are two obligations, and only the last row's
body shape carries both; "add the 255 bound" is not a description of this fix. The shipped shape was also run on both
runner routes the pin named at the time of that recorded comparison, and the two routes produced byte-identical output;
the same sweep re-run on 2026-12-14 against the single pairing `tools/pyglot-pin.json` names now reproduces the shipped
shape's counts exactly (see *Combined concise adoption* and the `reproduced_at_the_current_pin` entry in the committed
record).

Both routes' recorded output is committed next to the script:
[`scripts/decimal-escape-differential-results.json`](scripts/decimal-escape-differential-results.json) carries every
count in the table above, the family sizes, the disagreement-set equivalence, and the `--probe-edges` table with its
two deliberate `\u{...}` mismatches, each run keyed by the `language_sha256` it measured. The script never reads that
file: it is the recorded measurement, not an input, so a maintainer's re-run either reproduces these numbers or is
measuring a rule that has since moved.

## Corpus

```sh
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json          # 34 cases
pyglot-lab corpus languages/lua-5.4-expanded/coverage-gaps.json   #  7 cases
```

- 18 valid fixtures. Each must be accepted by the real scanner and the real parser.
- 16 invalid fixtures. Each pins the failure **category and the UTF-8 byte span**, so a regression that moves the
  reported location is visible. Categories used: `lexical_failure`, `unexpected_token`, `early_eof`. No case asserts
  `internal` or `parse_conflict` — an infrastructure error or a grammar-generation conflict is never a legitimate
  rejection of a source-language input. Five of them are the decimal-escape value boundary (`decimal-escape-*`), which
  the reference also refuses from inside its scanner, so their category is `lexical_failure` and their span is the byte
  the scanner stops on — the opening quote of the literal no STRING token can start.
- 7 gap fixtures in the second manifest, asserting the current rejection with category and span. `long-comment` is the
  interesting one: its failure is reported at the token `comment` (bytes 82..89), i.e. the mis-lexed prose of the
  swallowed long comment — evidence that this gap produces wrong tokens rather than a clean diagnostic.

- The `\z` and `\ddd` fixtures assert their own byte lengths and byte values, so
  `lua5.4 languages/lua-5.4-expanded/fixtures/valid/string-z-*.lua` and
  `lua5.4 languages/lua-5.4-expanded/fixtures/valid/string-decimal-escape-boundary.lua` re-check the value-level claims
  against the reference interpreter; the corpus run itself only recognises.

**The fixtures bite, and one of them correctly does not.** Reverting one cardinality — `SHORT_DECIMAL_ESCAPE`'s
`DIGIT{1,2}` back to the pre-fix `DIGIT{1,3}`, a one-token edit — turns the corpus red on four of the five
decimal-escape cases (`decimal-escape-too-large`, `decimal-escape-too-large-single-quoted`,
`decimal-escape-out-of-range`, `decimal-escape-digits-no-lookback`) and leaves `decimal-escape-greedy-before-value`
green, as it should: `"\2555"` is `\255` followed by a content digit under either spelling. Restoring the file
byte-for-byte returns 34 passed, 0 failed. What the five fixtures pin is the *value* boundary; the greedy split of a
short escape against a following digit differs from the reference on 3 202 inputs, and that is what the committed
differential, not a handful of fixtures, holds in place.

A gap that gets closed turns `coverage-gaps.json` red. That is deliberate: the fixture then belongs in `corpus.json`
and the declaration has to be updated in the same change.

## Independent comparison

```sh
python3 scripts/check_lua_oracle.py
```

The oracle is the PUC-Rio reference implementation, `luac5.4 -p`. The asserted relation is:

- `corpus.json` valid → Pyglot accepts **and** `luac -p` accepts;
- `corpus.json` invalid → Pyglot rejects **and** `luac -p` rejects;
- `coverage-gaps.json` → `luac -p` **accepts** (this is what makes the fixture a genuine coverage gap rather than an
  invalid input) while Pyglot rejects.

A disagreement must be a named documented divergence in the script, and a documented divergence that stops reproducing
fails the run.

**Where `luac -p` is not authoritative.** `-p` *compiles*, so it reports context and semantic errors with the same exit
status as syntax errors, and it never reports a span in Pyglot's sense. Three consequences, all pinned in the script:

1. `attribute-unknown-name.lua` is valid Lua **syntax** — the reference grammar takes any `NAME` between `<` and `>` —
   and `luac -p` rejects it with `unknown attribute 'accumulative'`, a compile-time semantic check. The corpus keeps
   the syntax claim (accepted) and the script asserts this one divergence.
2. The same class would appear for `goto` into a label's scope, `<const>` without an initializer, duplicate labels or
   `break` placement. No fixture asserts those, precisely so that a compiler oracle's extra power cannot be mistaken
   for syntax evidence.
3. Spans are Pyglot-side evidence only: no Lua oracle reports byte offsets, so span assertions are checked against the
   fixture bytes and the pinned runner, not against the oracle.

## Combined concise adoption

The production description is one combined concise source, `language.pyglot`: a `lexer` section and a `parser` section
in a single file, compiled through the combined source front end into the same scanner plan and parser plan the former
split pair (`grammar.pyglot` + `lexer.lex`) produced. The pair was retired in the same change that adopted the combined
file; its semantic commentary — the precedence chain, why a parenthesized call prefix cannot join the call continuation
under one lookahead, why the two quote bodies are separate fragments, why trivia names exactly four scalars — lives on
in the combined file's comments, and its verification history lives here and in `language.json`'s
`combined_adoption_note`. This file was derived **directly from the pair**: the concise-migration package carried no
Lua candidate, so there was no candidate to select between — the identity-preserving spelling was authored from the
pair itself and then proved against it.

Concise constructs the description uses:

| Construct | Where | Replaces |
|---|---|---|
| Named literal rules, implicit emit | the 22 keyword rules (`LOCAL = "local"` … `NOT = "not"`) and the 33 operator rules | the redundant `-> LOCAL` arrow on 55 lexical rules |
| `fragment` + negated class + escapes | `LONG_DECIMAL_ESCAPE`, `SHORT_DECIMAL_ESCAPE`, `NONDECIMAL_ESCAPE`, `DOUBLE_NONDIGIT_UNIT`, `SINGLE_NONDIGIT_UNIT`, `DOUBLE_QUOTED_BODY`, `SINGLE_QUOTED_BODY`; `STRING` is the double-quoted form, alternated with the single-quoted one | the whole-rule raw regex that `STRING` was |
| Counted repetition on a fragment reference | `DIGIT{1,2}` for the short `\ddd`, `DIGIT{2}` inside the bounded three-digit form, `HEXDIGIT{2}` for `\xHH` | the raw regex's `[0-9]{1,3}` and `[0-9a-fA-F]{2}` |
| Named scalar escapes inside a class | `STRING`'s `\z` run `[" " \t \r \n \v \f]*`; the body classes' `\"`, `\\`, `\r`, `\n` | the raw regex's escape and control spellings |
| Native classes, postfixes, skips | `NAME`, `NUMBER`, `LINE_COMMENT`, `WHITESPACE` | unchanged: the pair already wrote these natively (`LINE_COMMENT`'s opener has since been merged from `"-" "-"` into the one literal `"--"`, byte-identical evidence — see the vocabulary audit below) |
| Pairwise dominance | the 22 `KEYWORD > NAME` edges | unchanged, restated verbatim |
| Optional and grouping in productions | `Chunk`, `Block`, `PrefixExpr`, the precedence chain | unchanged: 53 productions, `axiom Chunk` |
| Explicit `terminal NAME` declarations | *(none)* | the pair's 58 declarations: in a combined source the grammar resolver binds a production's terminal references to the terminals the lexical rules emit, and still refuses a literal the scanner cannot produce |

**No terminal identity changes.** All 58 terminal identities, all 60 lexer rule names (58 emitting a terminal, two
skipping), the 53 productions and `axiom Chunk` the pair had are preserved, in the same order, so the old-to-new
mapping a comparing tool must be given — the runner never infers one — is

```text
every terminal identity → itself    every authored rule name → itself
```

applied to both the `terminal` and the `rule` field of every token observation. Because that mapping is the identity,
the evidence measured at the migration is not merely equal *under a mapping* but **byte-equal** to the retired pair's,
and anything a consumer selects by name (`STRING`, `SHL`, `GOTO`) keeps working untouched. **The scope of that parity is
the migration itself**: one later change narrows the language deliberately, the decimal escape's value bound, and the
pair — like the raw regex before it — accepted the over-range inputs that
`fixtures/invalid/decimal-escape-*` now pins as failures. That divergence is stated in *The `\ddd` escape* rather than
hidden inside a parity count. The two skip rules
keep skipping, and every rule the combined file adds is a `fragment` — seven of them around the short-string body — so
they produce no terminal identity and no rule observation, and the vocabulary is unchanged rather than renamed. The
honest bound on the evidence: the shipped manifests exercise 57 of the
58 identities — `NIL` appears in no fixture — so its identity is preserved by rule text and by the byte-equal
comparison of everything else, not by an observation.

**Dominance is load-bearing here, and it is unchanged.** Unlike the JSON profile, this one has an identifier-shaped
rule, so arbitration is what decides that `end` is `END` while `endian` is `NAME`: the 22 `KEYWORD > NAME` edges are
carried over verbatim. That was exercised rather than assumed — `truex`, `endian`, `nilish`, `do_underscore`,
`functionary`, `endof_file`, plus `end` and `not` standing alone — and both spellings produce the same terminals, spans
and stop records. Those inputs are migration evidence, not shipped corpus cases: `corpus.json` has no keyword-prefix
case, so this stays a recorded measurement rather than a maintained conformance claim.

**Concise vocabulary audit (2026-12-14).** The file was re-read against the whole concise surface the pairing in
[`tools/pyglot-pin.json`](../../tools/pyglot-pin.json) names — not only the constructs the migration adopted — to ask
which rule spends more vocabulary than the construct it expresses. One conversion survived; the rest were refused on
identity grounds, measured on both shipped evidence fields.

* **Adopted: the line-comment opener as one literal.** `LINE_COMMENT = "-" "-" [^\r \n]* -> skip` became
  `LINE_COMMENT = "--" [^\r \n]* -> skip`. The rule name, its `-> skip` disposition, the accepted language and every
  identity are untouched: both manifests were captured with token evidence before and after and the payloads are
  byte-equal, not merely equal under a mapping — 34/34 and 7/7, 1618 and 134 token observations, 3236 and 268
  terminal-plus-rule fields, the same stop records. That hyphen pair was the only adjacent repeat of an identical atom
  in either audited description — a scan of both files finds no other one — so it is the single place where the
  concise surface has a shorter spelling that leaves both identity fields untouched; `"-"{2}` was measured too and is
  equally byte-equal, and the single literal is what the comment opener actually is, so the count would state a
  cardinality the spelling already states. The collection's other line-comment rule spells its opener the same way
  (`"//"` in the C# profile).
* **Refused: the keyword block as a group with group-to-rule dominance.** `group Reserved` over the 22 keywords with
  the 22 edges collapsed to one `Reserved > NAME` line expresses exactly the same arbitration — the group operand
  expands to the same 22 directed pairs — and the accepted language is untouched. What moves is the authored rule
  identity: a group member is a literal shorthand, and a shorthand's authored rule name is its decoded spelling. With
  the disposition arrow kept (`"local" -> LOCAL`) all 34/34 and 7/7 cases still pass and the `terminal`, `lexeme` and
  `span` of every one of the 1618 + 134 observations stay byte-equal, while the `rule` field renames on 221
  observations across 34/34 corpus cases and 32 more across 6/7 gap cases (`LOCAL` → `local`, 21 distinct spellings);
  without the arrow the terminal renames too, and the productions stop resolving. The declared mapping is the identity
  on both fields, so the pairwise spelling stays. That the group operand really does carry the same arbitration was
  checked rather than inferred: on a twelve-word battery — `truex`, `endian`, `nilish`, `do_underscore`,
  `functionary`, `endof_file`, `localx`, `gotox`, `whilex`, plus bare `end`, `not`, `and` — the group form and the
  pairwise spelling emit the same nine `NAME` and three keyword terminals with identical spans. Those inputs are audit
  evidence, not shipped cases: `corpus.json` carries no keyword-prefix case, so they pin the shape of the refusal, not
  a maintained conformance claim. The battery was re-executed against the shipped file after the opener merge: the
  12 inputs still produce exactly 12 token observations — nine `NAME` plus the `END`, `NOT` and `AND` terminals,
  every stop `end_of_input` — byte-identical to the pre-change capture, as expected from a spelling change confined
  to a skipped rule.
* **Refused: production literals.** Rewriting `AndExpr = CompareExpr (AND CompareExpr)*` to spell its keyword as the
  quoted literal `AndExpr = CompareExpr ("and" CompareExpr)*` is not a shorter route to the `AND` terminal: a
  production literal links the terminal whose identity *is* that spelling, which is exactly why the resolver still
  refuses a literal no lexical rule produces — measured on this file as
  `GrammarSourceError { kind: LinkedTerminalWithoutProducer("and") }`. Using production literals at all means renaming
  the 22 keyword terminals, and `LOCAL`/`GOTO`/`END` are what consumers select on.
* **No change: fragments, counts and classes.** The 14 fragments, `DIGIT{1,2}`, `DIGIT{2}`, `HEXDIGIT{2}` and the
  scalar-escape classes are already the concise spelling, and the two places where sharing a fragment would look like
  an improvement are deliberate non-shares: the `\z` run class is six scalars where the trivia rule is four, and the
  two escape bodies keep separate classes because their excluded sets differ. A `group Punctuation` over the 33
  operator and punctuation rules was measured rather than assumed, and behaves exactly as the keywords do: it compiles
  and every terminal, span and lexeme stays byte-equal over both manifests (34/34 and 7/7), while the `rule` field
  renames on 699 observations across 34/34 corpus cases and 60 more across 5/7 gap cases, all 33 names becoming their
  literal spellings. It would additionally need the `;` hard separator, because at the pinned reader a `group` header
  following an implicit-emit rule or a `fragment` is read as a continuation of that declaration's pattern rather than
  as a declaration — refusing `UndefinedReference` on the preceding declaration's terminal (observed on `NOT`,
  `STRING`, `SEMI` placements) and `ExpectedDeclarationSeparator` when the header lands inside a `fragment`
  (`UnknownDefinition { name: "group", … }` appears only in the rarer placement where the swallowed rule's own
  terminal stays unreferenced). Together the two group candidates on this
  file would rename 1012 of the 1752 rule identities these two manifests publish — 221 + 32 keyword observations and
  699 + 60 operator observations — for no gain in what the description says.

**Verification (reproducible).** Recorded with a `pyglot-lab` built from the combined-support runner revision the
collection pinned at the time of the migration — pyglot-examples draft `02b595a6387082edb717b07cde8f54ac0c08693b`,
whose `Cargo.lock` links core `2366c222db7a473b63dc796d892bbe7ac672fad3` — and rerun from that same tree with the
dependency rev rewritten to the core revision pinned then, so the parity claim did not depend on which of the two the
runner resolved. The same commands were re-executed on 2026-12-14 against the pairing
[`tools/pyglot-pin.json`](../../tools/pyglot-pin.json) names now, a runner whose `Cargo.lock` resolves exactly the core
revision the pin records: both manifests pass at their current case counts (34 and 7) with rc 0, and the
decimal-escape differential reproduces its recorded shape counts exactly — so the numbers quoted below stay
reproducible even though they are the migration revision's, measured over the corpus as it stood then:

```sh
# 1. both manifests through the combined entry: every case passes with rc 0 (34 and 7 as
#    the manifests stand now), and at the migration revision the text output was
#    byte-identical to the split pair's
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json
pyglot-lab corpus languages/lua-5.4-expanded/coverage-gaps.json

# 2. evidence parity against the retired split baseline. Recover the pair and its
#    split-form manifests from the last revision that carries them (parent change
#    zpzyxomx, commit 3d1abd7fdf5b), e.g.
#      jj file show -r zpzyxomx languages/lua-5.4-expanded/grammar.pyglot > baseline/grammar.pyglot
#    then capture token evidence for the baseline and for the combined file and
#    compare them. The declared mapping is the identity, so the expected result at the
#    migration revision was byte-equality, not merely field-equality — the counts below are
#    that revision's, over the corpus as it stood then: 1282 corpus token observations
#    (2564 terminal + rule fields, 39 of them STRING) with 28 stop records
#    (24 end_of_input, 4 lexical_failure), and 134 gap-manifest observations
#    (268 fields, 6 STRING) with 7 stop records (4 end_of_input, 3 lexical_failure).
pyglot-lab corpus BASELINE-corpus.json --evidence tokens --format json
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json --evidence tokens --format json

# 3. the boundary battery on the migrated rule and its neighbours: 81 inputs covering
#    every escape form, the {1,3} and {2} cardinality edges from both sides, the \z run
#    including U+000B/U+000C and the U+00A0 stop, escaped / raw / CRLF line breaks,
#    quote crossing, backslash at EOF, long-bracket levels 0-2 and long comments,
#    keyword-prefix identifiers, and numeral and trivia edges. Both spellings give 357
#    observations, 714 mapped fields, 44 STRING, 81 stop records (65 end_of_input,
#    16 lexical_failure); all 81 cases are field-equal; and all 81 luac5.4 -p verdicts
#    agree as declared (69 in-scope agreements, 11 declared-gap assertions, 1 declared
#    value-boundary assertion). That last declared assertion is superseded: the shipped rule
#    now refuses that input too, so the case is an agreement, and fixtures/invalid/
#    decimal-escape-* is its shipped successor. (That migration battery's harness was not
#    carried into the repository; the durable, committed evidence for the escape boundary is
#    the next step.)
python3 BATTERY.py

# 3b. the committed reference differential for the escape boundary: 5536 generated cases
#     (4996 distinct escape bodies) whose expected verdicts all come from luac5.4 -p,
#     asserting 0 disagreements for the shipped rule and the recorded 3202 / 910 / 3202 for
#     the three rejected spellings, plus the name-for-name equality of the two 3202 sets.
#     Needs luac5.4 on PATH (or $LUAC); --families prints the family sizes alone.
python3 languages/lua-5.4-expanded/scripts/decimal_escape_differential.py --lab "$PYGLOT_LAB" --shape all
python3 languages/lua-5.4-expanded/scripts/decimal_escape_differential.py --lab "$PYGLOT_LAB" --probe-edges

# 4. the independent oracle differential: 41 comparisons (the 34 corpus fixtures and the
#    7 gap fixtures, each through the runner and through luac5.4 -p), 40 agreeing,
#    1 asserted documented divergence, every declared gap still valid Lua 5.4
PYGLOT_LAB="$PYGLOT_LAB" python3 scripts/check_lua_oracle.py

# 5. the acquisition consumer, now loading the combined source: 12 passed
cargo test --manifest-path consumers/lua-long-bracket/Cargo.toml

# 6. collection validation, which re-renders the capability matrix and fails on drift
python3 scripts/validate_collection.py
```

**One measured over-acceptance, recorded and then fixed.** The migration battery found that `luac5.4 -p` rejects
`local a = "\256"` with `decimal escape too large` while every spelling of this description before that fix accepted the
token. It was recorded as a measured over-acceptance, on the reasoning that bounding a value is arithmetic and this
profile models no string-decoding policy. That reasoning was wrong in one specific place: the reference performs the
check **inside its lexer**, so the bound decides whether a `STRING` token exists at all — a recognition fact, which is
this profile's own scope, not a decoding fact. The fix and its differential are in *The `\ddd` escape*; the neighbouring
boundary the same battery measured the other way still stands, and is why only the decimal escape is bounded: the
reference does **not** apply a Unicode-*range* check to `\u{...}` at compile time (`\u{110000}` and `\u{11011111}`,
neither a Unicode scalar value, are accepted), so accepting any hex-digit run *in that region* agrees with it. The same
probe found the narrower fact the first wording hid: the reference *does* bound the escape's **value**, refusing above
0x7FFFFFFF inside the same scanner with `UTF-8 value too large` (binary-searched: 0x7FFFFFFF accepted, 0x80000000
refused; `\u{0000000000000000000000007FFFFFFF}` accepted and `\u{0000000000000000000000080000000}` refused, so leading
zeros change nothing and it is a value bound, not a length bound). This rule therefore over-accepts `\u{80000000}` and
above — recorded as a documented divergence, asserted by
[`scripts/decimal_escape_differential.py`](scripts/decimal_escape_differential.py) `--probe-edges`, and deliberately
not repaired by the rule: an unbounded run length and a numeric ceiling are not expressible together in character
classes, and a `HEXDIGIT{1,8}` cap would reject the 30-leading-zeros form the reference accepts. Both halves of that
claim are measurements, not inferences.

## Provenance and license

- Origin: `pyglot-examples/crates/pyglot-lab/grammars/lua54-expanded.{pyglot,lex}` at the origin revision recorded in
  this directory's `language.json` provenance (the pin declares the runner and core revisions the evidence is produced
  against, not the revision the description was copied from). Three corrections are carried here and described in `language.json`: the suffix loop accepts
  call suffixes (the origin could not parse a call in expression position and broke two of its own valid inputs),
  statements no longer admit a parenthesized call prefix (LR(1), witness above), and local attributes were added.
- Specification, with its correspondence class: *Lua 5.4 Reference Manual*, Roberto Ierusalimschy, Luiz Henrique de
  Figueiredo and Waldemar Celes, PUC-Rio / Lua.org, first published 2020 for Lua 5.4.0 and maintained through the 5.4
  series, <https://www.lua.org/manual/5.4/manual.html> — consulted at §2.1 (values and types: the short-string escape
  set and long-bracket strings), §3.1 (lexical conventions), §3.4.9 (statements), §3.4.11 (calls) and §9 (complete
  syntax of Lua), for construct names, precedence and the attribute form. **Correspondence class: reference
  correspondence** — the description conforms to the published specification and reproduces no part of the reference
  implementation's source or test suite; where the manual's printed grammar is looser than the implementation (local
  attributes), the profile follows the implementation, and that decision was measured with `lua5.4`/`luac5.4` rather
  than inferred.
- Combined-form verification: [`tools/pyglot-pin.json`](../../tools/pyglot-pin.json) names one core revision, and it is
  the one the pinned runner's `Cargo.lock` resolves, so the runner/core pairing this description's evidence is produced
  against is a single locked build rather than two revisions to reconcile. The exact build input for this adoption's
  verification was pyglot-examples draft
  `02b595a6387082edb717b07cde8f54ac0c08693b` (its `Cargo.lock` links core `2366c222db7a473b63dc796d892bbe7ac672fad3`),
  re-run with the dependency rev rewritten to the core revision pinned then, `dcb2492c5010ce1499e8e94865930525215a052d`; every core
  revision cited in this README (`78c5f7a1d191`, `9dba7d00b0a0`, `52b3ff89bd2c`) was checked as an ancestor of the
  pinned revision with `git merge-base --is-ancestor`, never read off a current tip — and re-checked against the core
  revision pinned now, which is a descendant of all three and of both revisions the adoption ran on, so those citations
  remain statements about an ancestor of the current build rather than claims that need restating.
- Third-party material: none. No fixture, regex or rule text was copied from Lua.org, the manual or the PUC-Rio test
  suite; every fixture is original, and the manual's role is the reference correspondence stated above.
- License: MIT OR Apache-2.0 (see `LICENSE-MIT`, `LICENSE-APACHE`, `NOTICE` at the repository root).

## Status

`candidate`: content-complete with a corpus and an independent oracle, consumed only inside this repository.

Before `usable`: an external consumer pointed at this directory (the examples-side repoint of
`grammars/lua54-expanded.*` is gated on a published snapshot of this collection, and publication is maintainer-owned).
Before `maintained`: the acquisition gap above closed by a real consumer rather than a bounded regex; a *shipped*
`corpus.json` witness that *discriminates* the `\xHH` cardinality edge — the escape itself is not absent, it appears in
`fixtures/valid/control-flow-and-operators.lua` as `\x41`, but nothing separates `\xHH` from `\xH` or `\xHHH` there:
the lower edge has no negative witness (`\x4` is a reference rejection the rule also refuses, unasserted), and the upper
edge cannot be a rejection at all (`\x41f` is `\x41` followed by content, accepted on both sides), so a faithful witness
is a `\x4` failure case plus a token-or-value assertion that the third hex digit fell outside the escape. That is why
`lexer-source.counted-repetition` is recorded as implemented-and-used with the `\ddd` side pinned in both directions by
`string-decimal-escape-boundary` and `decimal-escape-*` while the `\xHH` side is pinned only by
`decimal_escape_differential.py --probe-edges`; and coverage of the remaining statement-prefix shapes settled by a
decision the generator can prove.
