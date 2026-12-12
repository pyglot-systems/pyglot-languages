# Collection policy

## Purpose and boundary

This collection owns reusable, general-purpose Pyglot language descriptions and, later, reusable description modules
(importable fragments such as common number literals). It exists so applications, examples, editors and tools consume
one canonical description per language/version/profile instead of drifting private copies.

Descriptions that stay with their current owners and are never migrated here:

- application subsets tied to a transformation or tool (e.g. the C# target-typed-new modernizer subset in
  pyglot-examples — the reusable general C# description lives here, the modernizer keeps its working subset);
- tutorial and teaching grammars, including simplified variants kept for presentation;
- algorithmic fixtures, conflict witnesses and minimality corpora used by parser research;
- research-specific or experimental descriptions that exist to test a construction property.

## Classification before migration

A candidate is reusable only if all of the following hold: it targets a real language (or a clearly named standard
profile/subset of one); its constructs are documented with covered/unsupported status; it has (or immediately gets)
valid and invalid corpora; independent-oracle comparison is meaningful for it; and at least one consumer outside the
grammar's origin needs it. Otherwise it remains an application, tutorial or research artifact where it is.

## Metadata schema (per description)

`language.json`, validated by `scripts/validate_collection.py`. Required: `schema_version` (1), `id` (matches the
directory name and is a lowercase slug), `language`, `language_version`, `profile`, `default` (whether this profile is
the intentional default selection of that language in this collection), `subset_status`
(`full | full-for-profile | subset`), `subset_scope` (the scope in one paragraph), `status`
(`experimental | candidate | usable | maintained`), `entry.grammar` and `entry.lexer` (paths, resolved inside the
directory), `corpus`, `coverage` (the description's own README), `covered_constructs`, `known_unsupported`,
`provenance` (`origin`, `fixture_seeds`, `spec_references`, `third_party`, and an oracle note wherever an oracle
decides more than recognition), `license` (SPDX expression; both license texts ship at the root),
`test_corpus`, `independent_comparison`, `consumers`.

`candidate` is the rung between `experimental` and `usable`: content complete with corpus and independent comparison,
but not yet consumed outside this repository. `maintained` claims external consumption and the validator refuses it
while `consumers.known` is empty.

`test_corpus` names the conformance manifest and declares its case counts, the invalid-case failure categories it
uses, and the categories it excludes. `internal` and `parse_conflict` must stay excluded: an infrastructure error, a
budget exhaustion or a grammar-generation conflict is never a legitimate rejection of a source-language input.

`coverage_gaps` is optional and present only when the description declares part of its language out of scope. It names
a second runner `manifest` (never `corpus.json`), the `fixture_directory` those cases live in, and a `note` stating why
they are gaps rather than invalid inputs. The validator enforces the separation: a gap case asserts `accepted: false`
with a pinned failure category and byte span, its fixture lives in that directory, is not shared with the conformance
corpus, and the case set covers that directory exactly. The oracle differential additionally requires the reference
implementation to *accept* every gap fixture, because a fixture the reference rejects is an invalid input and does not
belong here.

`required_capabilities` names a lexical capability the description depends on (for example
`lexer-source.raw-regex`) so a consumer can tell "this profile cannot express it" from "this profile did not try", and
the validator cross-checks the declaration against the raw regexes actually present in the lexer.

## Consumption and overrides

External consumption is reproducible by path: vendor or checkout, then point tools at
`languages/<language>/`. Development-time local overrides select a working copy of a description by path override
without editing consumer defaults. Cross-repository relative paths (sibling-directory assumptions) are rejected;
resolution goes through explicit paths or the eventual CLI language-source resolution, which layers explicit
command-line selection over project configuration, user configuration and the installed official collection.

Directory naming: one directory per language (`languages/json/`), or per language plus version/profile when a
language has more than one tracked profile (`languages/lua-5.4-expanded/`). A language directory is
*content-self-contained*: the corpus manifest resolves the grammar, lexer and every fixture relative to its own
directory, with no parent traversal, so a single directory can be vendored without breaking its tests.

## Consumers

`consumers/<name>/` holds small Rust crates that consume a description through the **public core API** to demonstrate
recognition of something the description itself cannot carry. The category exists because that evidence has to live
somewhere: it belongs neither in a language directory (it is not part of a description) nor in the core (it is not
general-purpose). The current member is `consumers/lua-long-bracket`, which acquires long-bracket tokens for
`languages/lua-5.4-expanded`.

A consumer is a **demonstration with tests**, and the boundary is the point of it:

* no lexer modes, no language semantics, no core hooks, no second scanner abstraction, and no bounded approximation of
  a construct the description declares out of scope;
* it depends on the core by the git revision declared in `tools/pyglot-pin.json`, which `validate_collection.py`
  compares against the crate's own dependency declaration so the pin stays declared in exactly one place; a generated
  `Cargo.lock` is ignored, never tracked;
* it carries a `README.md` stating what it establishes, the acquire/commit boundary its code encodes, and what the
  exercise measured about the public API. Where an experiment shows the public API cannot express something, the answer
  is that written contract requirement — reported to the component owner, not worked around inside the core or patched
  with a language-specific hook;
* it must not be the only evidence for a language claim: the description's corpus and oracle differential stay
  authoritative for what the language is, and a consumer only shows how a host can consume a declared gap.

Verification runs separately from the runner evidence because it needs a Rust toolchain instead of the pinned binary:
`cargo test --manifest-path consumers/lua-long-bracket/Cargo.toml` from the repository root (see `AGENTS.md`).

## Migration record

(Records each migration: source owner, target directory, corpus evidence, disposition of the former copy.)

| Description | Source owner | Target | Corpus evidence | Disposition of the former copy |
|---|---|---|---|---|
| `json` (RFC 8259 / ECMA-404 2nd edition syntax) | `pyglot-examples` `crates/pyglot-lab/grammars/json.*` | `languages/json/` | 41 cases (17 valid, 24 invalid with pinned category and byte span) through the pinned runner; `scripts/check_json_oracle.py` against Python `json` (`strict=True` plus a `parse_constant` hook that refuses the non-standard constants) and `jq`, 82 comparisons with 12 named host divergences | Origin copy stays where it is until a published snapshot of this collection exists for it to be repointed at; publication is maintainer-owned, so the repoint is pending, not skipped |
| `lua-5.4-expanded` (Lua 5.4 expanded syntax profile) | `pyglot-examples` `crates/pyglot-lab/grammars/lua54-expanded.{pyglot,lex}` | `languages/lua-5.4-expanded/` | 28 cases (17 valid, 11 invalid with pinned category and byte span) plus 7 declared-coverage-gap cases, through the pinned runner; `scripts/check_lua_oracle.py` against `luac5.4 -p`, 35 comparisons, 1 named divergence | Same gating. Three corrections are carried forward here and recorded in the description's manifest and README (call suffixes in the prefixexp chain, the LR(1) statement-prefix decision, local attributes), so the origin copy is *not* independently improved |
| `csharp` (C# 12 directive-free syntax profile) | `pyglot-examples` `experiments/csharp-1.x/{csharp1.pyglot,csharp1.lex}` | `languages/csharp/` | 51 cases (19 valid, 12 invalid with pinned category and byte span) plus 20 declared-coverage-gap cases through the pinned runner; the description's own `oracle/run-oracle.sh` against Microsoft.CodeAnalysis.CSharp 4.12.0 at `LanguageVersion.CSharp12` with a `LanguageVersion.Preview` control pass, 2 named divergences | Same gating. The origin experiment keeps its own record and its C# 1.0 oracle; six reconciliation corrections are carried here and recorded at the rules and in the README (`catch` parameter group, dropped duplicate `*=` terminal, added `??`/`??=`/`=>`/`..`, the measured digit-separator language, right shift composed in the grammar instead of scanned, and the oracle's version gating by pinned versus `Preview` set difference instead of a diagnostic-id list), so the origin copy is *not* independently improved |
| `pyglot-query` (Pyglot strict structural-query syntax) | the pyglot-query language contribution package (grammar, lexer, 35-case fixture set, executable reference model) | `languages/pyglot-query/` | 31 conformance cases (17 valid, 14 invalid with pinned category and byte span) plus 4 host-resource-boundary cases in a separate documented group, through the pinned runner; `scripts/check_pyglot_query_oracle.py` four-way differential (corpus expectation, pinned runner on the description, preserved Python reference model, core `compile_query` via the runner's `search --query` path), 0 disagreements; `--full` reproduces the contribution's 40,040-input seed-193 sweep with its recorded counts | The package is an external contribution artifact, not a repository origin copy. All of its executable content is preserved here — the grammar and lexer (rules unchanged; `EMPTY_CATEGORY` rewritten natively and verified token-equivalent), all 35 independently re-reviewed verdicts as the two manifests and fixtures, and the reference model as `oracle/query_reference_model.py` with its provenance — so nothing is lost when the package is archived. The four boundary cases are deliberately *not* conformance cases: the grammar accepts all four, and the host-policy rejections are asserted with their policy messages by the oracle script, never masquerading as grammar rejections |

Each origin is recorded in the description's `provenance.origin` together with the source revision. Where a
description diverges from its origin, the divergence and its reason are stated in the description itself: a migrated
description keeps improving here, and the one-canonical-copy rule means the origin copy is eventually consumed from
here rather than maintained in parallel.
