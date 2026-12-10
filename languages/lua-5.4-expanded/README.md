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
| Grammar | `grammar.pyglot` (parser-only: named terminals, no lexical definitions) |
| Lexer | `lexer.lex` (native Pyglot lexical notation, one raw-regex rule — see *Lexical capability gaps*) |
| Corpus | `corpus.json` — 17 valid + 11 invalid cases; `coverage-gaps.json` — 7 declared-unsupported cases |
| Oracle | PUC-Rio `luac5.4 -p` — compared by `scripts/check_lua_oracle.py`, **constrained** (see *Independent comparison*) |

## Files

```text
language.json          manifest: identity, declared scope, provenance, corpus and oracle metadata
grammar.pyglot         syntax: axiom Chunk, statements, expressions, precedence chain, suffix/call chains
lexer.lex              lexical: keywords, names, numerals, short strings, operators, line-comment + whitespace skips
corpus.json            conformance runner manifest (valid + invalid Lua)
coverage-gaps.json     gap runner manifest: valid Lua that this profile rejects, with the current failure pinned
fixtures/valid/        12 inputs that must be recognised
fixtures/invalid/      10 inputs that must be rejected, each with an expected failure category and byte span
fixtures/unsupported/  5 inputs that are valid Lua 5.4 and are NOT recognised here
```

## Consuming this description

The directory is self-contained: both runner manifests resolve the grammar, the lexer and the fixtures inside it, so a
checkout, a vendor copy and a development override are used the same way — by explicit path.

```sh
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json
pyglot-lab corpus languages/lua-5.4-expanded/coverage-gaps.json
pyglot-lab parse  languages/lua-5.4-expanded/grammar.pyglot --lexer languages/lua-5.4-expanded/lexer.lex \
                  --input languages/lua-5.4-expanded/fixtures/valid/call-shapes.lua
python3 scripts/check_lua_oracle.py            # oracle differential, see below
```

`pyglot-lab check grammar.pyglot` must report `ELR(1) parser generation: ready`. A generator conflict is never
reported as a language fact: this collection does not ship a grammar whose plan does not build.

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
  manual's printed grammar, which is looser — see the note above `AttributedName` in `grammar.pyglot`.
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
- Short strings with the Lua 5.4 escape set: simple escapes, up to three decimal digits, `\xHH`, `\u{…}`, `\z` plus
  trailing whitespace, and an escaped literal newline.
- Line comments `--` to end of line, and the four whitespace scalars space, tab, CR, LF as trivia.
- Exact UTF-8 byte spans for every token, and the authored rule identity that produced it (`pyglot-lab scan`).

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
| `vertical-tab-whitespace.lua`, `form-feed-whitespace.lua` | U+000B and U+000C are trivia in Lua 5.4.9 (measured); this profile's `WHITESPACE` rule names four scalars, so the first of them fails as `lexical_failure` at its own byte | named scalar escapes inside a native character class — then a one-rule migration, see "Inter-token whitespace" below |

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

*Finite-expression gaps* (the rule is regular, the notation cannot write it):

| Gap | Missing capability | Consequence in this description |
|---|---|---|
| G1 | hex/Unicode scalar escapes in native character classes (`\xNN`, `\u{…}`) | cannot write the exact `\xHH` / `\u{HHHH}` escape bodies |
| G2 | counted repetition `{n}` / `{n,m}` | cannot write `\ddd` (one to three digits) |
| G3 | a raw regex is a whole-rule pattern only | those two facts force the **whole** `STRING` rule raw, losing named-fragment structure for the parts that would be native |

`\z` also needs the vertical-tab and form-feed scalars, which native notation cannot name — part of why `STRING` stays
raw. Closing G1+G2 makes `STRING` fully native; G3 is what makes retention expensive rather than surgical.
`language.json` declares `lexer-source.raw-regex` as a required capability so the dependency is explicit, and the
validator checks declared capability against the raw regexes actually present.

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
faithful rule is `WHITESPACE = [" " \t \r \n \v \f]+ -> skip`; it cannot be written today because native character
classes have no named scalar escape for U+000B and U+000C (the same gap as G1 for `STRING`), so the fix is a one-rule
migration once that capability exists.

The gap is confirmed to be *inter-token trivia only*: a raw U+000B or U+000C inside a short string and inside a line comment is accepted by Lua 5.4.9 and by this profile alike (measured), because `STRING` excludes only quote, backslash, CR and LF and `LINE_COMMENT` runs to the first CR or LF. So the migration touches one rule and nothing else.

**This is not an invitation to use a Unicode whitespace class.** Lua 5.4.9 rejects NBSP, NEL, U+2028 and U+3000
between tokens (measured above), so `\s`, `\p{White_Space}` or any host `" ".isspace()`-style notion would accept four
inputs the language rejects while trying to fix two. The target rule is exactly six named ASCII scalars.

### The `\z` escape: measured agreement, and what the corpus can actually pin

`STRING`'s escape set spells the escape as `z[ \t\r\n\v\f]*`. That class is exactly the six-scalar set the trivia
measurement above established, and it was checked against the reference with a byte-level discriminator: each fixture
computes the length of the string it builds *and* the bytes that survived, so "the scalar was swallowed by `\z`" and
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

## Corpus

```sh
pyglot-lab corpus languages/lua-5.4-expanded/corpus.json          # 28 cases
pyglot-lab corpus languages/lua-5.4-expanded/coverage-gaps.json   #  7 cases
```

- 17 valid fixtures. Each must be accepted by the real scanner and the real parser.
- 11 invalid fixtures. Each pins the failure **category and the UTF-8 byte span**, so a regression that moves the
  reported location is visible. Categories used: `lexical_failure`, `unexpected_token`, `early_eof`. No case asserts
  `internal` or `parse_conflict` — an infrastructure error or a grammar-generation conflict is never a legitimate
  rejection of a source-language input.
- 7 gap fixtures in the second manifest, asserting the current rejection with category and span. `long-comment` is the
  interesting one: its failure is reported at the token `comment` (bytes 82..89), i.e. the mis-lexed prose of the
  swallowed long comment — evidence that this gap produces wrong tokens rather than a clean diagnostic.

- The `\z` fixtures assert their own byte lengths, so `lua5.4 languages/lua-5.4-expanded/fixtures/valid/string-z-*.lua`
  re-checks the value-level claims against the reference interpreter; the corpus run itself only parses.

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

## Provenance and license

- Origin: `pyglot-examples/crates/pyglot-lab/grammars/lua54-expanded.{pyglot,lex}` at the revision recorded in
  `tools/pyglot-pin.json`. Three corrections are carried here and described in `language.json`: the suffix loop accepts
  call suffixes (the origin could not parse a call in expression position and broke two of its own valid inputs),
  statements no longer admit a parenthesized call prefix (LR(1), witness above), and local attributes were added.
- Specification: Lua 5.4 Reference Manual (PUC-Rio), §2, §3 and §9 (Complete Syntax of Lua), consulted for construct
  names, precedence and the attribute form; the attribute *binding* was measured with `lua5.4`/`luac5.4` because the
  manual's printed grammar is looser than the implementation.
- Third-party material: none. No fixture, regex or rule text was copied from Lua.org, the manual or the PUC-Rio test
  suite; every fixture is original.
- License: MIT OR Apache-2.0 (see `LICENSE-MIT`, `LICENSE-APACHE`, `NOTICE` at the repository root).

## Status

`candidate`: content-complete with a corpus and an independent oracle, consumed only inside this repository.

Before `usable`: an external consumer pointed at this directory (the examples-side repoint of
`grammars/lua54-expanded.*` is gated on a published snapshot of this collection, and publication is maintainer-owned).
Before `maintained`: the acquisition gap above closed by a real consumer rather than a bounded regex, the G1–G3
notation gaps closed so `STRING` becomes native, and coverage of the remaining statement-prefix shapes settled by a
decision the generator can prove.
