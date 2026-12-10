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
existing tooling, published conformance suites) rather than against the description itself. Compatibility
verification against the pinned Pyglot revision is the command set under *Checks*, run locally against the revision
declared in `tools/pyglot-pin.json`. **No continuous-integration configuration exists in this repository**, so nothing
runs these checks automatically: whoever changes a description runs them, and a change is unverified until it has. The
pinned revision lives in the canonical dependency declaration only and is not duplicated into prose.

## Checks

All verification in this repository is local. Static validation of the whole collection, then recognition evidence
from the pinned runner (build `pyglot-lab` from the pinned revision and put it on `PATH`):

```sh
python3 scripts/validate_collection.py
pyglot-lab corpus languages/<language>/corpus.json
pyglot-lab corpus languages/<language>/coverage-gaps.json   # descriptions that declare unsupported constructs
python3 scripts/check_json_oracle.py
python3 scripts/check_lua_oracle.py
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
- `check_json_oracle.py`, `check_lua_oracle.py` — the oracle differentials over the same fixtures, including the
  standing assertion that the reference implementation still accepts every declared gap fixture.

Consumer crates are verified separately: they need a Rust toolchain rather than the pinned runner, and they are
standalone packages — a repository made up of independent packages contributes nothing to a workspace-wide test run,
so a root `cargo test` covers none of them and each manifest has to be named:

```sh
cargo test --manifest-path consumers/lua-long-bracket/Cargo.toml
```

Their tests are acquisition evidence for a declared coverage gap, not additional conformance cases: see
`docs/collection-policy.md` ("Consumers") for what may and may not live under `consumers/`.

Failing validation blocks integration. The differential rule the scripts enforce is strict on purpose: every host
disagreement must be a named documented divergence, and a documented divergence that stops reproducing fails the
run — divergences are asserted, never ignored.

None of the commands above is automated, and that is a property of the repository rather than an oversight to work
around: with no CI configuration present, verification happens when a person runs it. A green validator alone is not
completion, because it never parses anything — the corpus run, the gap-manifest run and the differential are separate
claims, and a description's README states which of them its current state satisfies.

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
canonical declarations; public material contains no internal coordination references.
