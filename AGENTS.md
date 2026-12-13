# Pyglot Languages

This repository is the public canonical collection of reusable Pyglot language descriptions. Keep descriptions
general-purpose and reusable: intentionally restricted application subsets, tutorial grammars, algorithmic
fixtures, conflict witnesses and research-specific grammars belong to their current owners, not here. One canonical
reusable description per language, version or profile — never a second independently maintained copy elsewhere.

## Content requirements per description

Every language directory carries: the Pyglot description file(s); a metadata file declaring language, version or
profile, subset status, covered constructs, known-unsupported constructs and limitations; provenance (specification
editions consulted, upstream material and its license where applicable); a valid-source corpus and an invalid-source
corpus with the expected failure category per invalid case; and compatibility-test wiring. Provenance and licensing
are never omitted for externally derived material. Descriptions improve by gaining real coverage with corpora for the
added constructs; placeholder grammars without corpora are rejected in review.

## Correctness evidence

Recognition correctness is compared against at least one independent oracle where practical (reference parsers,
existing tooling, published conformance suites) rather than against the description itself. Compatibility verification
uses the revision declared in `tools/pyglot-pin.json`. GitHub Actions runs static validation, every corpus and declared-gap
manifest, the JSON and Lua oracle differentials, C# syntax-channel comparisons, and the standalone Lua consumer tests.
CI success is not a claim of full language completeness: oracle limitations and profile coverage gaps remain part of
each description. The pinned revision lives in the canonical dependency declaration only and is not duplicated into prose.

## Checks

GitHub Actions runs the complete supported set below on pushes and pull requests. Locally, build `pyglot-lab` from the
revision in `tools/pyglot-pin.json`, put it on `PATH`, and run:

```sh
python3 scripts/validate_collection.py
for manifest in languages/*/corpus.json languages/*/coverage-gaps.json; do
  test ! -f "$manifest" || pyglot-lab corpus "$manifest"
done
python3 scripts/check_json_oracle.py
python3 scripts/check_lua_oracle.py
python3 scripts/check_csharp_oracle.py --build-dir "${TMPDIR:-/tmp}/pyglot-csharp-oracle"
cargo test --manifest-path consumers/lua-long-bracket/Cargo.toml
```

What each command covers:

- `validate_collection.py` — static only, never invoking the parser: metadata schema conformance, corpus presence and
  hygiene, provenance and licence declarations, duplicate-description and path-containment checks, root-README
  discoverability, and that every consumer crate depends on the revision `tools/pyglot-pin.json` declares.
- `pyglot-lab corpus languages/<language>/corpus.json` — conformance: every valid fixture parses, and every invalid
  fixture fails with the pinned failure category and UTF-8 byte span.
- `pyglot-lab corpus languages/<language>/coverage-gaps.json` — the declared-gap claim: each fixture is valid in the
  language and must still be rejected here with its current category and span, so a gap cannot silently change shape,
  and one that closes turns the run red.
- `check_json_oracle.py`, `check_lua_oracle.py` — the strict differential assertions over existing fixtures, including
  named divergences and the Lua requirement that the oracle accepts each declared gap.
- `check_csharp_oracle.py` — checks each C# conformance and gap fixture against the driver's Roslyn `syntaxErrors`
  channel. It excludes version-gated and compilation diagnostics, which are not syntax evidence.
- Consumer crates are standalone packages, so each manifest is named explicitly; the CI test covers the existing Lua
  consumer. Its tests are acquisition evidence for a declared coverage gap, not extra conformance cases (see
  `docs/collection-policy.md`, "Consumers").

Failing validation blocks integration. The JSON and Lua differential rule is strict: every host disagreement must be a
named documented divergence, and a documented divergence that stops reproducing fails the run. A green validator alone
is not completion, because it never parses anything — corpus runs, gap-manifest runs, and oracle comparisons establish
different claims. CI runs each separately and a description's README states which claims its current state satisfies.

A description that declares part of its language out of scope puts those inputs in a second runner manifest
(`coverage-gaps.json`, fixtures under `fixtures/unsupported/`), never into the conformance corpus: "this profile
rejects it" and "this input is invalid in the language" are different claims. The differential asserts the reference
implementation still accepts every gap fixture, so a fixture cannot be parked as "unsupported" once it turns out to be
genuinely invalid input.

## Development and integration workflow

- Use `draft` as the development and integration branch; `main` is the accepted baseline.
- Prefer linear history and fast-forward integration; merges only to preserve meaningful history.
- Promotion from `draft` to `main` is a separate deliberate operation owned by the maintainer.
- Do not rewrite published history or bypass branch protection.

## Publication boundary

Agents never publish, by any mechanism, on any bookmark. Work ends at local reviewed commits; pushes and promotions
are the user's responsibility.

## Quality doctrine

Follow the shared Pyglot-systems quality doctrine: semantic commit subjects with informative bodies; tests are part
of a description's completion; documentation and discoverability are part of completion, extended in the existing
owning document rather than duplicated; generated outputs are never tracked; dependency pins live in their
canonical declarations; public material contains no internal coordination references. Architectural improvement
belongs at the actual semantic owner (in `pyglot`, where the compiler and interfaces live): a description gap is
closed by improving the owning language or the core interface, not by wrapper compensation in consumers.
Independent verification machinery — oracles, differential pairs, reference paths — is evidence, not duplication;
never make a checker depend on what it verifies.

Continuity across compaction and replacement: context compaction, worker retirement, session
replacement and archiving of supplied material do not cancel outstanding accepted work, and an
archived package is transport, never evidence that its requested functionality shipped. Outstanding
accepted work stays discoverable through the durable task/roadmap mechanism with its design path,
dependencies, evidence and completion criterion; after any context loss, recover from that state,
live worker/workspace state and the actual integrated revisions, and reread the relevant original
design sections and executable evidence before new dispatch or completion decisions. Green tests,
a documentation commit, a worker report or an archive alone do not close a milestone — the language
roadmap gate stays binding. Canonical rule: the assistant-context delegation and live-steering
operations doc, "Continuity across compaction and replacement".

- Prefer durable queued contributions consumed at integration checkpoints;
  interrupt running work only for consequential current divergence, risk or
  a concrete blocker.
## Research integrity and disclosure

Canonical rule: the shared evidence-and-experiment doctrine, "Auditability of
substantive technical claims" and "Disclosure is separate from correctness".
Locally enforceable:

- Label definitions, established results, own derivations (with open proof
  obligations), conjectures, design hypotheses, source observations and
  executed evidence as such in descriptions, docs, commit bodies and
  figures; carry notation, assumptions, scope and open obligations across
  handoffs and compaction; before treating a model result as a correctness
  invariant of a described language, demonstrate native correspondence;
  correct overstrong inherited claims at the canonical owner — inherited
  contributions are not exempt.
- New research mechanisms and their revealing assets belong to the authorized
  nonpublic research owner until explicit maintainer publication
  authorization; proven does not mean approved, and pushing a public draft is
  not publication authorization. Language descriptions, conformance evidence
  and examples may cover already-authorized behavior only.
- Prefer durable queued contributions consumed at integration checkpoints;
  interrupt running work only for consequential current divergence, risk or
  a concrete blocker.

## Figures

Figures belong here only when they illustrate a described language or its conformance evidence:
editable Typst sources next to the language's documentation, registered with the rendering
scripts, and never committed as generated renderings (SVG, PNG, PDF). Research and architecture
diagrams — candidate machinery, unpublished candidate figures — belong to the private research
repository, are not mirrored here, and public material references no private repository paths.

### API composition policy

Compose Pyglot's supported semantic primitives; prefer the native frontend and reusable high-level helpers when they fit, but do not replicate generation, acquisition, artifact validation or structural semantics in applications. Repeated workarounds indicate a core API gap to correct at its owner. Keep genuine independent conformance oracles independent. Maintain runnable examples against explicit compatible revisions, and route application/language-specific policy to this repository rather than core. Prefer deep modules and meaningful capability boundaries over maximal decomposition; composability does not require public internals or speculative extensibility.