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
| Corpus | `corpus.json` — 14 valid + 15 invalid cases, `pyglot-lab corpus` schema |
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
- **Form feed and any other non-JSON whitespace scalar is rejected between tokens.** RFC 8259 §2 lists four
  whitespace characters only, so this is the stricter side of a documented host difference: Python's `json.loads`
  (even `strict=True`) and `jq` both accept U+000C between tokens.
- **Raw C0 control characters inside strings are rejected by the lexer**, which is one of the two behaviours RFC
  8259 §7 allows ("may be rejected without further processing"); the alternative is accepting them and reporting a
  syntax error later. Lexical rejection is chosen so the failure carries the exact byte offset of the offending
  scalar. Python's `strict=True` agrees; `strict=False` does not.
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
pyglot-lab corpus languages/json/corpus.json     # → "corpus: 29 passed, 0 failed"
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

Eight fixtures are seeded from the Pyglot core's JSON vertical-slice fixtures (same owner, same dual license,
byte-identical copies); the rest are authored for this corpus. The core's handwritten
`src/json.rs`/`src/lexer/json.rs`/`src/lex/json.rs` composition is *not* used here: it is an independent comparator,
and reusing it would collapse the two independent implementations that make the comparison worth something.

## Independent comparison

`scripts/check_json_oracle.py` (repository root) runs, for every fixture: Python `json.loads(..., strict=True)`,
`jq -e .`, and the corpus expectation, and asserts a named verdict per fixture — including the documented
divergences (form-feed strictness, BOM, escaped lone surrogate, duplicate-key semantics). Divergences are asserted
by name, so a future oracle or description change that silently flips one of them fails the script instead of
quietly changing the profile. Neither oracle reports byte spans, so span evidence is Pyglot-side only.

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
