# Collection roadmap

This records planned direction. It is not evidence and not a promise of implementation order; profiles progress
independently. The authoring-surface sequencing gate below is a decided, user-mandated constraint; the rest is
considered planning. What is *measured* for the profiles that exist today is the
[capability matrix](capability-matrix.md); the capability requirements of profiles not yet in the collection are
planning in [collection-policy.md](collection-policy.md) (`## Capability matrix` → *Planned profiles*). This
roadmap references both as its evidence and requirements source rather than restating them.

Two dimensions are planned together because they discriminate against each other: single-language profiles (each
description recognises one language/version/profile) and pair workloads (a directed host→guest composition). A
profile earns its place by discriminating construction strategies; a pair workload earns its place by exposing
the boundary between a host and a guest it composes.

## Authoring-surface sequencing gate

The following sequencing decision is user-mandated and governs the order of every item below:

> Before adding further production language descriptions, finish and validate the selected new authoring surface
> and native lexical coverage; then migrate the existing language profiles (JSON, Lua, C#, Pyglot query
> language) to the new concise form, and only then expand to Typst, Markdown, HTML, Python, Go and others. No
> broad old-syntax expansion, but allow independent oracle/fixture research and focused source-syntax
> requirements witnesses while authoring work proceeds. Do not discard current query work or insist on a
> universal lexer architecture as a prerequisite to adopting working new syntax. Complete/reconcile in-flight
> work, not a second implementation. The gate is mature enough for real authored descriptions, not all future
> language features.

In-flight work — including the query-language description already in review — is completed and reconciled, not
restarted. Independent oracle work, fixture research and concrete capability witnesses are not gated and continue
in parallel; only new production descriptions wait for the gate and the migration below.

## Migration of existing profiles

The gate requires migrating the existing profiles (JSON, Lua, C#, pyglot-query) to the new concise authoring form
before new language descriptions are added. The migration target set is those four existing profiles only; Typst,
Markdown, HTML, Python and Go (listed under *Language and profile priorities*) are additions gated to run after this
migration, not migration targets. The construct census the concise form must express, and the core gaps the
migration depends on, are recorded in [concise-authoring-requirements.md](concise-authoring-requirements.md).
Migration is verified, not assumed:

* Two combined JSON candidates were authored from the split pair. The **compatible** candidate combines lexer and
  parser in one source, preserves the existing emitted terminal identities (`LBRACE`, `RBRACE`, …) and component
  boundaries (`Member`, `Members`), and uses a native string class that excludes raw C0, quote and reverse solidus and
  admits precisely the standard single-character escapes plus four hex digits after a literal backslash-u. The
  **compact** candidate uses literal shorthand and deliberately remaps nine terminals to literal identities (`{`, `}`,
  `[`, `]`, `,`, `:`, `true`, `false`, `null`) while keeping `Member`/`Members` named, because inlining them would
  change query and role observations. The difference is not stylistic and the acceptance rule below is what makes
  that visible: with identities preserved, the compatible candidate's token evidence is *byte-equal* to the retired
  pair's and needs no declared mapping at all, while the compact candidate is only comparable through a declared
  nine-entry remapping.
* Acceptance for any migration is exact accepting-rule-set equivalence by rule identity (or an explicitly
  declared one-to-one mapping for the compact candidate), plus full token sequence/lexeme/span/skip/EOF/error
  spans, parse verdicts, roles/structural-query fixtures and typed diagnostics. Equality of parse verdicts alone
  is not success, and canonical grammar bytes may differ when terminal identities deliberately change.
* Spelling-only migration is distinguished from changes to terminal identities, component structure, authored
  roles or structural-query observations. The old profile is retained as a differential test input until
  migration is verified — not as a second maintained production description. Collection metadata and runner
  support are updated only after actual verification.
* **pyglot-query is migrated and verified** (2026-12-13): the compact combined candidate is the production
  description (`languages/pyglot-query/language.pyglot`), and the split pair was retired in the same change
  after the corpus verdicts and the full token evidence proved field-equal under the *declared* mapping
  (`LPAREN → "("`, `RPAREN → ")"`, everything else identity; 152 token observations and 31 scanner stop
  records) and the four-way oracle differential stayed at 0 disagreements — the first adoption through the
  gate above, so the declaration of a deliberate terminal identity change is now exercised end to end.
* **JSON is migrated and verified** (2026-12-13): the compatible combined candidate is the production description
  (`languages/json/language.pyglot`), and the split pair (`grammar.pyglot` + `lexer.lex`) was retired in the same
  change after corpus verdicts 41/41 (rc 0) and token evidence that is *byte-equal* to the split baseline — the
  declared mapping is identity on every terminal and on every authored rule name, so nothing was remapped among the
  404 token observations (808 terminal/rule fields) or the 41 scanner stop records — plus a 57-input
  escape/control/number/trivia boundary battery that is field-equal between the two spellings and agrees with the
  Python oracle on all 57 verdicts, and an unchanged Python/jq differential (41 fixtures, 82 comparisons, 12 asserted
  documented host divergences, 0 unexplained disagreements). The description's one raw-regex rule is gone: the string
  rule names its C0 bounds with `\xNN` class members and its escape cardinality with `{4}`, both native at the pinned
  core revision, so `lexer-source.raw-regex` is no longer a declared capability anywhere in this collection's JSON
  profile and the two lexer-notation capabilities the rule used to lack are recorded as implemented in the capability
  matrix. The compact candidate stays the equivalence-proof control, not a shipped file: adopting its nine literal
  identities is a separate change that must first reconcile the consumers that select `LBRACE`-style names.
* **Lua is migrated and verified** (2026-12-13): the identity-preserving combined source
  (`languages/lua-5.4-expanded/language.pyglot`) is the production description, derived directly from the retired pair
  — the migration package carried no Lua candidate — and the pair (`grammar.pyglot` + `lexer.lex`) was retired in the
  same change. Corpus 28/28 and coverage-gaps 7/7 (both rc 0) on both spellings with byte-identical stdout, and token
  evidence *byte-equal* to the split baseline at **two** core revisions — the pinned one and the one the runner's
  `Cargo.lock` resolves — across 1282 corpus token observations (2564 terminal/rule fields, 28 stop records) and 134
  gap-manifest observations (268 fields, 7 stop records); the declared mapping is identity on every terminal and on
  every authored rule name, so nothing was remapped. An 81-input escape/cardinality/trivia boundary battery is
  field-equal too (357 observations, 714 mapped fields, 81 stop records) and agrees with `luac5.4 -p` on all 81
  verdicts in the declared direction; the `luac5.4` differential now stands at 41 comparisons with 1 asserted
  divergence (the six decimal-escape fixtures added by the escape-boundary fix took it from 35).
  Its one raw-regex rule is gone the same way JSON's was — `\v`/`\f` class members and `{1,3}`/`{2}` counted repeats,
  both native at the pinned core revision — so the Lua profile declares no required capability any more; the
  long-bracket and interpreter-line *acquisition* gaps and the two trivia scalars are untouched by a spelling
  migration and stay declared. The in-repo consumer `consumers/lua-long-bracket` was repointed to the combined source
  (it now widens the `LexicalSpec` the combined front end returns, so it cannot drift from the description whose gap it
  demonstrates) and passes 12/12 against the pinned core.
* **C# is migrated and verified** (2026-12-13): the identity-preserving combined source
  (`languages/csharp/language.pyglot`) is the production description, derived directly from the retired pair — the
  migration carried no C# candidate — and the pair (`grammar.pyglot` + `lexer.lex`) was retired in the same change.
  Corpus 31/31 and coverage-gaps 20/20 (both rc 0) with stdout byte-identical between the two spellings, and token
  evidence *byte-equal* to the split baseline at **two** core revisions — the pinned one and the one the runner's
  `Cargo.lock` resolves — across 1503 corpus token observations (3006 terminal/rule fields, 31 stop records) and 505
  gap-manifest observations (1010 fields, 20 stop records); the declared mapping is identity on every terminal and on
  every authored rule name, so nothing was remapped. The adoption elided the 130 redundant `-> SELF` arrows, kept the
  load-bearing `VERBATIM_STRING → STRING` and the three `-> skip` dispositions, added seven fragments (which emit no
  identity and no rule observation) and dropped 129 of the pair's 130 explicit terminal declarations, keeping only the
  declared-but-never-emitted `VERBATIM_STRING` identity the grammar still references. The profile's nine raw rules —
  the programmatic identifier, the three literals, the two comment rules, `WHITESPACE` and the two numerals — were
  re-measured at the pinned core, not trusted to their authoring-time gap table, and all nine spelled natively: the
  collection's raw-rule census drops to **zero** and `lexer-source.raw-regex` is now declared nowhere in it. The
  Roslyn syntax-channel differential is unchanged by the migration (51 fixtures, 0 failures, report byte-identical to
  the same script run on the parent revision's inputs), a committed seeded differential battery
  (`languages/csharp/oracle/lexical-differential-probe.py`, 1117 boundary inputs × both lexer spellings × both core
  revisions = 4468 scans) shows zero record differences, and the fixture corpus is bit-identical — the migration
  touched no fixture and no expectation. **Migration of the four profiles is complete: every shipped description in
  this collection is one combined concise source.**

## Language and profile priorities

New language descriptions are gated by the sequencing decision above: the new concise syntax is the normal
starting point, so none is written in the obsolete form, and each is added after the existing profiles are
migrated. In priority order — each profile's discriminating capability requirement is in
[collection-policy.md](collection-policy.md) → *Planned profiles*, and the measured status of current profiles is
the [capability matrix](capability-matrix.md):

1. **Typst** — the first new profile with a real local consumer, and the clearest intrinsic-nesting witness.
2. **Markdown**, then **HTML** — staged host profiles with explicit region boundaries (HTML per its section
   below, never as XML).
3. **Python** and **Go** — layout and automatic semicolon insertion as virtual-token policies.
4. **Rust**, **JavaScript**, **TOML** and later — remembered bounded delimiters; parser-selected lexical goals
   and template literals; a low-complexity parallel consumer for the acquisition interface.

Closing the observed gaps already recorded for Lua and C# is preferred over replacing those descriptions, and
proceeds alongside migration rather than after it (the raw string rules of JSON and Lua closed with their migrations,
recorded in `languages/json/README.md` and `languages/lua-5.4-expanded/README.md`; what stays open for Lua is the
acquisition side — long brackets, long comments, the interpreter line — and the two trivia scalars, which a spelling
migration deliberately does not touch). SQL is planned as one pinned dialect with a syntax-only
oracle. New infrastructure is never a prerequisite for any profile.

## HTML as a language workload

HTML belongs on the roadmap, but it must not be described as "a slightly different XML grammar." Four distinct
levels are kept apart:

1. **Source-level markup recognition** — a clearly scoped profile over explicit tags, quoted/unquoted
   attributes, comments and raw/script data, with embedded-region boundaries.
2. **HTML5 tokenization** — data/tag/attribute, RCDATA, RAWTEXT and script-data contexts, character references,
   malformed input and optional end tags; token acceptance is its own task.
3. **Recovered tree construction** — tree-construction insertion modes and DOM recovery; token acceptance and DOM
   recovery are distinct tasks.
4. **Conformance diagnostics** — distinguished from recovered DOM shape.

The initial useful profile is level 1: clearly scoped source markup plus embedded region boundaries. Token and
region observations are compared against a pinned HTML5 tokenizer/tree-builder (html5lib) and HTML5lib test data;
a successful HTML parse is never treated as proof of valid HTML. A separate well-formed-XML profile tests a
different semantic boundary (matching arbitrary element names); XML is never silently substituted for HTML.

## Pair workloads

A pair workload composes a **host** language and a **guest** language in one directed relationship (host →
guest), not a Cartesian product of every host with every guest. The host owns region discovery; the guest
validates its own syntax inside the region the host delimits. Each workload is a complementary discriminator: it
exercises a host's region authority and a guest's recognition together, which no single-language profile does.

These workloads instantiate the composition mechanisms already canonical for this project — **static
composition** (grammar categories combine before construction), **runtime delegation** (a guest plan is invoked
with an entry and boundary contract and the host resumes) and **post-parse injection** (an optional analysis
attaches to an already-identified region). The arithmetic/boolean slot is static composition; the tagged-template
SQL holes are runtime delegation; the fenced and injected-region workloads are post-parse injection. Typst's
markup↔code↔math recursion is intrinsic syntax nesting, not a host→guest composition, and is listed separately.

| Workload | Mechanism and discriminator | Oracle direction |
|---|---|---|
| Markdown → JSON | host-owned fence; a valid host with invalid injected JSON; an unknown language label stays opaque; an indented fence removes bytes | pinned CommonMark implementation and a JSON oracle, independently |
| Markdown → C# | same host and region extractor, an independently selected guest entry (expression, statement, member or compilation unit by explicit policy) | CommonMark + a pinned Roslyn syntax channel with a matching entry |
| Markdown → Typst | the guest itself contains markup/code/math contexts; offset composition and nested diagnostics | CommonMark + pinned typst-syntax |
| Typst markup ↔ code ↔ math | intrinsic recursive syntax; an embedded expression ends implicitly and its closer restores the enclosing context | typst-syntax tree kinds and spans, not document evaluation |
| Typst raw → C# or JSON | optional raw-code injection, distinct from the intrinsic code/math modes | typst-syntax + an independently pinned guest |
| HTML → JavaScript and CSS | the host tokenizer's raw-text/script-data rules delimit the region even when the guest sees the delimiter inside quoted text | a pinned HTML5 tokenizer/tree-builder (html5lib) + JS/CSS syntax oracles; the HTML profile is specified |
| JavaScript template → SQL | an explicit tag/policy selects SQL and the holes are guest parameters, not string concatenation; cooked and raw mappings differ | a JS parser + a specified SQL dialect parser on the declared hole model |
| Python → regular expressions | explicit injection on a designated literal/argument; Python escape decoding changes byte coordinates; not intrinsic to the Python grammar | Python ast/tokenize + a chosen regex dialect |
| C# → JSON | explicit raw-string/annotation-based injection; indentation and quote counts, decoded source correspondence | Roslyn + a JSON syntax oracle |
| arithmetic/boolean DSLs → host expression slot | static composition: imported categories participate in host syntax, same-spelling terminals keep distinct identities | a whole explicitly expanded grammar reference + an independent tiny semantic evaluator |

### Start order

Begin with **Markdown → JSON** and **Markdown → C#** through **one region-extraction interface with two guest
plans**, then **nested Typst**, then the **HTML delimiter-authority** counterexample. The small arithmetic/boolean
and SQL-like examples are retained as static-composition and delegation controls before full Markdown/C#. Pair
workloads are independent oracle/fixture research and are not gated by the authoring-surface decision; they do
not require native host or guest descriptions first. A clearly named **fence-only** Markdown profile can be
tested without waiting for full Markdown, but a fence-only profile must not claim full CommonMark: fence
character, fence length, indentation and the unclosed-fence policy are all load-bearing under CommonMark, and a
fence-only subset covers none of the surrounding block structure.

Pair integration fixtures **reference the existing pinned descriptions, never copies of a guest grammar**, so a
pair cannot drift from the description it composes. The collection owner for a reusable pair profile — a
`compositions/<host>-<guest>/` directory, or the existing `consumers/` owner when it is only a demonstrator — is
**deferred until there is actual use**; no empty directory and no speculative manifest schema is created before
the first two pairs exist.

The composition work's executed fixture checks (nine CommonMark-mode Markdown cases through markdown-it-py with
JSON guest syntax, and four simple HTML script-state region cases through Python HTMLParser and lxml with
independent Node JS syntax checking) are narrow host/guest region checks. They are not native composition
evidence and not WHATWG HTML5 conformance evidence; their C# and Typst guest examples are region-discovery only.
The real HTML profile must compare against a pinned HTML5 tokenizer/tree-builder and HTML5lib test data, as
above.

### Correspondence requirements

Pair work keeps three observations separate — host region extraction, guest recognition with a selected entry,
and source correspondence with resumption — and must respect these distinctions:

* **Host region extraction.** The host owns region discovery. A generic guest string scanner does not terminate
  or extend a host-defined raw-text region (an HTML `<script>`, a Markdown fence); the host owns the close, and a
  four-backtick opener is not closed by three backticks.
* **Guest recognition with a selected entry.** The guest validates with an explicitly selected entry (expression,
  statement, member or compilation unit by policy), not an accidental one. In a tagged-template-style injection,
  `${...}`-like holes are guest parameters passed through the declared model, never interpolated by arbitrary
  string concatenation. An unknown language label leaves opaque content intact; the label is metadata resolved
  through an explicit mapping, not necessarily a registered grammar identity.
* **Source correspondence and resumption.** A region copied from the host maps byte-for-byte to the guest; the
  correspondence is exact for copied bytes, and an enclosing bounding span is not a substitute for membership.
  Decoded escapes and synthetic placeholder bytes are not copied bytes; they carry their own correspondence and
  never inherit the copy-only guarantee. Host syntax, the region-discovery result, the guest's validation status
  and tooling diagnostics are reported separately: a guest error inside a valid host region is not a host
  failure, and host resumption is required alongside guest validation (no blanket skip that would pass negative
  cases).

## Public references

- Typst markup/code/math contexts, embedded expressions and raw blocks:
  <https://typst.app/docs/reference/syntax/>, <https://typst.app/docs/reference/scripting/>,
  <https://typst.app/docs/reference/text/raw/>.
- CommonMark fenced code blocks (fence length, indentation, unclosed-region policy):
  <https://spec.commonmark.org/0.31.2/#fenced-code-blocks>.
- HTML5 parsing states, including the script-data state and its end-tag, escaped and double-escaped forms:
  <https://html.spec.whatwg.org/multipage/parsing.html#script-data-state>,
  <https://html.spec.whatwg.org/multipage/syntax.html>.

The HTML and tagged-template workloads above are candidate witnesses; their conformance is verified against the
exact selected specification and oracle before any claim is made. This roadmap makes no novelty claim.