# Concise authoring surface: migration requirements witness

Status: **requirements witness**, not a design document and not a tracking framework. It records what the
[roadmap's migration mandate](roadmap.md#migration-of-existing-profiles) imposes on a future *concise authoring
form* before the existing four descriptions (JSON, Lua, C#, Pyglot query language) can be migrated to it. The
**syntax design belongs to the Pyglot core repository**; this document states requirements only and proposes no
grammar or lexical syntax. The migration this witness gated is **complete** (2026-12-13): all four descriptions are
combined concise sources and the collection's raw-rule census is zero, so this document stands as the acceptance-spec
snapshot of what the concise form had to cover and the record of which gaps actually blocked — the M2 status note
below tracks what closed.

Counts and examples are a snapshot taken at the migration base revision `e2440de9` over
`languages/*/grammar.pyglot` and `languages/*/lexer.lex`, comment lines excluded. They are an inventory, not a
live metric: a proxy count is not evidence that a concise form is correct, only that it must cover this surface.

## Why this witness exists

All four descriptions are already authored in native Pyglot notation (`grammar.pyglot` + `lexer.lex`); there is
no JSON-encoded grammar to translate. The pending migration is therefore a *spelling* migration from the current
native form to a more concise native form, whose acceptance rule (roadmap, *Migration of existing profiles*) is
exact accepting-rule-set equivalence by rule identity plus token/span/role parity. The census below is the
acceptance spec: every construct a description actually uses is a construct the concise form must be able to
express, and the gap section is the part of that surface the pinned core did not *then* back natively — the M2
status note records what closed.

## Construct census (the surface any concise form must express)

Measured per directory at the base revision. Grammar columns count occurrences in `grammar.pyglot`; lexer columns
count occurrences in `lexer.lex`.

| Directory | axiom | terminal | grammar rules | `|` | `?` | `*` | `+` | `( )` | grammar literals | role annot. |
|---|---|---|---|---|---|---|---|---|---|---|
| csharp            | 1 | 130 | 127 | 123 | 63 | 22 | 3 | 20 | 0 | 0 |
| json              | 1 | 11  | 6   | 6   | 2  | 2  | 0 | 2  | 0 | 0 |
| lua-5.4-expanded  | 1 | 58  | 53  | 49  | 18 | 20 | 0 | 29 | 0 | 0 |
| pyglot-query      | 1 | 6   | 5   | 2   | 2  | 1  | 0 | 0  | 0 | 0 |

| Directory | fragment | lexer rules | dominance `a > b` | whole-rule raw `/…/` | char classes | negated classes | `-> TERMINAL` | `-> skip` | implicit emit | lexer literals |
|---|---|---|---|---|---|---|---|---|---|---|
| csharp            | 0 | 134 | 77 | 9 | 55 | 6 | 131 | 3 | 0 | 130 |
| json              | 1 | 12  | 0  | 1 | 9  | 1 | 11  | 1 | 0 | 17 |
| lua-5.4-expanded  | 7 | 60  | 22 | 1 | 23 | 3 | 58  | 2 | 0 | 65 |
| pyglot-query      | 0 | 7   | 3  | 4 | 3  | 3 | 6   | 1 | 0 | 5  |

Two census facts are load-bearing beyond their counts:

* **Dominance is load-bearing, not decorative.** C# declares 77 `keyword > IDENTIFIER`/`keyword > NAME`
  relations and Lua 22; without lexical dominance the keyword/identifier collision collapses and the descriptions
  change the language they recognise. A concise form that drops or reorders dominance declarations breaks parity.
* **Two constructs are exercised by no current description.** Grammar *role annotations* and grammar *inline
  quoted literals* are supported by the pinned frontend (see below) but appear zero times across the four
  grammars. They are not part of what migration must reproduce, and are called out here so a future author does
  not mistake the zero for "unsupported."

## Supported authoring surface at the pinned core

The pinned core revision is the one named in [`tools/pyglot-pin.json`](../tools/pyglot-pin.json). Its surface is
read from that revision's source, not inferred from the descriptions:

* **Shared expression layer** (`core/src/source_expr.rs`): `Atom`, exact quoted `Literal`, `Reference`, `Group`,
  `Sequence`, `Alternation`, `Optional` (`?`), `ZeroOrMore` (`*`), `OneOrMore` (`+`). Chained postfix (`??`,
  `*+`, …) is a parse error, so no postfix chaining may be assumed.
* **Grammar frontend** (`core/src/grammar_source/parser.rs`): `axiom NAME`, `terminal NAME`, `Rule = expression`,
  plus grammar role annotations (`Role: atom`; role requires an atomic target) and inline quoted literals in
  productions. No character classes and no counted repetition in grammar atoms.
* **Lexical frontend** (`core/src/lexer_source/`): rule `NAME = pattern [-> TERMINAL | -> skip]` with an implicit
  emit (terminal named after the rule) when no arrow is present; `fragment NAME = expression`; dominance
  `dominant > submissive` (directed, non-transitive, operands are rule names). A rule pattern is either a
  **whole-rule raw regex** `/…/` — deliberately opaque, never composed with native atoms nor used inside a
  fragment — or a **native expression** whose class atom is a union of scalar ranges with optional negation
  `[^ … ]`. Native class/literal escapes are limited to `\t \n \r \\ \" \] \[ \- \^`.

## What the migration requires of core

The concise form must express the entire census above, and crucially must not regress the escape hatch the four
descriptions already depend on. These are requirements on core, each with a minimal real example:

**M1 — Preserve every construct in the census.** Alternation, sequence, all three postfixes, grouping,
references, fragments, dominance and all three lexer dispositions. Example of the grammar surface a concise form
must still write (`languages/json/grammar.pyglot`):

```
Value = Object | Array | STRING | NUMBER | TRUE | FALSE | NULL
Object = LBRACE Members? RBRACE
Members = Member (COMMA Member)*
```

Example of the lexer surface (`languages/json/lexer.lex`) — fragment, class, sequence, alternation, three
postfixes, emit disposition, all in one native rule:

```
fragment DIGIT = [0-9]
NUMBER = "-"? ("0" | [1-9] DIGIT*) ("." DIGIT+)? ([eE] ["+" "-"]? DIGIT+)? -> NUMBER
```

**M2 — Keep the whole-rule raw-regex hatch, or close the finite-expression gaps in core first.** At the pinned
revision the four descriptions retain **15 whole-rule raw regexes** (C# 9, JSON 1, Lua 1, query 4), and they are
retained because native lexical notation *cannot* write them, not by preference. Each directory's
"Lexical capability gaps" README table records the measured refusals from the pinned reader itself; in aggregate
they are:

| Gap | Missing native capability | Rules it currently forces raw |
|---|---|---|
| G1 | hex/Unicode scalar escapes in character classes (`\xNN`, `\u{…}`) | `STRING` bounds U+0000–U+001F (JSON, Lua), `\u0085`/`\u2028`/`\u2029` in C# comments/whitespace |
| G2 | counted repetition `{n}` / `{n,m}` | `\u` + exactly four hex digits; Lua `\ddd` (1–3 digits) |
| G3 | raw regex is whole-rule only — cannot combine with native atoms or live in a `fragment` | one inexpressible sub-pattern forces the whole `STRING`/word rule opaque, losing named-fragment structure |
| G4 | no `\p{…}` property class; property members rejected inside negated classes | C# `IDENTIFIER` (7 categories), query `WORD`/`FIELD_WORD`/`CAPTURE`/`WHITESPACE` (`\s`, White_Space) |

The migration imposes this hard dependency on core: **either the concise form preserves the raw-regex hatch
exactly as it behaves today, or G1–G4 are closed in the pinned core before the concise form is adopted** — a
concise rewrite that removes or hides the hatch while these gaps stay open makes all four descriptions
un-migratable and is a regression against the current native form. This witness does not decide which; it names
the constraint so the decision is made in core, where the lexical frontend lives.

**Status at the current pin (2026-12-13) — the snapshot above is frozen, the gaps are not, and the census is
zero.** The counts and the `Rules it currently forces raw` column stay as authored above, per the snapshot note at
the top of this document. Since it was written, all four descriptions have migrated and none keeps a raw rule:
pyglot-query (four raw rules → zero, enumerating White_Space natively), JSON (one raw rule → zero: `STRING` now
bounds its C0 range with `\x00`/`\x1F` class members and states the escape cardinality with `HEX{4}`), Lua (its
`STRING` went native in the same change that folded its split pair into
`languages/lua-5.4-expanded/language.pyglot`: `\v` and `\f` class members in the `\z` run, `DIGIT{1,3}` and
`HEXDIGIT{2}` escape bodies). G1 and G2 are therefore closed at the pinned core revision — `78c5f7a1d191` added
`\xNN`/`\u{…}` scalar members to native classes, `9dba7d00b0a0` added `{m}`, `{m,n}` and `{m,}`, and `52b3ff89bd2c`
keeps executable witnesses for the shapes the raw-regex consumers' comments claimed they needed. C# closed the
census: its nine rules — 9 of the snapshot's 15 — were *re-measured* at the pinned core rather than trusting the
authoring-time refusals above, and all nine spelled natively (`\p{L}`, `\p{Nl}`, `\p{Nd}`, `\p{Pc}`, `\p{Mn}`,
`\p{Mc}`, `\p{Cf}` identifier classes; `\u{85}`, `\u{2028}`, `\u{2029}` trivia scalars; a `\p{Zs}` whitespace
class; `{1,4}`, `{4}`, `{8}` escape counts), with token evidence byte-identical to the retired split pair's
baseline at both verified core revisions. **The collection's raw-rule census is zero** and `lexer-source.raw-regex`
is declared nowhere in it: M2's second branch is discharged for every description, and the hatch stands in core as
a schema affordance that nothing in this collection currently uses. The one sub-gap this document does *not* see
closed anywhere is a property member inside a *negated* class (`[^ \p{…}]`), still recorded as gated in
`languages/pyglot-query/README.md`; no migration needed it — every migrated trivia rule spells as a positive class
union instead of a complement.

**Re-read at the pin move (2026-12-14).** The core revision `tools/pyglot-pin.json` names moved
forward, so this section's dependency on the pinned core was checked rather than carried over. The
authoring surface enumerated above is unchanged in fact: `core/src/source_expr.rs`,
`core/src/grammar_source/parser.rs` and `core/src/lexer_source/` are byte-identical between the
revision this snapshot was written against and the revision pinned now — the name-only diff over
those three paths is empty. The three notation revisions that closed G1, G2 and the comment-shape
witnesses (`78c5f7a1d191`, `9dba7d00b0a0`, `52b3ff89bd2c`) are ancestors of the pinned core, verified
with `git merge-base --is-ancestor`. What the descriptions actually depend on was measured on that
build too: all four descriptions compile from their combined sources with no raw-regex rule and no
declared `lexer-source.raw-regex`, and every corpus and declared-gap manifest passes on it, so the
census stays zero at the new pin. What did *not* get re-probed is the reader's refusal behaviour
recorded in the frozen table above — those rows are statements about the revision they were measured
on, and nothing in this collection still exercises that path to re-measure it.

**M3 — A concise rewrite is spelling-only and must reproduce the census 1:1.** Per the roadmap acceptance rule, a
concise form may change terminal spelling but must preserve terminal identities, component boundaries, dominance
outcomes and the token/span/role observations the corpus and structural fixtures pin (the roadmap's "compatible"
and "compact" candidates differ exactly on whether nine terminals may be remapped to literal identities, which is
an *identity* change, not a spelling change). The census is the inventory that rewrite must reproduce.

## Relationship to the roadmap gate

The migration mandate applies to the **existing four** descriptions only. Typst, Markdown, HTML, Python and Go
are **additions** gated by the [authoring-surface sequencing
gate](roadmap.md#authoring-surface-sequencing-gate) to run *after* this migration completes; they are not
migration targets and are deliberately not created by this work.

## Non-goals

* No new language directories — the gate forbids them until this migration completes.
* No concise-syntax proposal owned here. This is the requirements side; the Pyglot core repository owns the
  grammar and lexical syntax design and must validate the surface before profiles migrate to it.
* Not a tracking framework or dashboard. The counts are a one-time acceptance-spec snapshot, not a metric to be
  maintained or gamed.
