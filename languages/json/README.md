# JSON — RFC 8259 / ECMA-404 (2nd edition) syntax profile

Recognition of JSON *syntax*: one combined Pyglot description — a `lexer` section and a `parser` section in a single
concise source — that accepts exactly the JSON texts of RFC 8259 (which adopts the ECMA-404 grammar and lifts the old
"object or array only" top-level restriction). Nothing here evaluates numbers, decodes strings, or enforces an
encoding policy — those are consumer decisions, and the places where that separation matters are stated explicitly
below.

| Field | Value |
|---|---|
| Identity | `json` / `rfc8259+ecma404-2nd` / profile `syntax` |
| Subset status | `full-for-profile`: every production of the profile's grammar is covered |
| Status | `candidate` (see *Status* below for what is missing before `maintained`) |
| Description | `language.pyglot` (one combined concise source: `lexer` + `parser` sections, no raw-regex rule) |
| Corpus | `corpus.json` — 17 valid + 24 invalid cases, `pyglot-lab corpus` schema |
| Oracles | Python `json` (`strict=True`), `jq` — compared by `scripts/check_json_oracle.py` |

## Files

```text
language.json      manifest: identity, profile, coverage, provenance, corpus and oracle metadata
language.pyglot    the description: structural characters, number, string, whitespace skip, and the value grammar
corpus.json        runner manifest; resolves the description and the fixtures inside this directory
fixtures/valid/    17 JSON texts that must be recognised
fixtures/invalid/  24 inputs that must be rejected, each with an expected failure category and byte span
```

## Consuming this description

The directory is self-contained: `corpus.json` references only files inside it, so a checkout, a vendor copy and a
development override are all used the same way — by explicit path.

```sh
pyglot-lab corpus languages/json/corpus.json                       # 41 conformance cases
pyglot-lab corpus languages/json/corpus.json --evidence tokens --format json
```

`corpus` is the combined-description entry point: it compiles the single source through the combined front end — one
scanner plan and one parser plan per manifest, ELR(1) generation included. The `check`/`scan`/`parse`/`search`
commands still take split-file inputs, so a workflow that needs them must cut the two top-level section bodies out of
`language.pyglot` itself; that is a transport-level split of the same bytes, not a re-authored description.
`scripts/check_json_oracle.py` needs no such split: it drives recognition only through `corpus`, which is the command
that consumes the combined entry.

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

**Closed by the combined concise adoption** (see below): the description carries **no raw-regex rule**, and
`language.json` declares no `lexer-source.raw-regex` capability.

`STRING` was the one rule the split lexer had to write as a whole-rule raw regex, and the reasons were capability
gaps of the native notation at authoring time, not preference:

| Gap | Missing capability (then) | Where it bit |
|---|---|---|
| G1 | hex/Unicode scalar escapes in character classes (`\xNN`, `\u{…}`): the supported escape set was `\t \n \r \\ \" \] \[ \- \^`, so the class bounds U+0000 and U+001F of `[^"\\\x00-\x1F]` could not be written at all | `STRING` unescaped-character class |
| G2 | counted repetition (`{n}`, `{n,m}`): only `?`, `*`, `+` existed | `\u` + exactly four hex digits (and Lua's `\ooo`, `\xNN`, `\u{…}`) |
| G3 | a raw regex was a whole-rule pattern only — it could not be combined with native atoms nor used inside a `fragment` | one un-expressible sub-class (G1) forced the *entire* `STRING` rule opaque, losing named-fragment structure for the escape alternatives that *were* native |

All three are closed at the core revision named in `tools/pyglot-pin.json`: `78c5f7a1d191` added `\xNN` and `\u{…}`
members to native classes (and refuses unencodable scalars where they are written), and `9dba7d00b0a0` added the
`{m}`, `{m,n}` and `{m,}` postfix counts, kept as authored counts in the compiled specification rather than expanded
into repeated atoms. G3 then disappears with the other two: a rule with no inexpressible atom has no reason to be
opaque. The same three capabilities are recorded as measured facts against this profile in the
[capability matrix](../../docs/capability-matrix.md) (`lexer-source.scalar-escapes`,
`lexer-source.counted-repetition`), each pinned by corpus cases on both sides of the boundary it states.

Core migrated its own production JSON scanner to the native shape at `f4516f921b6d`, and it is worth recording *how*
that was justified, because this rule rests on the same kind of argument: the change keeps the former raw patterns in
its test module as the reference side of a differential that compares the two scanners on token identity, token spans
and stop reason over every fixture the workload carries plus exhaustive short words over the number and string
alphabets. A widened escape set or a shifted C0 bound is a divergent token stream there, not a review argument.

`NUMBER` and `WHITESPACE` were already native before the migration (a `fragment DIGIT` plus classes and postfixes),
and remain byte-for-byte the same rules here; `fragment HEX` is new only because the counted escape now names its
digit class. `NUMBER`'s spelling is unchanged by the migration, so the leading-zero behaviour described under
*Corpus* is unaffected.

## Combined concise adoption

The production description is one combined concise source, `language.pyglot`: a `lexer` section and a `parser`
section in a single file, compiled through the combined source front end into the same scanner plan and parser plan
the former split pair (`grammar.pyglot` + `lexer.lex`) produced. The pair was retired in the same change that adopted
the combined file; its semantic commentary lives on in the combined file's comments, and its verification history
stays in this README and the `language.json` provenance notes.

Concise constructs the description uses:

| Construct | Where | Replaces |
|---|---|---|
| Named literal rules, implicit emit | `LBRACE = "{"` … `NULL = "null"` | `LBRACE = "{" -> LBRACE` … (the arrow was redundant: the terminal identity is the rule name) |
| `fragment` with a native negated class containing scalar escapes | `STRING`, with `[^\"\\\x00-\x1F]` | the whole-rule raw regex `/"(?:[^"\\\x00-\x1F]|\\["\\\/bfnrt]|\\u[0-9A-Fa-f]{4})*"/` |
| Counted repetition on a fragment reference | `HEX{4}` in `STRING` | the raw regex's `[0-9A-Fa-f]{4}` |
| Native class + postfixes + fragments | `NUMBER`, `WHITESPACE` | unchanged: the pair already wrote these natively |
| Optional contents and grouping in grammar productions | `Object`, `Members`, `Array`, `Elements` | unchanged |

**No terminal identity changes.** Every terminal identity and every authored rule name the pair emitted is preserved
(`LBRACE`, `RBRACE`, `LBRACKET`, `RBRACKET`, `COMMA`, `COLON`, `STRING`, `NUMBER`, `TRUE`, `FALSE`, `NULL`), so the
declared old-to-new mapping — the adoption contract a comparing tool must supply, because the runner never infers one
— is:

```text
every terminal identity → itself    every authored rule name → itself
```

applied to both the `terminal` and the `rule` field of every token observation. This is why the shipped evidence is
not merely equal *under a mapping* but byte-equal to the retired pair's evidence: the mapping is the identity, so
anything a consumer selects by name (`LBRACE` in a query, a highlighter's token table) keeps working unchanged. The
compact candidate of the same migration package instead spells the nine structural rules as bare literals
(`"{"`, `"}"`, `"["`, `"]"`, `","`, `":"`, `"true"`, `"false"`, `"null"`), which renames nine of the eleven terminal
identities to literal spellings — core's own internal JSON scanner uses exactly that vocabulary, which is why the
variant exists and why the choice has to be stated rather than assumed. Renaming the whole structural vocabulary is
not a spelling change, and its own header records that adopting it needs consumer reconciliation first, so the
compact variant is the equivalence-proof control here and is not a shipped file.

**No lexical dominance either way.** Neither spelling declares a dominance edge: this profile has no identifier-shaped
rule, so no two rules can match the same input at equal length, and longest-match arbitration is total. That was
measured, not assumed: a three-case arbitration run over `[truex]`, `[falsey]` and `[nullex]` — executed against the
retired pair and against the combined file — gives `TRUE`/`FALSE`/`NULL` followed by a `lexical_failure` at the byte
after the keyword, with identical token spans and identical stop records on both sides (3/3, rc 0). Those three inputs
are *not* in `corpus.json`: the shipped corpus carries no keyword-prefix case, so this arbitration is migration
evidence rather than a maintained conformance claim.

**Concise vocabulary audit (2026-12-14).** The file was re-read against the concise surface the pairing in
[`tools/pyglot-pin.json`](../../tools/pyglot-pin.json) names — not against what the migration happened to adopt — to
ask whether any rule here spends more vocabulary than the construct it expresses. Nothing is convertible here:
`fragment DIGIT` and `fragment HEX`, the counted `HEX{4}`, the negated class with scalar escapes in `STRING`, the
`["+" "-"]` and `[eE]` classes and `[\x20\t\r\n]+ -> skip` are already that surface's spellings. Nothing is left to
introduce either: the only sub-expressions a rule here reuses at all — the digit class and the hex-digit class — are
already fragments, and no rule repeats an atom in a position where a count would state a cardinality the postfixes do
not already state (`NUMBER`'s three `DIGIT` uses carry two distinct postfixes — `DIGIT*`, `DIGIT+`, `DIGIT+`). The two devices that would shorten
the file are refused on identity grounds, measured on both shipped evidence fields rather than argued:

* **A literal member group.** `group Structural` carrying the nine structural and literal members is the compact
  candidate's vocabulary, and it is not a re-spelling of the nine named rules. Spelled as bare literals it does not
  compile in this profile at all: the productions reference `TRUE` by name while the group emits literal-shaped
  terminals, and the reader refuses with `UndefinedReference("TRUE")`. Spelled with a per-member arrow
  (`"{" -> LBRACE`) it compiles and the accepted language is unchanged — 41/41 with the `terminal`, `span` and `lexeme`
  of all 404 observations byte-equal to this file's — but a group member's *authored rule name* is its decoded
  spelling, so the `rule` field of 261 observations across 27 of the 41 cases renames (`LBRACE` → `{`). The declared
  mapping is the identity on both fields, so the group form is refused for the same reason the compact candidate is:
  it renames what a consumer selects on. A group placed after an implicit-emit rule or a `fragment` additionally needs
  the `;` hard separator on the preceding declaration, or the reader reads the `group` header as a continuation of
  that pattern — refusing `UndefinedReference` on the preceding declaration's terminal when the swallowed pattern ends
  an implicit-emit rule, and `ExpectedDeclarationSeparator` when it lands inside a `fragment` (`UnknownDefinition {
  name: "group", … }` appears only in the rarer placement where the swallowed rule's own terminal stays unreferenced);
  the position this block occupies, right after the leading
  commentary, is one the reader accepts without it.
* **A quoted literal in a production.** `Value = Object | Array | STRING | NUMBER | "true" | "false" | "null"` links
  the terminal whose identity *is* that literal spelling, not the rule that happens to match it, so it is unreachable
  while the lexical rules are named: the same reader refuses `LinkedTerminalWithoutProducer("true")` against a scanner
  that emits `TRUE`. A production literal is therefore not a shortcut to a named terminal, only a second way to name an
  anonymous one.

No conversion was shipped from this audit and no identity moved; the audit's product is the two refusals above.

**Verification (reproducible).** A `pyglot-lab` built from the combined-support runner revision (see
*Provenance and license* for the exact verified revisions):

```sh
# 1. native corpus parity under the combined entry: 41/41, rc 0
#    (this profile declares no host resource policy, so there is no resource-policy
#     manifest to run: recognition-only, nothing here bounds size or nesting)
pyglot-lab corpus languages/json/corpus.json

# 2. evidence parity under the declared mapping: capture token evidence for the
#    retired split baseline (recovered from the history that retired it: parent
#    revision a711a6ff71e4, files languages/json/grammar.pyglot and lexer.lex with
#    their split-form corpus.json) and for the combined file, apply the mapping to
#    the baseline's terminal AND rule identities, and require field-equal JSON
#    payloads -- 404 token observations (808 mapped fields) and 41 scanner stop
#    records (28 end_of_input, 13 lexical_failure) across the 41 cases.
pyglot-lab corpus SPLIT-BASELINE.json --evidence tokens --format json
pyglot-lab corpus languages/json/corpus.json --evidence tokens --format json

# 3. the independent differential (corpus claim, Pyglot verdict, Python, jq) is
#    unchanged: 41 fixtures, 82 oracle comparisons,
#    70 agreeing, 12 asserted documented divergences, 0 unexplained disagreements
PYGLOT_LAB="$PYGLOT_LAB" python3 scripts/check_json_oracle.py

# 4. collection validation, which re-renders the capability matrix and fails on drift
python3 scripts/validate_collection.py
```

Beyond the corpus, equivalence of the two `STRING` spellings was checked on a 57-input boundary battery aimed at
exactly the migrated rule and the rules beside it: every escape form, four-hex cardinality from both sides
(`"\u12"`, `"\u123"`, `"\u12g4"`, `"\u00"`), the raw-scalar boundary scalars (U+0000, U+001F, U+007F, U+0080),
backslash/EOF edges (`"a\`, `"a\"`, `"abc`), the trivia boundary (U+000B, U+000C, U+00A0 between tokens) and the
number edges (`01`, `00`, `.5`, `+1`, `1e`, `1.`, `-`). The battery's accepted/rejected claims come from
`json.loads(strict=True)` (the battery contains no case in the BOM/stream-framing/surrogate divergence classes), the
runner agreed with the oracle on all 57 verdicts, and the two spellings' evidence payloads were field-equal over all
57 cases — 87 token observations, 29 of them `STRING`, 27 lexical-failure stops. That battery was a migration
verification run against the retired pair, kept out of the repository per the collection's fixture policy; the corpus
and the boundary cases it pins are the durable claims.

## Corpus

`corpus.json` uses the `pyglot-lab` corpus schema (`language`, `cases[]` with `name`, `input`, `accepted`, optional
`failure_kind` and `span`), keeps every path inside this directory, and pins **byte spans** for all failures.
`fixtures/invalid/empty-file.txt` uses `.txt` because it is not a JSON document at all — an empty input,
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
one consumer that loads an authored description and drives the real scanner and parser over a corpus:

```sh
pyglot-lab corpus languages/json/corpus.json                        # corpus: 41 passed, 0 failed
pyglot-lab corpus languages/json/corpus.json --evidence tokens --format json   # per-token spans and identities
```

The pinned revisions are declared in `tools/pyglot-pin.json`, and both of them name published revisions now: the core
field names the revision that carries the native notation `STRING` uses, and the runner field names the published
pyglot-examples tip whose `Cargo.lock` resolves exactly that core revision — so the two commands above run on a single
build whose runner half and core half the pin identifies together, which is the build the 41/41 and the token-evidence
figures were re-measured on. What the migration itself ran on stays dated history rather than a description of the pin:
that verification used a `pyglot-lab` built from the combined-support runner revision
`394628dafd23963fc33819a020deb93c604a05a3`, unpublished at the time of the adoption, and the pin deliberately did not
name an unpublished revision, so the published runner it could name at that moment was
`5370e6bdeb8af7d72c833001d7cb7950e66a3fad`, whose `corpus` command cannot load a combined manifest. That id is a
working copy of a draft that was still advancing; its tip
`e12d147a19422bcd0e36513d72d70a299ea613b6` differs from it
only by an added `AGENTS.md` — `Cargo.lock` and all 248 paths under `crates/` and `tools/` byte-identical (`git ls-tree -r`) — so the
cited id names the exact build input and rebuilding either tip gives the same program. The consequence the pin carried
as a transitional note is therefore discharged: the CI corpus step for this description runs against a published
combined-support runner, not against a runner that has to be built locally and reconciled by hand.
What a core CLI still needs — the loader API is already sufficient — is a *language source* that resolves `json` (or
`json@rfc8259+ecma404-2nd`) to a directory of this collection, manifest-driven loading of the `entry.language` role,
and a `--language` flag on a parse/query binary.

## Provenance and license

- Grammar verbatim from `pyglot-examples` `crates/pyglot-lab/grammars/json.pyglot` at revision
  `b4090985f47f292c84ccef963e5766eb08528daf`; lexer from `json.lex` at the same revision, re-authored in native
  notation as described above. Authored in-house, no third-party material.
- Eight corpus fixtures byte-identical to `pyglot` core `core/tests/fixtures/json/` at revision
  `59e30633483d55248a426318169336657c077aa9`.
- **Combined adoption (2026-12-13).** The two files became the combined concise source `language.pyglot` — the
  identity-preserving compatible candidate of the concise-migration package, with the split pair's semantic commentary
  merged in and the candidate's provenance header comments stripped — and the pair was retired in the same change.
  Verified on core `dcb2492c5010ce1499e8e94865930525215a052d` through a `pyglot-lab` built from pyglot-examples
  `394628dafd23963fc33819a020deb93c604a05a3`: corpus 41/41 (rc 0); token evidence field-equal to the split baseline
  under the identity mapping (404 token observations, 808 mapped fields, 41 stop records) and byte-equal as payloads,
  which is what an identity mapping buys; the oracle differential unchanged (41 fixtures, 82 oracle comparisons,
  70 agreeing, 12 asserted documented divergences, 0 unexplained disagreements). The native notation the rule now uses
  is not incidental to this description: `78c5f7a1d191` (scalar escapes in classes), `9dba7d00b0a0` (counted
  repetition), `52b3ff89bd2c` (executable witnesses for the shapes the raw-regex consumers claimed they needed) and
  `f4516f921b6d` (core's own JSON scanner authored natively, raw patterns retained as its differential reference) are
  all ancestors of the pinned core revision and of `main`.
- Dual-licensed MIT OR Apache-2.0 (repository `LICENSE-MIT`, `LICENSE-APACHE`, `NOTICE`).

## Status

`candidate`: description, corpus, oracle comparison and external runner evidence exist, but before `maintained`

1. at least one consumer outside this repository must select this directory by path and keep doing so (the
   `pyglot-examples` lab consumers still compile their own local copy; the repoint is gated on a published
   snapshot the examples can pin — publishing is user-owned),
2. compatibility verification against the pinned Pyglot revision must run continuously rather than as a local
   script, and
3. `language.json` `consumers.known` must be non-empty.

The consumer-visible dependency the combined form used to carry is closed, and it was closed by the pin rather than by
this description: the corpus manifest names the combined entry, and the runner revision `tools/pyglot-pin.json` names
now both loads that entry and resolves the core revision the same pin records, so item 2 has nothing left waiting on a
runner field that has not moved.
