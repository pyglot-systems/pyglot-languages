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
| `grammar.pyglot` | the production grammar (compiles natively to a conflict-free ELR(1) parser) |
| `lexer.lex` | the lexical rules; native notation except four raw-regex word rules (see below) |
| `corpus.json` + `fixtures/valid/`, `fixtures/invalid/` | 31 conformance cases (17 valid, 14 invalid) |
| `resource-policy.json` + `fixtures/resource-policy/` | 4 host-resource-boundary cases — a separate documented group, never conformance rejections (see Corpus) |
| `oracle/query_reference_model.py` | the preserved independent reference model (two parsers, 40,040-input sweep) |

## Consuming this description

The description is consumed by the pinned `pyglot-lab` runner (revision declared in
`tools/pyglot-pin.json`; the runner is built from the pyglot-examples checkout at that
revision):

```bash
pyglot-lab check languages/pyglot-query/grammar.pyglot            # ELR(1) generation
pyglot-lab corpus languages/pyglot-query/corpus.json              # 31 conformance cases
pyglot-lab corpus languages/pyglot-query/resource-policy.json     # 4 boundary cases (grammar accepts)
python3 scripts/check_pyglot_query_oracle.py --lab "$PYGLOT_LAB"  # the four-way differential
```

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

Four rules keep a whole-rule raw regex. Each is forced by a capability gap of the native
lexical notation, not author preference; the manifest lists `lexer-source.raw-regex` as
a required capability so the dependency is visible rather than implicit.

| Gap | Missing capability | Where it bites |
|---|---|---|
| G1 | The Unicode White_Space set cannot be denoted in a native character class of the pinned runner revision: its classes support only the escapes `\t \n \r \\ \" \] \[ \- \^` (no hex/scalar escapes), so the ~30 White_Space scalars cannot be enumerated; `\p{…}` property classes are absent from the lexer notation of the pinned runner revision, and even in core revisions that have them, property members are rejected inside negated classes (`PropertyInNegatedClass`). The complement `N = alphabet \ (White_Space ∪ { ( ) @ })` is therefore inexpressible in the pinned notation. Version bound: core draft `c4c600bc848f` added numeric escapes to native classes (only Unicode property escapes are gated in negated classes), and a fully native lexer built on them produces identical token streams on all 57 corpus + boundary-battery inputs against a draft-based runner; the raw rules remain forced for the pinned toolchain the description must run on | `WORD`, `FIELD_WORD`, `CAPTURE` (all built on N) |
| G2 | A raw regex is a whole-rule pattern only — it cannot be combined with native atoms nor used inside a `fragment` — so one inexpressible sub-pattern forces the *entire* rule raw | `CAPTURE` loses its native `"@"` literal atom; the word rules lose named-fragment structure |
| G3 | Version bound: `WHITESPACE` could be written `[\p{White_Space}]+` in core revisions with property-class support, but the pinned runner revision cannot parse that notation at all, and the description must run on the pinned toolchain | `WHITESPACE` keeps `/\s+/` |

`WHITESPACE = /\s+/` additionally carries a fidelity-by-construction argument: the
modelled compiler's lexical classes are regex-engine `\s`, i.e. exactly Rust's
`char::is_whitespace` (Unicode White_Space). Keeping the same pattern keeps the
description's lexer token-identical to the modelled behaviour by construction, rather
than re-deriving it through a second notation whose property tables could drift. The
`nbsp-trivia` and `control-scalar-in-name` fixtures pin both sides of the boundary
either way.

`EMPTY_CATEGORY` is **native** — `("terminal" | "component") ":"` — because no gap forces
it raw. The rewrite was verified token-equivalent to the raw-regex original
(`/(?:terminal|component):/`): identical terminal streams, rules, byte spans and lexemes
across the whole fixture corpus plus a 22-input boundary battery covering dominance ties
(`terminal:`, `component:` vs `WORD`/`FIELD_WORD`), qualified heads (`terminal:STRING`,
`component::`, `field::`, `::`), the whitespace boundary scalars and CRLF trivia.

## Corpus

`corpus.json` holds 31 conformance cases — 17 valid, 14 invalid — run by the pinned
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
fixture: the corpus expectation, the pinned runner's verdict on the description, the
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
pinned runner's core revision `321e0fc6511b4dde4ea1b906efc69689e8e8dbda` and at core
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
`613d6707c18c` and `c4c600bc848f`). The full differential was additionally re-run
against a scratch runner built on `c4c600bc848f` with identical results (0
disagreements). One toolchain fact surfaced by that re-run and is recorded here rather
than papered over: the pinned runner revision does not compile unmodified against core
drafts at or after `13bf412`, which renamed `ParserConflict::participant_count`; the
scratch build needed a one-field shim in the runner's conflict-diagnostic report (a code
path this description's conflict-free grammar never reaches). The drift is pre-existing
and reported separately — updating `tools/pyglot-pin.json` is out of scope for this
description.

License: MIT OR Apache-2.0 (repository licenses apply).

## Status

**candidate** — content complete with a passing conformance corpus and a passing
four-way independent comparison, but not yet consumed outside this repository.
Planned consumption: the pyglot-examples query-file source adapter and recipe runner
loading this description through the collection checkout override; CLI named-language
resolution once language-source resolution lands. Promotion beyond candidate is a
separate decision; updating `tools/pyglot-pin.json` is explicitly out of scope for this
description.