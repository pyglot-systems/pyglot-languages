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

Each language directory is self-contained by design: the corpus manifest resolves its grammar, lexer and fixtures
*inside its own directory*, so pointing a runner at `languages/json/corpus.json` is enough — nothing reaches outside
the directory, and copying or vendoring one language directory keeps it working:

```sh
pyglot-lab corpus /path/to/pyglot-languages/languages/json/corpus.json
pyglot-lab parse  /path/to/pyglot-languages/languages/json/grammar.pyglot \
                  --lexer /path/to/pyglot-languages/languages/json/lexer.lex \
                  --input /path/to/pyglot-languages/languages/json/fixtures/valid/object-basic.json
```

A development override is the same command against a working checkout of the collection instead of a vendored or
installed copy; the consumer's own configuration is not edited and the tested source identity is the checkout path.

## Repository layout

- `languages/<language>/` — one directory per language (e.g. `languages/json/`), containing the Pyglot grammar and
  lexer, the `language.json` manifest, the corpus manifest, the corpus fixtures and a coverage `README.md`. A versioned
  or profiled variant gets its own directory (e.g. `languages/lua-5.4-expanded/`). See `docs/collection-policy.md`.
- `docs/` — collection policy, metadata schema, classification and migration record.
- `scripts/` — collection validation and oracle-differential tooling (stdlib Python; no build step).

## Status

Initializing. The first languages are the useful descriptions already proven in the Pyglot repositories, migrated in
with their corpora; see `docs/collection-policy.md` for the classification rules that decide what belongs here.

## License

Original material is dual-licensed under MIT OR Apache-2.0 (see `LICENSE-MIT`, `LICENSE-APACHE`, `NOTICE`).
Third-party derived material carries its own notices in the provenance metadata of the description that uses it.
