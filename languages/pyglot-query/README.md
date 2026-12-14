# Pyglot structural query — strict compiler syntax profile

A conformance description of the **strict structural-query syntax** accepted by the
Pyglot core query compiler (`compile_query` in `core/src/structural.rs`): S-expression
patterns over node kinds with optional authored-field constraints and adjacent `@`
captures. The description is a **conformance comparator** for that syntax, not a second
authoritative compiler: recognition is described and asserted here; schema resolution,
matching, capture binding and host resource policy are core behaviour and are deliberately
not modelled. The existing compiler is a syntax oracle for this description, never an
oracle for its own correctness — the fixtures carry independently reviewed verdicts and
the differential reports disagreements instead of resolving them.

## Files

| File | Role |
|---|---|
| `language.pyglot` | the production description: one combined concise source (`lexer` + `parser` sections), fully native — compiles natively to a conflict-free ELR(1) parser |
| `corpus.json` + `fixtures/valid/`, `fixtures/invalid/` | 31 conformance cases (17 valid, 14 invalid) |
| `resource-policy.json` + `fixtures/resource-policy/` | 4 host-resource-boundary cases — a separate documented group, never conformance rejections (see Corpus) |
| `oracle/query_reference_model.py` | the preserved independent reference model (two parsers, 40,040-input sweep) |

## Consuming this description

The description is consumed by the `pyglot-lab` runner built from the revision
declared in `tools/pyglot-pin.json` — the combined `language` manifest entry
requires the combined-support runner revision, which is pending publication
(see Status; local verification used the exact revision recorded in Provenance):

```bash
pyglot-lab corpus languages/pyglot-query/corpus.json              # 31 conformance cases
pyglot-lab corpus languages/pyglot-query/resource-policy.json     # 4 boundary cases (grammar accepts)
python3 scripts/check_pyglot_query_oracle.py --lab "$PYGLOT_LAB"  # the four-way differential
```

The `corpus` command is the combined-description entry point: it compiles the
single source through the combined front end — one scanner plan and one parser
plan per manifest, ELR(1) generation included. The `check`/`scan`/`parse`/`search`
commands still take split-file inputs; `scripts/check_pyglot_query_oracle.py`
feeds `search` the same adopted file's `lexer` and `parser` section bodies, cut
at the top-level section markers (a transport-level split, no re-authored
description — see the script's `split_sections`).

Query sources are exact UTF-8 bytes passed inline (`search --query`): the raw syntax has
**no comment form** — `#` is an ordinary name character. The runner's `--query-file`
adapter strips `#` line comments; that adapter is a consumer-side concern outside this
description, and file fixtures here are therefore read as exact bytes, never
comment-stripped. The `.pgq` extension used by the fixtures and the `pyglot-query`
editor id are proposals, not an adopted format.

## Covered constructs

* **One root pattern**; trailing input after the root is not part of the language.
* **Head names**: any nonempty run of Unicode scalars excluding whitespace, `(`, `)` and
  `@`. No global colon splitting, no conventional-identifier restriction: `:` and `#`
  are ordinary name characters (`#head`, `@über`, `field::` are valid tokens).
* **Qualified heads**: `terminal:NAME` / `component:NAME` category prefixes (whole WORD
  tokens under longest match); `(component::)` is a qualified head whose name is `:`;
  `(:)` is a valid head (possibly schema-invalid at preparation time).
* **Ordered immediate-child subsequences**: each child occupies one position of the same
  ordered, distinct subsequence of the root's immediate children; there is no descendant
  or wildcard form in this syntax.
* **Field constraints**: a child may be preceded by a field token ending in `:` with a
  nonempty prefix. Both empty categories are valid field tokens even though they are
  invalid heads: `(X terminal: (Y))` is a valid field constraint, `(terminal:)` is not.
* **Captures**: `@name` adjacent to a closed pattern; capture names may contain `:` and
  `#`; duplicate capture labels are accepted (binding policy is host behaviour).
* **Whitespace**: the Unicode White_Space scalars (Rust `char::is_whitespace`) between
  any two tokens — NBSP (U+00A0) is trivia, U+001C (FILE SEPARATOR) is name material.
  Both boundaries are pinned by fixtures (`nbsp-trivia`, `control-scalar-in-name`).
* **Unbounded recognition**: the grammar carries no size or nesting limit.
* **Exact UTF-8 byte spans** for every rejected token, pinned by the corpus.

## Known unsupported

* **Not an authoritative compiler.** Schema validity, matching semantics, capture binding
  and query execution are core behaviour, neither described nor asserted here. Replacing
  the core frontend with this description is a separate bootstrapping/design decision,
  not a prerequisite of it.
* **Host resource policy is not grammar.** The core compiler enforces a 16,384 UTF-8-byte
  bound and a 128-pattern nesting bound; this grammar recognises arbitrarily large and
  deeply nested queries. No conformance fixture claims the grammar rejects oversized
  input — the four boundary cases live in the separate `resource-policy` group (see
  Corpus), and the oracle script asserts the host rejections *with their policy reasons*.
* **No comment form.** `#` is an ordinary name character, so a leading `#` is a syntax
  error (`hash-comment-inline` fixture). File-dialect `#` line comments are a
  consumer-adapter concern (the runner's `--query-file` path), outside this description.
* **No descendant queries, wildcards, predicates or implicit schema validation** — the
  core compiler documents them as intentionally not implicit. A compiled query is only
  meaningful once prepared against a structural schema, which this description does not
  model.
* **Strict capture adjacency.** Whitespace between a closed pattern and `@` is allowed
  trivia, but a capture token may not contain whitespace: `@ name` is not a capture
  (`capture-space-separated` fixture). Core rejects the same input at its parse stage
  with a different message; both hosts reject.
* **Head/field token rules.** Heads may not be exactly `terminal:`/`component:`; field
  tokens must end in `:` with a nonempty prefix. Pinned by `empty-terminal-head`,
  `empty-component-head`, `field-without-child`, `bare-colon-child`.
* **Encoding policy.** The runner consumes descriptions and inputs as UTF-8 text; an
  encoding-validation policy is not part of this description.

## Lexical capability gaps

**Closed by the combined concise adoption** (see below): the description now
carries **no raw-regex rule**, and `language.json` declares no
`lexer-source.raw-regex` capability.

The split lexer's four raw-regex rules (`WORD`, `FIELD_WORD`, `CAPTURE`,
`WHITESPACE`) were forced by notation gaps at authoring time: native classes
had no numeric/scalar escapes, so the Unicode White_Space set could not be
enumerated (G1); a raw regex was a whole-rule pattern that could not live
inside a fragment, so one inexpressible sub-pattern forced the entire rule raw
(G2); and `\p{White_Space}` property classes were absent from the pinned
notation — and gated inside negated classes even in revisions that added them
(G3, a version bound explicitly recorded at the time). Core revisions from
`4c7f4bd326e9` carry numeric escapes in native classes, so both classes the
query syntax needs are written natively in `language.pyglot`: the `NAME_CHAR`
fragment's negated class enumerates White_Space plus the three delimiters
(`(`, `)`, `@`), and `WHITESPACE` enumerates White_Space itself.

The fidelity-by-construction argument carries over from the enumeration rather
than from the regex syntax: White_Space members are exactly U+0009–U+000D,
U+0020, U+0085, U+00A0, U+1680, U+2000–U+200A, U+2028, U+2029, U+202F, U+205F
and U+3000 — nothing below U+0009, nothing between U+000E and U+001F, nothing
above U+3000 — which is what Rust's `char::is_whitespace` (the modelled
compiler's `\s`) reports. `nbsp-trivia` and `control-scalar-in-name` pin both
sides of the boundary, and the token-evidence parity over the whole corpus
(152 observations against the former `/\s+/`-based pair) pins the enumeration
against the old behaviour for every corpus input. An enumeration was chosen
over a property class deliberately: it is version-stable evidence tied to the
fixtures, not a property table that can drift under the description, and
property members inside negated classes remain a gated core capability.

`EMPTY_CATEGORY` was already native before the migration —
`("terminal" | "component") ":"` there, grouped per full literal as `("terminal:" | "component:")` here — and was verified token-equivalent to
the raw-regex original (`/(?:terminal|component):/`): identical terminal
streams, rules, byte spans and lexemes across the whole fixture corpus plus a
22-input boundary battery covering dominance ties (`terminal:`, `component:` vs
`WORD`/`FIELD_WORD`), qualified heads (`terminal:STRING`, `component::`,
`field::`, `::`), the whitespace boundary scalars and CRLF trivia.

## Combined concise adoption

The production description is one combined concise source, `language.pyglot`:
a `lexer` section and a `parser` section in a single file, compiled through the
combined source front end into the same scanner plan and parser plan the former
split pair produced. The pair (`grammar.pyglot` + `lexer.lex`) was retired in
the same change that adopted the combined file; its semantic commentary lives
on in the combined file's comments, and its verification history stays in this
README and the `language.json` provenance notes.

Concise constructs the description uses:

| Construct | Where | Replaces |
|---|---|---|
| Bare literal rule | `"("`, `")"` (lexer) | `LPAREN = "(" -> LPAREN`, `RPAREN = ")" -> RPAREN` |
| Inline quoted-literal terminals | `Pattern = "(" Head Child* ")" CAPTURE?` | the `terminal LPAREN` / `terminal RPAREN` declarations |
| `fragment` with a native negated class | `NAME_CHAR` | the raw-regex complement `[^\s()@]` under the three word rules — `#` and `:` stay ordinary name characters because the class excludes only White_Space and the three delimiters |
| Enumerated native class for trivia | `WHITESPACE` | the raw regex `/\s+/` (same scalar set, natively written) |
| Pairwise dominance block | three `a > b` edges, unchanged | — (identical arbitration: equal-length overlaps only) |

**Deliberate terminal identity change.** The two parentheses no longer emit
`LPAREN`/`RPAREN` — each bare literal rule emits its literal as both its
terminal identity and its authored rule name. The declared old-to-new terminal
identity mapping (the adoption contract a comparing tool must supply, because
the runner never infers one) is:

```text
LPAREN → "("    RPAREN → ")"    everything else → identity
```

applied to both the `terminal` and the `rule` field of every token observation.
This compact variant is the shipped description; the identity-preserving
compatible variant was the equivalence-proof control and is not maintained
here.

**Verification (reproducible).** A `pyglot-lab` built from the
combined-support runner revision (see Provenance for the exact verified
revisions):

```bash
# 1. native corpus parity under the combined entry: 31/31 and 4/4, rc 0
pyglot-lab corpus languages/pyglot-query/corpus.json
pyglot-lab corpus languages/pyglot-query/resource-policy.json

# 2. evidence parity under the declared mapping: capture token evidence for the
#    retired split baseline (recovered from the history that retired it) and for
#    the combined file, apply the mapping to the baseline's terminal AND rule
#    identities, and require field-equal JSON payloads — 152 token observations
#    and 31 scanner stop records across the 31 cases.
pyglot-lab corpus SPLIT-BASELINE.json --evidence tokens --format json
pyglot-lab corpus languages/pyglot-query/corpus.json --evidence tokens --format json

# 3. the independent differential is unchanged: four-way fixture table plus the
#    seeded sample, 0 disagreements
python3 scripts/check_pyglot_query_oracle.py --lab "$PYGLOT_LAB"
```

## Corpus

`corpus.json` holds 31 conformance cases — 17 valid, 14 invalid — run by the corpus
runner against this description (one scanner and parser plan per description):

```bash
pyglot-lab corpus languages/pyglot-query/corpus.json   # 31 passed, 0 failed
```

Invalid cases pin the failure category **and** the UTF-8 byte span, so a scanner or
parser regression that changes the reported location is visible. Categories used:
`unexpected_token`, `early_eof`, `lexical_failure`. No case asserts `internal` or
`parse_conflict`: an infrastructure error, a budget exhaustion or a grammar-generation
conflict is never a legitimate rejection of a source-language input.

Every one of the 35 verdicts from the contribution package (31 conformance + 4 boundary)
was independently re-reviewed against the description and the reference model before
being pinned; the package's flags were not copied blindly. Spans were derived from
runner output and re-counted byte by byte by hand before pinning; four initial
predictions were corrected during authoring (`field-without-child` — predicted span out
of range; `empty-terminal-head`, `empty-component-head`, `capture-space-separated` —
byte miscounts on multi-byte category prefixes).

**The resource-policy group is deliberately separate.** `resource-policy.json` +
`fixtures/resource-policy/` hold the four host-boundary cases (nesting depth 128/129,
16,384/16,385 bytes). The grammar **accepts all four** — that is the language claim:
recognition from this grammar is unbounded, and no fixture may masquerade a host-policy
rejection as a grammar rejection. The host side is asserted separately, with reasons:
`scripts/check_pyglot_query_oracle.py` requires the compiler to accept the two
in-boundary cases and to reject exactly the two oversized ones with its policy messages
(`query nesting exceeds 128 nodes`, `query exceeds 16 KiB limit`). The collection's
coverage-gaps mechanism was intentionally *not* used for this group: a coverage gap
would require the description itself to reject the oversized inputs, contradicting the
claim above.

## Independent comparison

`scripts/check_pyglot_query_oracle.py` compares four verdicts for every conformance
fixture: the corpus expectation, the runner's verdict on the description, the
preserved Python reference model (`oracle/query_reference_model.py`), and core's
`compile_query` verdict driven through the runner's `search --query` path. The compiler
verdict is classified by protocol error kind, not exit status alone: `query_syntax` is a
compiler rejection; `query_schema` means `compile_query` **accepted** and schema
preparation rejected the query against this description's own schema — the expected
outcome for almost every fixture, because the example names (`X`, `Range`, …) are
query-language examples, not node kinds of this grammar.

* **Default run (~2 s)**: 31 + 4 fixtures plus a deterministic subset of the
  contribution's seed-193 stream (150 random + 150 generated/mutated inputs) across all
  three implementations. Sampled inputs assert *agreement only* — the temporary manifest
  carries a placeholder failure category for model-rejected samples solely to satisfy
  the manifest schema, and that placeholder is never compared. Result: **0
  disagreements**.
* **`--full` (~9 s)**: additionally the contribution's complete sweep — 30,000 random +
  10,000 generated/mutated inputs (seed 193), both model sides compared on acceptance
  *and* the raw pattern/capture/field tree, counts asserted against the recorded result
  (`random_accepted=20`, `generated_accepted=6791`) — plus 1,000 further Rust-side
  samples. Result: counts match, **0 disagreements**.

The reference model preserves the contribution's two independent parsers: a
character-level model of the strict query compiler (`lex_query`/`take_name`/
`parse_pattern` semantics, the explicit Unicode White_Space set) beside a token-class
model of this description. It was reviewed against `core/src/structural.rs` at core
revision `5ebe17c6065241195c156aab072721b0bb38b162`; that file is byte-identical at the
core revision resolved by the pinned pre-combined runner's Cargo.lock
(`321e0fc6511b4dde4ea1b906efc69689e8e8dbda`) and at core
draft revision `613d6707c18c` (verified by diff), so the model describes all three.

One mechanism divergence is documented rather than divergent in verdict:
`capture-space-separated` (`(X) @ name`) is rejected by the description **lexically**
(the bare `@` matches no token → `lexical_failure`) while core rejects it at its parse
stage (`expected a name after @`). Both hosts reject; the corpus pins the description's
category. No acceptance-level disagreement exists in any asserted input, and
`DOCUMENTED_DIVERGENCES` in the oracle script is intentionally empty: a future
disagreement is a failure to investigate, not a divergence to absorb.

## Provenance and license

Authored from the pyglot-query language contribution package; the candidate grammar and
lexer were adopted **unchanged in rules** after native compilation and the full fixture
differential confirmed them — only semantic commentary was added, and `EMPTY_CATEGORY`
was rewritten natively (verified token-equivalent, above). The contribution's
executable differential model is preserved as `oracle/query_reference_model.py` with
its provenance recorded in its module docstring. Review basis:
`core/src/structural.rs` at core revision `5ebe17c6065241195c156aab072721b0bb38b162`
(byte-identical at `321e0fc6511b4dde4ea1b906efc69689e8e8dbda` and at draft revisions
`613d6707c18c` and `c4c600bc848f`; both are pre-rewrite draft revisions — the same changes publish as `9f0f6efbd585` and `4c7f4bd326e9`). The full differential was additionally re-run
against a scratch runner built on `c4c600bc848f` with identical results (0
disagreements). One toolchain fact surfaced by that re-run and is recorded here rather
than papered over: at that time the published runner revision did not compile unmodified
against core drafts at or after `13bf412`, which renamed `ParserConflict::participant_count`; the
scratch build needed a one-field shim in the runner's conflict-diagnostic report (a code
path this description's conflict-free grammar never reaches). That drift is closed on the
published line and was measured closed, not assumed: the runner revision
`tools/pyglot-pin.json` names now builds unmodified, `cargo build --locked`, against the core
revision that runner resolves, and that core is a descendant of `13bf412` — the published
runner reports the same fact through the post-rename surface
(`conflict.participants.len()`), so no shim is needed on either half of the pinned build.

License: MIT OR Apache-2.0 (repository licenses apply).

**Combined adoption (2026-12-13).** The description was migrated to the
combined concise source `language.pyglot` — compact variant with bare-literal
parentheses, derived from the concise-migration package candidate with the
split pair's semantic commentary merged in and the candidate's provenance
header comments stripped — and the split pair was retired in the same change.
Verified on core `dcb2492c5010ce1499e8e94865930525215a052d` through a
`pyglot-lab` built from pyglot-examples `394628dafd23963fc33819a020deb93c604a05a3`
(the combined-support runner revision): native corpus 31/31 and resource-policy
4/4; token evidence field-equal to the split baseline under the declared
`LPAREN → "("`, `RPAREN → ")"` mapping — 152 token observations and 31 stop
records, 85 paren-terminal tokens remapped; the four-way differential unchanged
(0 disagreements, fixture table plus the 300-input seeded sample). The core
revision that verification ran on was already published on the core development
branch, which the pin's core field named at that date, while the combined-support
runner was not published and could not be pinned; both halves now name published
revisions, and the runner the pin names resolves the core the pin names, so this
description's corpus and resource-policy steps run on that published pairing
(`tools/pyglot-pin.json`). Re-measured against the pinned pairing on 2026-12-14,
every figure in the paragraph above reproduced: corpus 31/31 and resource-policy 4/4 with rc 0,
152 token observations with 31 stop records, and the four-way differential still at 0
disagreements.

## Status

**candidate** — content complete with a passing conformance corpus and a passing
four-way independent comparison, but not yet consumed outside this repository.
Planned consumption: the pyglot-examples query-file source adapter and recipe runner
loading this description through the collection checkout override; CLI named-language
resolution once language-source resolution lands. Promotion beyond candidate is a
separate decision. The pin work this description used to depend on is finished:
its manifests name the combined entry, and `tools/pyglot-pin.json` now names a
*published* runner that loads the combined entry and resolves the *published*
core revision the pin records, so the CI corpus and coverage-gaps steps for this
description run on the pinned pairing itself — no locally built runner and no
unpublished revision anywhere in the story (the locally verified build of the
adoption stays recorded in Provenance as dated evidence).