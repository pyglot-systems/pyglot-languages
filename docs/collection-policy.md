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

## Language selection

Languages and profiles are chosen and maintained along two axes, and neither axis alone is a sufficient
criterion:

* **practical usefulness** — actual users, tooling, parsing, querying and transformation. At least one consumer
  outside the grammar's origin must need the description; this is the same gate `Classification before migration`
  below applies to a candidate.
* **technical discrimination** — a workload that exposes distinct language-engine requirements, correctness
  limitations or performance characteristics, so the description separates construction strategies instead of
  restating syntax the collection already covers.

Neither popularity nor difficulty on its own selects a language: a widely used language that only re-states
covered syntax adds little, and a hard one with no consumer and nothing to discriminate is research material,
not collection material. A small coherent profile with real consumers and independent syntax evidence is
preferable to many shallow descriptions. Profiles progress independently and a roadmap is not a promise of
implementation order: `docs/roadmap.md` records the priorities and pair workloads as planning, and the
capability requirements of profiles not yet in the collection live in `## Capability matrix` below, visibly
separate from measured evidence.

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
(`experimental | candidate | usable | maintained`), `entry` — exactly one combined
`language` source path, or a split `grammar` + `lexer` pair (paths, resolved inside the
directory; the same one-form rule the corpus runner enforces) —
`corpus`, `coverage` (the description's own README), `covered_constructs`, `known_unsupported`,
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

`capability_evidence` is optional and records *measured* facts about a description against the shared capability
vocabulary. Each entry names a vocabulary capability `id`, the `construct` the fact is about, a `status` from the cell
vocabulary below, the `evidence` that resolves it, and the `scope` (version/profile) it was measured against; a
`note` carries the reasoning. Evidence is either `<manifest>#<case>` — an exact case id in the description's
`corpus.json`, `coverage-gaps.json` or `resource-policy.json`, which the validator confirms exists — or a bare
relative path inside the description directory (`README.md`, `language.json`). No evidence means the cell is unknown,
not implemented, and a `not-applicable` cell must state its reason. The vocabulary (`docs/capability-vocabulary.json`)
is the single authority for capability ids and for stating each capability as an observable requirement rather than a
demanded implementation. It deliberately keeps `lexer-source.raw-regex` out of the matrix: that declaration stays
solely in `required_capabilities`, where the validator cross-checks it against the lexer, so the matrix never becomes
a second metadata authority for it.

## Capability matrix

`docs/capability-matrix.md` is a generated language-vs-capability matrix. It is a *view* over two evidence sources —
the capability vocabulary and each description's `capability_evidence` — rendered by
`scripts/generate_capability_matrix.py`. `scripts/validate_collection.py` re-renders it and fails if the committed
file differs, so the matrix cannot drift silently from its evidence. It records what is **measured** for the profiles
that exist in the collection today; it is not a claim of full language support, and a profile absent from it is not
asserted to lack the capability. Generated artifacts are normally never tracked; this matrix is a deliberate, narrow
exception: it is rendered deterministically from its two evidence sources, `scripts/validate_collection.py` fails on
any difference from a fresh render, and it is a human-reviewed view of recorded evidence rather than a build output,
so tracking it keeps the matrix auditable without letting it drift silently.

A cell carries the facts recorded for one (capability, profile) pair, and a pair may carry several (for example a
generated-path gap plus a separate host-acquisition demonstration). The cell statuses keep these distinctions rather
than flattening them to a check mark:

* **implemented** — the current profile implements and exercises the capability; the evidence is a resolvable case.
* **observed-gap** — the profile rejects valid source input (under-acceptance) and a pinned witness exists: a gap case
  with a pinned failure category and byte span, which the oracle differential requires the reference to keep accepting.
* **declared-limitation** — a documented divergence that is neither under-acceptance nor clean support, such as C#'s
  `>>`-adjacency over-acceptance (the description accepts `x > > 2` that the reference rejects) or a structural
  non-equivalence. This preserves the direction the collection already separates: `coverage_gaps` are inputs the
  profile *rejects*, documented divergences are inputs it *accepts or reads differently than the reference*.
* **unmeasured-omission** — declared out of scope but carries no witness fixture.
* **not-applicable** — the capability does not apply to this language/profile, with a reason recorded (a recognition-only
  profile, for instance, has no semantic validation to measure).
* **unknown (`—`)** — no `capability_evidence` entry is recorded: not assessed, or not selected as a discriminator for
  this profile. Unknown is the absence of an entry, never a status an entry carries.

The vocabulary's categories keep the claims that must not be conflated separate: lexical notation, stateful
acquisition, virtual-token acquisition, parser-selected lexical goals, grammar conflict,
preprocessing, semantic validation, resource policy and source fidelity are different claims. A grammar conflict is
never reported as a scanner insufficiency, nor a scanner insufficiency as a construction-budget refusal.

**Scoping.** Every measured claim is scoped by the version/profile named in its evidence entry and by the runner/core
revision in `tools/pyglot-pin.json` (the canonical declaration; revisions are not restated in the matrix). A declared
omission is not an architectural blocker: it states what a profile does not cover, not that the language cannot be
covered. Capabilities are named as observable requirements ("long-bracket delimiters need remembered state"), never as
demanded implementations ("use a lexer VM"). Stable capability ids exist only for recurring concepts; a one-off
observation stays in the description that found it.

**Planned profiles.** A profile that is not yet in the collection has no manifest and no evidence, so it does not
appear in the matrix; its capability requirements are *planning*, recorded here separately from measured evidence, and
the order of work is owned by the roadmap. The near-term planning set and the capability each exercises as its
discriminator:

| Planned profile | Discriminating capability (planning, not evidence) |
|---|---|
| Typst | `acquisition.nested-mode` and `acquisition.virtual-tokens`: markup ↔ code ↔ math transitions where an embedded expression ends implicitly and the closer restores the enclosing context, plus line-sensitive syntax and raw text |
| Go | `acquisition.virtual-tokens`: automatic semicolon insertion — a virtual-token policy distinct from Python's layout but sharing its contract |
| Python | `acquisition.virtual-tokens` (INDENT/DEDENT layout) and `acquisition.nested-mode` (interpolated strings with nested restoration; escape decoding changes byte coordinates) |
| Rust | `acquisition.delimiter-parameter`: raw-string hashes are remembered state, bounded below 256 so a finite-state expansion is theoretically possible; plus parser-selected lexical goals in macros |
| JavaScript | `lexical-goal.parser-split` and `acquisition.nested-mode`: parser-selected lexical goals (division versus regular-expression literal, template literals, tagged-template holes as parameters) |
| TOML | a low-complexity parallel consumer for the acquisition interface alongside the existing descriptions |

Further languages (SQL as one pinned dialect with a syntax-only oracle; Markdown, XML, YAML, Bash, C and HTML staged
with explicit profile boundaries) are planned but not yet scheduled; new infrastructure is never a prerequisite for
them. Closing the observed gaps already recorded for JSON, Lua and C# is preferred over replacing those descriptions.

## Consumption and overrides

External consumption is reproducible by path: vendor or checkout, then point tools at
`languages/<language>/`. Development-time local overrides select a working copy of a description by path override
without editing consumer defaults. Cross-repository relative paths (sibling-directory assumptions) are rejected;
resolution goes through explicit paths or the eventual CLI language-source resolution, which layers explicit
command-line selection over project configuration, user configuration and the installed official collection.

Directory naming: one directory per language (`languages/json/`), or per language plus version/profile when a
language has more than one tracked profile (`languages/lua-5.4-expanded/`). A language directory is
*content-self-contained*: the corpus manifest resolves its description — one combined
`language` source or a `grammar` + `lexer` pair — and every fixture relative to its own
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

## Acquisition design implications

What the descriptions in this collection — and the consumers that demonstrate their boundaries — require of a
host-side acquisition layer. These are language-side requirements stated as observable contracts, not an acquisition
implementation model: they say what must be expressible, not how a host should build it. A description that declares a
construct out of scope is stating what the recognition layer cannot carry on its own, not claiming the language cannot
be acquired.

Acquisition is four operations, and a design that conflates them will not express these languages:

1. **Choose finite lexical participation or goal.** The host decides, for a source position, which finite set of
   lexical rules or which lexical goal is active — whether a `/` begins a regular-expression literal or is division, or
   whether a `#` opens code inside Typst markup.
2. **Acquire a lexeme using state.** The host consumes the next lexeme while carrying remembered state — a delimiter
   count, a nesting depth, a mode — which is what long brackets, raw strings, interpolated strings and nested comments
   need.
3. **Emit a virtual token at a source anchor without moving the byte cursor.** Some languages require tokens with no
   source bytes of their own: Python's INDENT/DEDENT, Go's automatic semicolons, Typst's implicit end of an embedded
   expression. A virtual token is anchored at a position, not consumed from it.
4. **Make a parser-dependent choice and commit transactionally.** Whether a construct is recognised can depend on
   parser state; the choice and any state it commits (mode, delimiter count, token queue) must be transactional, so a
   rejected or backtracked attempt leaves no trace.

The contracts that follow from these operations:

* A contextual scanner that handles explicit participation is necessary but **not proof of parser integration**: the
  parser-selected goal (operations 1 and 4) is a separate claim from a scanner that recognises a context.
* A generic acquisition interface must preserve **source spans**, distinguish **typed EOF from failure**, and expose
  **exact snapshot state**, so a consumer can save, restore and reason about acquisition without language-specific hooks.
* A **speculative peek or probe must not commit** mode, delimiter count, token queue or observer effects; probing ahead
  is how a parser looks without changing what has been accepted.
* A **commit advances bytes or consumes one pending virtual event**, under a finite progress policy, so acquisition
  cannot stall or loop on a zero-width event.
* **Zero-width virtual tokens must not be expressed as nullable lexical regexes**: an optional regex that matches the
  empty string is not the same as a token anchored at a position, and conflating them breaks span and progress
  reasoning.
* **Caching and reuse are valid only when the relevant state is equal** — including lexical mode/goal and any pending
  virtual events. A byte offset alone is not state identity: the same offset under a different mode or pending event
  acquires a different lexeme.
* Prefer **concrete shared consumers** — the Lua long-bracket consumer today, Go, Python and Typst acquisition as they
  land — over a **universal lexer VM**: a demonstrated boundary is better evidence than a speculative general
  mechanism, and new infrastructure is never a prerequisite for a description.

**Prove counterexamples before claiming impossibility.** Negative knowledge here is easy to overstate, so each claim is
stated as measured or bounded rather than assumed:

* Rust raw-string hashes are bounded below 256, so a finite-state expansion of raw-string acquisition is *theoretically
  possible*; "unbounded" is not a valid reason to rule it out.
* Lua long-bracket opener counts are unbounded in the language model (any run of `=` opens a level), so no fixed finite
  expansion covers all of them; that is a real language property, not a tooling limit.
* A remembered **quote count is not a nested-comment depth**: C# raw strings remember a quote count and Lua comments
  remember an equals count, and neither is a counter of nested open/close pairs. Conflating them predicts the wrong
  closer.
* Python's INDENT/DEDENT and Go's semicolon insertion are **different policies sharing one virtual-token contract**:
  both emit position-anchored tokens with no source bytes, but the rules that place them differ, so a contract that fits
  one does not automatically fit the other.
* C's typedef-name classification and C#'s contextual keywords are **not ordinary keyword dominance**: in neither case
  does a word become reserved everywhere it appears; the decision is contextual, which is exactly what a scanner's fixed
  precedence cannot express.
* HTML's tree construction is **not CFG acceptance**: a document can be well-formed as a tree while no context-free
  grammar accepts the same bytes, so an HTML profile must state its boundary as tree construction, not claim a CFG.

## Migration record

(Records each migration: source owner, target directory, corpus evidence, disposition of the former copy.)

| Description | Source owner | Target | Corpus evidence | Disposition of the former copy |
|---|---|---|---|---|
| `json` (RFC 8259 / ECMA-404 2nd edition syntax) | `pyglot-examples` `crates/pyglot-lab/grammars/json.*` | `languages/json/` | 41 cases (17 valid, 24 invalid with pinned category and byte span) through the pinned runner; `scripts/check_json_oracle.py` against Python `json` (`strict=True` plus a `parse_constant` hook that refuses the non-standard constants) and `jq`, 82 comparisons with 12 named host divergences. Migrated to the one combined concise source `language.pyglot` and re-verified on the combined-support runner revision recorded in the description's provenance: 41/41 (rc 0), token evidence byte-equal to the retired split pair under the declared identity mapping (404 token observations, 808 terminal/rule fields, 41 scanner stop records), plus a 57-input escape/control/number/trivia boundary battery that is field-equal between the two spellings and agrees with the Python oracle on all 57 verdicts | Origin copy stays where it is until a published snapshot of this collection exists for it to be repointed at; publication is maintainer-owned, so the repoint is pending, not skipped. The in-repo split pair (`grammar.pyglot` + `lexer.lex`) was retired in the same change that adopted the combined file, with its semantic commentary merged into the combined source's comments |
| `lua-5.4-expanded` (Lua 5.4 expanded syntax profile) | `pyglot-examples` `crates/pyglot-lab/grammars/lua54-expanded.{pyglot,lex}` | `languages/lua-5.4-expanded/` | 28 cases (17 valid, 11 invalid with pinned category and byte span) plus 7 declared-coverage-gap cases, through the pinned runner; `scripts/check_lua_oracle.py` against `luac5.4 -p`, 35 comparisons, 1 named divergence. Migrated to the one combined concise source `language.pyglot` and re-verified both at the core revision pinned in `tools/pyglot-pin.json` and at the revision the combined-support runner resolves: 28/28 and 7/7 (rc 0) on both spellings with byte-identical stdout, token evidence *byte-identical* to the retired split pair (the declared mapping is identity on all 58 terminal identities and all 60 lexer rule names; 1282 + 134 token observations, 35 scanner stop records), plus an 81-input escape/cardinality/trivia boundary battery that is field-equal between the two spellings and agrees with `luac5.4 -p` on all 81 verdicts | Same gating. Three corrections are carried forward here and recorded in the description's manifest and README (call suffixes in the prefixexp chain, the LR(1) statement-prefix decision, local attributes), so the origin copy is *not* independently improved. The in-repo split pair (`grammar.pyglot` + `lexer.lex`) was retired in the same change that adopted the combined file, with its semantic commentary merged into the combined source's comments, and the in-repo consumer `consumers/lua-long-bracket` was repointed to the combined source in that change (12 tests) |
| `csharp` (C# 12 directive-free syntax profile) | `pyglot-examples` `experiments/csharp-1.x/{csharp1.pyglot,csharp1.lex}` | `languages/csharp/` | 51 cases (19 valid, 12 invalid with pinned category and byte span) plus 20 declared-coverage-gap cases through the pinned runner; the description's own `oracle/run-oracle.sh` against Microsoft.CodeAnalysis.CSharp 4.12.0 at `LanguageVersion.CSharp12` with a `LanguageVersion.Preview` control pass, 2 named divergences. Migrated to the one combined concise source `language.pyglot` and re-verified at both verified core revisions (the pinned one and the one the runner's `Cargo.lock` resolves): 31/31 and 20/20 (rc 0) on both spellings with byte-identical stdout, token evidence *byte-identical* to the retired split pair (the declared mapping is identity on every terminal identity and every authored rule name; 1503 + 505 token observations, 51 scanner stop records); the profile's nine raw rules were re-measured at the pinned core and spelled natively, dropping the collection's raw-rule census to zero, and the Roslyn syntax-channel differential is unchanged (51 fixtures, 0 failures, report byte-identical to the parent revision's) | Same gating. The origin experiment keeps its own record and its C# 1.0 oracle; six reconciliation corrections are carried here and recorded at the rules and in the README (`catch` parameter group, dropped duplicate `*=` terminal, added `??`/`??=`/`=>`/`..`, the measured digit-separator language, right shift composed in the grammar instead of scanned, and the oracle's version gating by pinned versus `Preview` set difference instead of a diagnostic-id list), so the origin copy is *not* independently improved. The in-repo split pair (`grammar.pyglot` + `lexer.lex`) was retired in the same change that adopted the combined file, with its semantic commentary merged into the combined source's comments |
| `pyglot-query` (Pyglot strict structural-query syntax) | the pyglot-query language contribution package (grammar, lexer, 35-case fixture set, executable reference model) | `languages/pyglot-query/` | 31 conformance cases (17 valid, 14 invalid with pinned category and byte span) plus 4 host-resource-boundary cases in a separate documented group, through the combined-support runner revision recorded in the description's provenance; `scripts/check_pyglot_query_oracle.py` four-way differential (corpus expectation, runner on the description, preserved Python reference model, core `compile_query` via the runner's `search --query` path), 0 disagreements; `--full` reproduces the contribution's 40,040-input seed-193 sweep with its recorded counts | The package is an external contribution artifact, not a repository origin copy. All of its executable content is preserved here — the description (the package's grammar and lexer, migrated to the one combined concise source `language.pyglot` with recognition rules unchanged; `EMPTY_CATEGORY` rewritten natively and verified token-equivalent), all 35 independently re-reviewed verdicts as the two manifests and fixtures, and the reference model as `oracle/query_reference_model.py` with its provenance — so nothing is lost when the package is archived. The four boundary cases are deliberately *not* conformance cases: the grammar accepts all four, and the host-policy rejections are asserted with their policy messages by the oracle script, never masquerading as grammar rejections |

Each origin is recorded in the description's `provenance.origin` together with the source revision. Where a
description diverges from its origin, the divergence and its reason are stated in the description itself: a migrated
description keeps improving here, and the one-canonical-copy rule means the origin copy is eventually consumed from
here rather than maintained in parallel.
