# Pyglot Languages

Reusable [Pyglot](https://github.com/pyglot-systems/pyglot) language descriptions for real languages, maintained as
a shared collection. This repository is the canonical home for general-purpose, reusable language descriptions;
narrower grammars stay with their owners: application subsets (such as the C# target-typed-new modernizer subset in
[pyglot-examples](https://github.com/pyglot-systems/pyglot-examples)), tutorial and teaching grammars, algorithmic
fixtures, conflict witnesses and research-specific descriptions.

A description here is a maintenance commitment, not a placeholder: each language directory declares its language and
version or profile, states covered and unsupported constructs, records provenance and licensing of any external
material, and ships valid and invalid source corpora used by compatibility tests. Descriptions are grown by improving
real coverage rather than by adding shallow grammars.

## Using the collection

Descriptions are plain files loaded by path. There is no package-manager step and no network fetch: external
consumers vendor or check out this repository and point at a description path; during development a local override
path selects a working copy of a description without editing consumer configuration defaults. The Pyglot CLI
language-source resolution (explicit file, then project configuration, then user configuration, then the installed
official collection) is being designed; until it lands, use explicit description paths.

Each language directory is self-contained by design: the corpus manifest resolves its description — one
combined `language` source, or a `grammar` + `lexer` pair — and its fixtures
*inside its own directory*, so pointing a runner at `languages/json/corpus.json` is enough — nothing reaches outside
the directory, and copying or vendoring one language directory keeps it working:

```sh
pyglot-lab corpus /path/to/pyglot-languages/languages/json/corpus.json                    # combined entry
pyglot-lab corpus /path/to/pyglot-languages/languages/csharp/corpus.json                  # combined entry
```

All four shipped descriptions are combined-form now, so `corpus` is how a description is compiled and run; the
runner's `check`, `scan` and `parse` verbs take split-form sources only — a grammar alone, a lexer alone, or a grammar
with `--lexer` — and refuse a combined file, so those verbs apply to split pairs and to no shipped description.

A development override is the same command against a working checkout of the collection instead of a vendored or
installed copy; the consumer's own configuration is not edited and the tested source identity is the checkout path.

## Repository layout

- `languages/<language>/` — one directory per language (e.g. `languages/json/`), containing the Pyglot
  description (one combined `language` source, or a `grammar` + `lexer` pair), the `language.json` manifest, the corpus manifest, the corpus fixtures and a coverage `README.md`. A versioned
  or profiled variant gets its own directory (e.g. `languages/lua-5.4-expanded/`). See `docs/collection-policy.md`.
- `docs/` — collection policy, metadata schema, classification, migration record and the roadmap, plus the
  capability vocabulary and the generated capability matrix.
- `scripts/` — collection validation, capability-matrix generation and oracle-differential tooling (stdlib Python; no
  build step).
- `tools/` — `pyglot-pin.json`, the canonical declaration of the Pyglot and runner revisions the corpora are verified
  against. It is the only place those revisions are written down.
- `consumers/<name>/` — small Rust crates that consume a description through the public core API to demonstrate a
  construct the description itself cannot carry. They are evidence about a boundary, not scanner libraries: no lexer
  modes, no language semantics, no core hooks. `consumers/lua-long-bracket/` is the current one.

## Status

Four descriptions, all `candidate`: content-complete with a corpus and an independent oracle, and not yet consumed
outside this repository (the rungs and their promotion rules are in `docs/collection-policy.md`).
The counts in the table are the shipped manifests as they stand at this revision, and `python3
scripts/validate_collection.py` is the gate that keeps them honest: on this checkout it reports **2108 checks, 0
failed, 4 language directories**, recorded here on 2026-12-15 against draft revision `4737382c`. That figure is a
recording of this revision, not a constant — a corpus, capability or description change moves it, and the change that
moves it re-records it here rather than leaving the older number standing.

| Description | Recognised | Tested | Declared unsupported | Oracle |
|---|---|---|---|---|
| [`languages/json/`](languages/json/README.md) | RFC 8259 / ECMA-404 2nd-edition syntax, in full | 41 corpus cases, 17 valid + 24 invalid | strict-by-policy items (BOM, duplicate-key policy, value decoding) | Python `json` (`strict=True`, non-standard constants refused via `parse_constant`) and `jq`, 12 named host divergences |
| [`languages/lua-5.4-expanded/`](languages/lua-5.4-expanded/README.md) | expanded Lua 5.4 syntax: all control flow, calls and the full suffix/call chain, tables, multiple assignment, local attributes, the complete operator set | 34 corpus cases, 18 valid + 16 invalid, plus 7 gap cases | long-bracket strings and comments, the interpreter line, a statement beginning with a parenthesized call prefix, vertical-tab and form-feed trivia, compile-time context checks | PUC-Rio `luac5.4 -p`, 1 named divergence; **constrained** oracle — it compiles, so it also reports context and semantic errors |
| [`languages/csharp/`](languages/csharp/README.md) | C# 12 syntax over directive-free source: declarations with generics and nested types, the statement set, the full operator chain, literals with digit separators | 51 cases, 19 valid + 12 invalid (category and byte span pinned) plus 20 declared-coverage-gap cases | conditional-compilation directives, interpolation, raw strings, contextual keywords, `switch`, lambdas, attributes, array creation, generic `is`/`as`, and two declared `>>`-adjacency over-acceptances | Microsoft.CodeAnalysis.CSharp 4.12.0 at `LanguageVersion.CSharp12` with a `Preview` control pass, 2 named divergences; **syntax-channel** oracle — compilation-stage diagnostics are ignored by design |
| [`languages/pyglot-query/`](languages/pyglot-query/README.md) | the strict structural-query syntax of the Pyglot core query compiler: root patterns, qualified and bare heads, field constraints, adjacent captures | 31 corpus cases, 17 valid + 14 invalid (category and byte span pinned), plus 4 resource-policy boundary cases in a separate documented group | not an authoritative compiler (recognition only — schema resolution, matching and binding are core behaviour); host resource policy (16 KiB / 128 nesting) asserted separately with reasons, never as grammar rejection; no comment form in raw syntax | the preserved Python reference model and core's `compile_query` (via the runner's `search --query` path) — a four-way differential, 0 disagreements; **constrained** oracle framing: the compiler is a syntax oracle for the description, not an oracle for its own correctness |

GitHub Actions runs the validator and every `corpus.json` and `coverage-gaps.json` manifest with the runner revision
from `tools/pyglot-pin.json`, then runs the independent JSON, Lua and C# checks, the pyglot-query oracle differential
and the Lua consumer tests. Both fields of that pin name published revisions: the runner field is the published
pyglot-examples draft tip, and the core field is the core revision that runner's own `Cargo.lock` resolves, so one
locked build of the pinned runner is simultaneously the pinned runner and the pinned core, and every count in this
collection was re-measured on that build. Both revisions were resolved against the published branches on 2026-12-14.
That pin closed the period in which the published runner predated the combined entry point — the period in which the
descriptions that were already written in the combined form, `languages/json/` and `languages/pyglot-query/`, had
manifest steps that could only fail. The collection has since moved every description to that form (Lua adopted it on
2026-12-13 and C# on 2026-12-14), so the two names above belong to that dated period and do not describe a current
subset of the collection. The verification of that
migration still stands where it was recorded, in each description's provenance, as dated evidence about the
unreleased build it ran on — pinning an unpublished revision was never an option, which is exactly why the pin waited
for a published one. The local
commands below make each claim separately visible; every supported host differential asserts documented divergences
rather than silently tolerating them:

```sh
python3 scripts/validate_collection.py
for manifest in languages/*/corpus.json languages/*/coverage-gaps.json; do
  test ! -f "$manifest" || pyglot-lab corpus "$manifest"
done
python3 scripts/check_json_oracle.py
python3 scripts/check_lua_oracle.py
python3 scripts/check_csharp_oracle.py --build-dir "${TMPDIR:-/tmp}/pyglot-csharp-oracle"
python3 scripts/check_pyglot_query_oracle.py   # add --full for the complete 40k-input sweep
cargo test --manifest-path consumers/lua-long-bracket/Cargo.toml
```

The C# check compares manifests only with Roslyn's syntax channel; it excludes language-version and compilation
diagnostics. Build and restore output goes to the supplied external directory so validation does not add generated files
to the checkout.

`coverage-gaps.json` is not a failure list. Its cases are valid Lua that this profile rejects, kept apart from the
conformance corpus because "this profile rejects it" and "this input is invalid Lua" are different claims; the oracle
differential requires the reference implementation to keep accepting every one of them.

Recognition capability limits found while building these descriptions are recorded in the description that found them
(the JSON, Lua, C# and pyglot-query `Lexical capability gaps` sections) instead of being worked around silently — for example, Lua
long-bracket delimiters need remembered state, and a bounded regex for them was measured rather than assumed: it merges
two adjacent long strings into one token. Four of those records are the mirror case — notation gaps rather than language
limits — and all four are closed as of 2026-12-14: pyglot-query's and JSON's in their combined concise adoptions of
2026-12-13, Lua's in that same day's adoption and C#'s in its adoption of 2026-12-14 — which is the order the sentences
below record them. pyglot-query's four raw rules existed only because the notation at authoring time
could not denote the Unicode White_Space complement the query syntax is built on (no scalar escapes in native
classes; property classes absent from the notation and rejected inside negated classes where they exist — a version
bound, since later core revisions added them), and its combined concise re-authoring enumerates the set natively.
JSON's single raw `STRING` rule closed the same way: it needed scalar escapes to bound the C0 control range inside a
class (`\x00`–`\x1F`) and a counted repeat to state *exactly* four hex digits after `\u`, and both are native at the
core revision this collection pins, so that description too carries no raw-regex rule and declares no
`lexer-source.raw-regex` capability (its README records which core revisions closed which gap, and the corpus pins both
sides of each boundary). Lua's single raw `STRING` rule closed the same way and on the same two constructs: its `\z` run
names the vertical-tab and form-feed scalars with `\v` and `\f`, and its escape bodies state their cardinality as
`DIGIT{1,3}` (`\ddd`) and `HEXDIGIT{2}` (`\xHH`). C#'s nine raw rules — the programmatic identifiers, the three literal
rules, the two comment rules, `WHITESPACE`, and the two numeral rules — closed with their own combined concise
adoption, and they were *re-measured* rather than trusted to their authoring-time gap table: the Unicode identifier
categories (`\p{L}`, `\p{Nl}`, `\p{Nd}`, `\p{Pc}`, `\p{Mn}`, `\p{Mc}`, `\p{Cf}`), the trivia code points
(`\u{85}`, `\u{2028}`, `\u{2029}`), the `\p{Zs}` whitespace class and the escape-body counts (`{1,4}`, `{4}`, `{8}`)
are all native at the core this collection pins, and the adoption's token evidence is byte-identical to the retired
raw pair's baseline at both verified core revisions. The collection's raw-rule census is therefore **zero** and
`lexer-source.raw-regex` is declared nowhere in it ([`docs/concise-authoring-requirements.md`](docs/concise-authoring-requirements.md)
keeps the pre-migration census as history). The whole-language migration that the concise form demanded is complete:
every shipped description is one combined concise source.

[`consumers/lua-long-bracket/`](consumers/lua-long-bracket/README.md) turns that recorded gap into evidence about the
boundary: with the delimiter count held in host state and the closer question still answered by the pinned generated
scanner, the long-bracket inputs the description rejects parse through the real ELR(1) parser with exact global spans
(`cargo test` → `12 passed; 0 failed`). Its README lists what this measured about the public acquisition API — including
where the API does not yet express what a *streaming* consumer needs, which is reported rather than worked around.

## Capability matrix

[`docs/capability-matrix.md`](docs/capability-matrix.md) is a generated language-vs-capability matrix over the four
descriptions above. It is a view, not a second source of truth: it is rendered from the capability vocabulary
([`docs/capability-vocabulary.json`](docs/capability-vocabulary.json), which states each capability as an observable
requirement rather than a demanded implementation) and from each description's `capability_evidence` array — the
measured facts, each scoped to the version/profile it was measured against and resolved to an exact corpus, coverage-gap
or resource-policy case. `scripts/validate_collection.py` re-renders the matrix and fails on any difference, so it
cannot drift silently from its evidence.

Cells carry the distinctions this collection must not flatten: implemented and exercised; observed gap (valid source
input the profile rejects, with a pinned witness); declared limitation (a documented divergence, such as the C#
`>>`-adjacency over-acceptance, that is neither an under-acceptance gap nor clean support); unmeasured omission
(declared out of scope without a witness); not-applicable with a reason; or unknown (no entry recorded). A grammar
conflict is never reported as a scanner insufficiency, nor a scanner insufficiency as a construction-budget refusal,
and stateful acquisition, virtual-token acquisition, parser-selected lexical goals, preprocessing,
semantic validation, resource policy and source fidelity stay separate claims. The matrix records what is *measured*
for the current profiles; the capability requirements of planned profiles are planning in
[`docs/collection-policy.md`](docs/collection-policy.md), not yet evidence.

## Roadmap

[`docs/roadmap.md`](docs/roadmap.md) records the planned direction: language/profile priorities and pair
(host→guest composition) workloads as a complementary dimension. It is planning, not evidence and not a promise
of implementation order — profiles progress independently. The measured capabilities of the current descriptions
are the capability matrix above; the capability requirements of planned profiles are in
[`docs/collection-policy.md`](docs/collection-policy.md).

## License

Original material is dual-licensed under MIT OR Apache-2.0 (see `LICENSE-MIT`, `LICENSE-APACHE`, `NOTICE`).
Third-party derived material carries its own notices in the provenance metadata of the description that uses it.
