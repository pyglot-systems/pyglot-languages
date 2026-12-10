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
verification against the pinned Pyglot revision runs in CI; the pinned revision lives in the canonical dependency
declaration only and is not duplicated into prose.

## Checks

Static validation of the whole collection, then recognition evidence from the pinned runner:

```sh
python3 scripts/validate_collection.py
pyglot-lab corpus languages/<language>/corpus.json
pyglot-lab corpus languages/<language>/coverage-gaps.json   # descriptions that declare unsupported constructs
python3 scripts/check_json_oracle.py
python3 scripts/check_lua_oracle.py
```

Consumer crates are verified separately, because they need a Rust toolchain rather than the pinned runner:

```sh
cargo test --manifest-path consumers/lua-long-bracket/Cargo.toml
```

Their tests are acquisition evidence for a declared coverage gap, not additional conformance cases: see
`docs/collection-policy.md` ("Consumers") for what may and may not live under `consumers/`.

`scripts/validate_collection.py` deterministically validates metadata schema conformance, corpus presence,
provenance fields, duplicate-description checks and corpus hygiene; failing validation blocks integration.
`pyglot-lab` is the runner that consumes a description through the real scanner and parser; build it from the
revision declared in `tools/pyglot-pin.json`, the canonical pin declaration, which is the only place that revision
is written down. `scripts/check_json_oracle.py` and `scripts/check_lua_oracle.py` are the oracle differentials: every
host disagreement must be a named documented divergence, and a documented divergence that stops reproducing fails the
run — divergences are asserted, never ignored.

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
