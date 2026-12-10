# JSON — RFC 8259 / ECMA-404 (2nd edition) syntax profile

Recognition of JSON *syntax*: one Pyglot grammar and one Pyglot lexer that together accept exactly the JSON texts
of RFC 8259 (which adopts the ECMA-404 grammar and lifts the old "object or array only" top-level restriction).
Nothing here evaluates numbers, decodes strings, or enforces an encoding policy — those are consumer decisions, and
the places where that separation matters are stated explicitly below.

| Field | Value |
|---|---|
| Identity | `json` / `rfc8259+ecma404-2nd` / profile `syntax` |
| Subset status | `full-for-profile`: every production of the profile's grammar is covered |
| Status | `candidate` (see *Status* below for what is missing before `maintained`) |
| Grammar | `grammar.pyglot` (parser-only: named terminals, no lexical definitions) |
| Lexer | `lexer.lex` (native Pyglot lexical notation, one raw-regex rule — see *Lexical capability gaps*) |
| Corpus | `corpus.json` — 17 valid + 24 invalid cases, `pyglot-lab corpus` schema |
| Oracles | Python `json` (`strict=True`), `jq` — compared by `scripts/check_json_oracle.py` |

## Files

```text
language.json      manifest: identity, profile, coverage, provenance, corpus and oracle metadata
grammar.pyglot     syntax: axiom Value, object/array/string/number/literal productions
lexer.lex          lexical: structural characters, number, string, whitespace skip rule
corpus.json        runner manifest; resolves grammar, lexer and fixtures inside this directory
fixtures/valid/    14 JSON texts that must be recognised
fixtures/invalid/  15 inputs that must be rejected, each with an expected failure category and byte span
```

## Consuming this description

The directory is self-contained: `corpus.json` references only files inside it, so a checkout, a vendor copy and a
development override are all used the same way — by explicit path.

```sh
pyglot-lab corpus      languages/json/corpus.json
pyglot-lab parse       languages/json/grammar.pyglot --lexer languages/json/lexer.lex --input languages/json/fixtures/valid/object-basic.json
pyglot-lab scan        languages/json/lexer.lex --input languages/json/fixtures/valid/unicode-spans.json
```

`grammar.pyglot` and `lexer.lex` are separate units on purpose: the current loader has no self-identifying combined
description, so a manifest names each role (`entry.grammar`, `entry.lexer`). Two separate units are equivalent to a
combined file, and a combined form stays a future manifest-compatible option, not a prerequisite.

## Covered constructs

- All seven value kinds, and any of them as a complete top-level document (top-level scalars are legal JSON since
  RFC 8259; several older hosts rejected them, which is why separate fixtures pin each kind).
- Objects and arrays, including empty `{}` and `[]` — the `Members?`/`Elements?` optional contents are what admit
  them, and are also what make `[1, 2,]` a syntax error rather than an empty-tail element.
- Numbers: `-`? (`0` | nonzero-leading digit run) (`.` digits+)? (`e`/`E` sign? digits+)? — so `0`, `-0`, `0.5`,
  `1e+2`, `1.5E-3`, `6.022e23` are in, and `01`, `.5`, `1.`, `+1`, `1e` are out.
- Strings: every RFC escape (`\" \\ \/ \b \f \n \r \t` and `\u` four hex digits) plus raw multi-byte UTF-8 scalars.
- Whitespace: exactly space, tab, carriage return and line feed, as trivia between tokens.
- Exact UTF-8 byte spans: token positions are byte offsets, not code-point or UTF-16 offsets; the corpus pins spans
  on the failing token of every invalid case, including one whose offsets sit behind a two-byte character.

## Known unsupported / deliberately out of scope

These are *policies of this profile*, each with the reason and the host behaviour that differs. They are the
strictness a reusable description must state out loud, otherwise a consumer reads "JSON" and assumes its own host's
habits.

- **Leading BOM is rejected** (lexical failure at bytes 0..3). RFC 8259 §8.1 forbids adding a BOM and says a
  document with one MAY be rejected; this profile does. Python's `json.loads` also rejects it, while `utf-8-sig`
  readers strip it before parsing and `jq` accepts it — a consumer that must accept BOM-prefixed input should strip
  it explicitly rather than loosen this description.
- **Form feed and any other non-JSON whitespace scalar is rejected between tokens.** RFC 8259 §2 lists exactly four
  whitespace scalars (space, tab, CR, LF). The frequent claim that form feed counts as JSON whitespace comes from
  ECMA-262's *Whitespace* production, which does include U+000C; the JSON grammar does not. Every implementation
  tested here agrees with the strict reading — Python rejects U+000C between tokens in both `strict` modes and `jq`
  exits with a parse error — so this bullet records a misconception to avoid, not a host difference. (`jq` does
  differ on numbers, a byte-order mark and stream framing; see *Independent comparison*.)
- **Raw C0 control characters inside strings are rejected by the lexer**, which is one of the two behaviours RFC
  8259 §7 allows ("may be rejected without further processing"); the alternative is accepting them and reporting a
  syntax error later. Note what the diagnostic position actually is: a lexical failure reports the span of the token
  the scanner could not produce, so `{"a": "b␀c"}` fails at the string's opening quote (6..7), *not* at the
  offending control byte. Python's `strict=True` agrees with rejecting; `strict=False` does not.
- **Duplicate object member names are accepted as syntax.** RFC 8259 §4 explicitly leaves the treatment of
  duplicates to the implementation, so this description does not decide it. Both oracles accept and apply
  last-wins, but that is an *oracle habit*, not evidence about the language. A consumer needing uniqueness must
  check it as a post-parse semantic pass; a fixture asserting rejection would mislabel a legal JSON text as invalid.
- **Escaped lone surrogates are accepted as syntax** (`"\ud800"`). The RFC grammar is `\u` followed by exactly four
  hex digits, with no surrogate-pair well-formedness condition; well-formedness is a *decoding/interop* property.
  `jq` rejects it and Python decodes it to an unpaired code unit that then fails UTF-8 encoding — both are policy
  layers above the grammar, and neither is a licence to change the description. Paired escapes such as
  `\ud83d\ude00` (😀) are ordinary syntax here.
- **Not modelled at all:** number range/precision/round-tripping, UTF-8 validation, duplicate-name semantics,
  comment or JSON5/JSONC profiles, `NaN`/`Infinity`, and any "JSON Text" subset that forbids top-level scalars.

## Lexical capability gaps

The description is authored in **native Pyglot lexical notation** (quoted literals, character classes, reusable
fragments, sequence/alternation/postfix). `STRING` is the single rule that keeps a whole-rule raw regex, and the
reasons are capability gaps of the native notation, not author preference:

| Gap | Missing capability | Where it bites |
|---|---|---|
| G1 | hex/Unicode scalar escapes in character classes (`\xNN`, `\u{…}`): the supported escape set is `\t \n \r \\ \" \] \[ \- \^`, so the class bounds U+0000 and U+001F of `[^"\\\x00-\x1F]` cannot be written at all | `STRING` unescaped-character class |
| G2 | counted repetition (`{n}`, `{n,m}`): only `?`, `*`, `+` exist | `\u` + exactly four hex digits (and Lua's `\ooo`, `\xNN`, `\u{…}`) |
| G3 | a raw regex is a whole-rule pattern only — it cannot be combined with native atoms nor used inside a `fragment` | one un-expressible sub-class (G1) forces the *entire* `STRING` rule opaque, losing named-fragment structure for the escape alternatives that *are* native |

`NUMBER` and `WHITESPACE` were rewritten natively (a `fragment DIGIT` plus classes and postfix) and are
token-equivalent to the raw-regex originals: identical terminal streams, byte spans and lexemes on every fixture in
this corpus. The manifest lists `lexer-source.raw-regex` as a required capability so the dependency is visible
rather than implicit.

## Corpus

`corpus.json` uses the `pyglot-lab` corpus schema (`grammar`, `lexer`, `cases[]` with `name`, `input`, `accepted`,
optional `failure_kind` and `span`), keeps every path inside this directory, and pins **byte spans** for all
failures. `fixtures/invalid/empty-file.txt` uses `.txt` because it is not a JSON document at all — an empty input,
whose only assertion is `early_eof` at 0..0.

```sh
pyglot-lab corpus languages/json/corpus.json     # → "corpus: 41 passed, 0 failed"
```

The corpus never asserts `internal` or `parse_conflict`: an internal error, a budget exhaustion or a
grammar-generation conflict is never a legitimate rejection of a source-language input.

Failure-category knowledge worth keeping:

- `leading-zero.json` (`01`) fails as **`unexpected_token`, not `lexical_failure`**: maximal munch still produces a
  legal `NUMBER` token `0`, and the leftover `1` becomes a second top-level value. The rejection is real, the
  category is parser-side, and a claim "the lexer rejects `01`" would be wrong.
- `raw-control-char.json`, `non-json-whitespace.json`, `invalid-escape.json` and `unterminated-string.json` fail as
  **`lexical_failure`** at the start of the token the scanner could not produce (so the reported span is that token
  start, one byte wide, not the interior byte that broke the match).
- `unexpected-token-after-multibyte.json` pins spans at 14..20 in a line containing `ü`: proof that spans are UTF-8
  byte offsets behind a two-byte scalar.
- `number-double-zero.json` (`00`) fails as **`unexpected_token` at 1..2**, one byte further than `01`'s failure and
  with a whole `NUMBER` token as the intruder: the leading-zero rule bites *after* a complete number token, so `00`
  and `01` are two different shapes of the same rule and both are pinned.
- `number-leading-dot.json` (`.5`), `number-exponent-incomplete.json` (`1e`) and `member-name-unquoted.json` (`{a:1}`)
  fail as **`lexical_failure`**: no rule produces a token at all, which is how a *missing* integer part or exponent
  digit is told apart from a well-formed number in a position the grammar cannot use.
- `number-nan.json`, `number-infinity.json`, `number-negative-infinity.json` and `array-nan.json` fail as
  **`lexical_failure` at the constant's first byte** (`0..1`, or `1..2` inside `[ ]`). These four are the corpus side
  of a host-behaviour finding: Python's decoder accepts the JavaScript literals whatever `strict` says, so the oracle
  has to refuse them explicitly — see *Independent comparison*.
- `member-empty-name.json` (`{"":1}`), `number-negative-zero.json` (`-0`) and `number-exponent-overflow.json`
  (`1e400`) pin the *other* side of the same grammar: an empty member name is a complete string, `-0` is the
  `integer = "0"` branch with a minus, and a literal whose value overflows any host's float model is still valid
  **syntax**. The last one matters because an oracle that reports an overflow as a syntax verdict would silently
  narrow the profile.

Eight fixtures are seeded from the Pyglot core's JSON vertical-slice fixtures (same owner, same dual license,
byte-identical copies); the rest are authored for this corpus. The core's handwritten
`src/json.rs`/`src/lexer/json.rs`/`src/lex/json.rs` composition is *not* used here: it is an independent comparator,
and reusing it would collapse the two independent implementations that make the comparison worth something.

## Independent comparison

`scripts/check_json_oracle.py` compares, for every fixture: the corpus claim, Pyglot's own verdict as reported by
the pinned corpus runner (so the description is consumed by the real scanner and parser, not by a reimplementation),
Python `json.loads(text, strict=True, parse_constant=...)` and `jq empty`. Every disagreement has to appear in the script's
`DOCUMENTED_DIVERGENCES` table **together with the verdict the host is expected to produce**, and a documented
divergence that stops reproducing also fails the script: divergences are asserted, never ignored, so a host upgrade
that quietly changes strictness breaks the script instead of silently redefining the profile.

Two Python leniencies had to be pinned separately, because they are easy to conflate and the first one was measured
the wrong way round before it was written down: `strict` governs raw control characters inside strings **only**, while
`NaN` / `Infinity` / `-Infinity` are accepted whatever `strict` says. Measured on CPython 3.14,
`json.loads(text, strict=True)` still accepted `NaN`, `Infinity`, `-Infinity` and `[NaN]` — which would have made the
oracle disagree with the corpus on four fixtures *and* hid the fact that the "reference" parser is not RFC 8259 there.
The script therefore passes `parse_constant`, a hook called for those literals only and never for ordinary numbers, so
`1e400` and `1e999` keep decoding as `inf` without becoming a syntax verdict: recognition is not value representation.
Neither host is a single authority; the table is the inventory of where each one is looser.

Measured host behaviour (jq 1.8.2, CPython 3.14):

| Input | Pyglot | Python | jq | Resolution |
|---|---|---|---|---|
| `U+FEFF` + `{}` | reject | reject | accept | profile follows RFC 8259 §8.1; jq skips the BOM |
| `01`, `+1` | reject | reject | accept | jq's number lexer is lenient; RFC 8259 §6 has neither form |
| `00`, `.5` | reject | reject | accept | jq reads both as numbers (two leading zeros, and a bare fraction). RFC 8259 §6 allows one leading zero and requires an integer part; Pyglot's categories differ and are pinned: `unexpected_token` at 1..2 for `00`, `lexical_failure` at 0..1 for `.5` |
| `NaN`, `Infinity`, `-Infinity`, `[NaN]` | reject | **accept with `strict=True` alone**; reject with `parse_constant` refusing them | accept | RFC 8259 §6 has no number production for a name. Python's decoder carries these JavaScript literals by design, jq evaluates them; the corpus claims rejection and the oracle now enforces its own side of that claim |
| `-0`, `1e400`, `1e999`, `{"":1}` | accept | accept (`1e400`/`1e999` decode to `inf`) | accept | agreement: negative zero and representation overflow are syntax, not value-model, questions |
| `null true` | reject | reject | accept | **jq input is a stream of JSON texts** — two legal documents, not one illegal one: a framing difference, not a grammar disagreement |
| (empty input) | reject | reject | accept | the same framing in the other direction: an empty stream holds zero texts and jq calls that a success, while RFC 8259 requires one text to be present |
| `"\ud800"` | accept | accept | reject | jq layers a surrogate well-formedness policy on top of the grammar |
| `{"a":1,"a":2}` | accept | accept (last wins) | accept (last wins) | duplicate handling is mapping-construction policy (RFC 8259 §4); oracle agreement here is not evidence about semantics |
| U+000C between tokens | reject | reject (both `strict` modes) | reject | agreement; the "form feed is JSON whitespace" idea comes from ECMA-262's *Whitespace* production |
| `false`, `null` as whole documents | accept | accept | accept, but only with `jq empty` | `jq -e .` exits 1 when the last output value is `false` or `null`, so `-e` answers a different question than recognition |

Two invocation traps are encoded in the script instead of left to memory: `jq -e .` conflates a null/false *result*
with a parse failure, and handing an oracle a file argument instead of stdin makes it report an unrelated I/O error
as a parse error. Fixture bytes go to stdin so all three tools see identical bytes. Neither oracle reports byte
spans, so span evidence stays Pyglot-side.

### Real parser consumption

The Pyglot core ships no command-line front end: its workspace declares no `[[bin]]`, and its `json` example calls a
handwritten parser instead of loading a description. Recognition evidence therefore runs through `pyglot-lab`, the
one consumer that loads an authored grammar+lexer pair and drives the real scanner and parser over a corpus:

```sh
pyglot-lab corpus languages/json/corpus.json                       # 29 passed, 0 failed
pyglot-lab parse  languages/json/grammar.pyglot --lexer languages/json/lexer.lex --input <file> --format json
```

The pinned revision is declared once, in `tools/pyglot-pin.json`. What a core CLI still needs — the loader API is
already sufficient — is a *language source* that resolves `json` (or `json@rfc8259+ecma404-2nd`) to a directory of
this collection, manifest-driven loading of the `entry.grammar` / `entry.lexer` roles instead of two hand-supplied
paths, and a `--language` flag on a parse/query binary.

## Provenance and license

- Grammar verbatim from `pyglot-examples` `crates/pyglot-lab/grammars/json.pyglot` at revision
  `b4090985f47f292c84ccef963e5766eb08528daf`; lexer from `json.lex` at the same revision, re-authored in native
  notation as described above. Authored in-house, no third-party material.
- Eight corpus fixtures byte-identical to `pyglot` core `core/tests/fixtures/json/` at revision
  `59e30633483d55248a426318169336657c077aa9`.
- Dual-licensed MIT OR Apache-2.0 (repository `LICENSE-MIT`, `LICENSE-APACHE`, `NOTICE`).

## Status

`candidate`: description, corpus, oracle comparison and external runner evidence exist, but before `maintained`

1. at least one consumer outside this repository must select this directory by path and keep doing so (the
   `pyglot-examples` lab consumers still compile their own local copy; the repoint is gated on a published
   snapshot the examples can pin — publishing is user-owned),
2. compatibility verification against the pinned Pyglot revision must run continuously rather than as a local
   script, and
3. `language.json` `consumers.known` must be non-empty.
