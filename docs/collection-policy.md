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

`language`, `version_or_profile`, `subset_status` (`full | profile | subset` with a one-line scope statement),
`covered_constructs`, `known_unsupported`, `provenance` (specification edition(s), external materials and licenses),
`license`, `test_corpus` (paths + invalid-case failure categories), `independent_comparison` (oracle and method, or
an explicit `none-yet` with the reason), `status` (`experimental | usable | maintained`), `consumers` (known users
of this exact description).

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

## Migration record

(Records each migration: source owner, target directory, corpus evidence, disposition of the former copy.)
