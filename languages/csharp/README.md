# C# 12 — directive-free recognition subset

A reusable description of **C# syntax** for the Pyglot generator: one combined concise source (`language.pyglot`: a
`lexer` section and a `parser` section), and two runner manifests (`corpus.json`, `coverage-gaps.json`). It recognizes
C# pinned to **language version 12.0** over **directive-free source** — the input is assumed to have had its
conditional-compilation directives resolved already, and an unresolved `#` is a lexical failure here, not a silent skip.

Three outcomes are deliberately kept distinguishable, because collapsing them is how a description starts lying about its
coverage:

* **syntax acceptance** — what the generated ELR(1) parser and scanner accept, asserted by `corpus.json`;
* **version restrictions** — C# constructs the pinned *language version* refuses, separated from syntax facts by running
  the reference parser twice (pinned version and `Preview`) and diffing the diagnostics, see *Independent comparison*;
* **semantic errors** — binding, undeclared names, unreachable `break`. A scanner and a parser do not bind, so no fixture
  here asserts a semantic diagnostic, and a program full of semantic errors is accepted by this description.

## Consuming this description

Everything below runs against the pinned generator and runner named by [`tools/pyglot-pin.json`](../../tools/pyglot-pin.json)
(referred to as `pyglot-lab`):

```bash
pyglot-lab corpus languages/csharp/corpus.json           # 31 cases, one plan build for all of them
pyglot-lab corpus languages/csharp/coverage-gaps.json    # 20 cases
pyglot-lab corpus languages/csharp/corpus.json --evidence tokens --format json   # token evidence, see adoption section
python3 scripts/validate_collection.py                   # collection contract
python3 languages/csharp/oracle/run-oracle.sh BUILD_DIR FILE.cs CSharp12   # reference parser, see below
```

`pyglot-lab`'s `check`, `scan` and `parse` verbs take **split-form** sources — a grammar alone, a lexer alone, or a
grammar with `--lexer` — and refuse a combined file at its `lexer` header, so this description has no combined-file
invocation of them; the pinned runner offers no combined-form alternative. Compiling the combined source is exercised
by `corpus`, where a generator conflict or plan-build error surfaces as case failures of kind `internal`, which never
appear in either manifest. The ELR(1) determinism claim stays directly reproducible: recover the retired split grammar
from an ancestor revision still carrying it (`jj file show -r yvuwyvmn languages/csharp/grammar.pyglot`) and `pyglot-lab check`
that file — it reports `ELR(1)` parser generation ready with zero conflicts, and the combined file's `parser` section
is that grammar byte for byte.

The grammar is **deterministic**: the pinned generator builds its parser plan with zero conflicts. That is not a
convenience — every restriction listed under *Known unsupported* below is a construct that *cost a conflict*, with the
measured count recorded at the rule that had to give up the shape. The comments in `language.pyglot` are the ledger of
those measurements; a reader who wants to restore a construct should read the count and the reason first, because the
naive spelling is what was tried and refused.

A consumer selecting a whole-language description reads `language.json` for identity (`csharp`, version `12.0`, profile
`directive-free-syntax`), the single combined entry and the declared unsupported behaviour. Nothing outside this
directory is needed to consume it, which is why the reference-parser driver is inside it too.

## Covered constructs

The list in [`language.json`](language.json) `covered_constructs` is the machine-readable version; the shape of the subset:

* **declarations** — using directives (plain, alias, `static`), namespaces, `class`/`struct`/`interface`/`enum` with base
  lists, type-parameter lists and nested types; fields, constants, properties with accessors, events with `add`/`remove`,
  methods, constructors with `this`/`base` initializers, static constructors, destructors; the modifier set, in any order.
* **types** — the predefined types, simple and qualified names, generic application including nested application
  (`Dictionary<string, List<int>>`), array suffixes on member and field types.
* **statements** — blocks, `if`/`else`, `while`, `for`, `foreach`, `lock`, `try` with any number of `catch` clauses (bare,
  typed, typed-with-identifier) and optional `finally`, `return`, `break`, `continue`, `throw`, local declarations,
  expression statements, `;`.
* **expressions** — the full precedence chain: assignment (eleven compound forms), conditional, null-coalescing, logical,
  bitwise, equality, relational (including `<<` and `>>`), additive, multiplicative, unary, casts to predefined types,
  `is`/`as` with a non-generic operand, primary, postfix (member access, indexer on an expression, calls with named and
  `ref`/`out` arguments), `new T(args)` with an object-or-array initializer.
* **literals** — booleans, `null`, integers with `u`/`l` suffix pairs, hex and binary literals, reals with exponents and
  `f`/`d`/`m`, characters with the C# escape set, ordinary and verbatim strings, `@`-escaped identifiers, and digit
  separators in every position C# permits.

`fixtures/valid/` is the executable form of this list: 19 files, each one syntax-clean under the reference parser and
accepted here, and each rejection of any of them is a regression.

## Known unsupported

`language.json` `known_unsupported` carries the full inventory with reasons. Grouped by *why*, because the why decides what
would fix it:

* **Not regular, so no notation change helps** — interpolated strings, raw string literals, conditional-compilation
  regions. Each needs remembered state during acquisition; see *Roadmap*.
* **Needs context-sensitive participation** — the contextual keywords. At the pinned revision every lexical rule
  participates in every token, so a `get` rule would beat `IDENTIFIER` everywhere and break `int get;`. Requirement A below.
* **Cost an LR(1) conflict at the pinned generator** — generic `is`/`as` operands, generic local declaration heads,
  qualified local declaration heads, casts to a named type, generic method invocation, named initializer elements,
  `catch … when`, single-statement bodies (dangling else), `switch`, lambda bodies. Requirement C below lists the shape of
  the ask; each has a fixture and a pinned rejection.
* **Declared out of scope for this profile** — attributes, indexer members, array creation and bare array initializers,
  type-parameter constraints, `async`/`await`, pointers, `var`, tuples, collection expressions, records, `is not`,
  range/index operators, top-level statements, file-scoped namespaces, nullable reference-type suffixes.

Two **over-acceptances** are declared here rather than hidden, and neither can be turned into a fixture, because a fixture
could only assert the wrong thing:

* `x > > 2` and `x > /* c */ > 2` are accepted by this description. The reference parser rejects both with CS1525
  (measured at byte spans 64–65 and 72–73 in a small expression file). The reason is not trivia handling and must not be
  described as a note about comments: the scanner decides whether two `>` characters form a shift, and the grammar has no
  way to ask whether they were adjacent. See requirement B.
* `new Point { X = 0, Y = 0 }` is accepted, but its elements are parsed as assignment expressions, not as name/value
  initializer elements. The *bytes* are accepted as in C#, the *structure* is not, so any tool consuming the tree must treat
  those elements as assignments.

## Lexical capability gaps

Two kinds, as in the other descriptions here.

*Finite-expression gaps* — this profile was the collection's last user of the raw whole-rule regex route: nine rules
(`IDENTIFIER`, `CHARACTER`, `STRING`, `VERBATIM_STRING`, `LINE_COMMENT`, `BLOCK_COMMENT`, `WHITESPACE`, `REAL`,
`INTEGER`) shipped raw. Seven of them were *forced* by an older pinned revision's lexer-source reader, and the table
below is what that reader itself produced at the time (one probe rule per escape, `pyglot-lab scan PROBE.lex --input
ANY` — the reader's own errors, not guesses from a manual), with what the same notation does on the core this
collection now pins:

| Probe | Result then (older pinned revision) | Result now (pinned core of `tools/pyglot-pin.json`) |
|---|---|---|
| `[\t]`, `[\n]`, `[\r]`, `["\t" "\n"]` | build | build, unchanged |
| `[\a]`, `[\b]`, `[\f]`, `[\v]`, `[\0]` | `UnsupportedEscape('a')`, `('b')`, `('f')`, `('v')`, `('0')` | the escape letters themselves appear as ordinary class members of `ESCAPE_BODY` and build; whether each shorthand still refuses what it refused is not re-probed |
| `["\a"]`, `["\v"]`, `["\f"]` as quoted class members | `UnsupportedEscape` at the letter — a quoted class member was **narrower** than a bare one | not re-probed; the adoption needed only quoted ordinary scalars (`["+" "-"]`, `["*" "/"]`), which build |
| `[\u0085]`, `["\u0085"]`, `"\u00e9"` | `UnsupportedEscape('u')` — no code-point escape at all | superseded: the trivia rules carry `\u{85}`, `\u{2028}`, `\u{2029}` natively |
| `[\p{Zs}]` | `UnsupportedEscape('p')` — no property class | superseded: `WHITESPACE` uses a `\p{Zs}` class and `IDENTIFIER` uses `L`, `Nl`, `Nd`, `Pc`, `Mn`, `Mc`, `Cf` natively |

The *now* column was measured on the core revision pinned when these nine rules were rewritten; a later pin move does
not re-probe the reader, and what it does re-establish is the load-bearing half — the combined source's nine native
rules still compile against the core `tools/pyglot-pin.json` names, which the corpus run of both manifests exercises
end to end. Rows marked *not re-probed* stay unprobed rather than inherited.

All nine rules are native expressions in the combined file's `lexer` section now, with seven named fragments
carrying the shared digit, identifier and escape classes; `language.json` declares no lexical capability. The claim
holding all of this together is measured, not asserted: the token evidence of both manifests is **byte-identical** to
the retired raw pair's baseline at both verified core revisions — see *Combined concise adoption* for the
reproduction commands. What remains in this group is a *value* boundary, not a notation gap: the scanner describes
token shapes and decodes no value — no numeric value, no escape value — so an escape whose shape is accepted is
accepted whatever it denotes. The one shape width checked against the reference is the x-escape's (above: the pair's
one-to-four widths agree with Roslyn 4.12, the published grammar's fixed-four spelling does not); no other
value-level bound was measured, and no fixture asserts a value verdict.

*Acquisition gaps* — not regular, so notation is the wrong lever: interpolation holes, raw-string delimiter counts,
directive regions, and any keyword whose membership depends on where it occurs. These are the subject of the requirements
below.

## What this description needs from the core

Not a wish list: each item names the contract that is missing, the discriminating inputs, and what this description had to
give up in the meantime. Cited capability names are the pinned core's own (`GlobalScanner`, `ContextualScannerPlan`,
`TokenProposal`, `LexicalSpan`), not revision identifiers, which do not resolve from this repository.

### A. Contextual participation, and a `TokenSource` the CLI can actually drive

The pinned core already has the right shape: `ContextualScannerPlan` admits a finite set of rule ids per *caller-supplied*
context, `ContextualScanner` takes a cursor and proposes a `TokenProposal { rule, terminal, LexicalSpan }`, and
`ContextualPlanLimits { 4096, 250000 }` bounds the build. What it does **not** have is any way for the *parser* to be the
caller: the plan "does not acquire contexts from parser state or implement PSLR", `GlobalScanner` is the only `TokenSource`,
and `pyglot-lab` drives `GlobalScanner` exclusively. Meanwhile `GlobalScannerPlan` makes every rule participate in every
token, resolves length by maximal munch *before* the explicit non-transitive dominance relation, and refuses an equal-span
tie as a build-time `Conflict(LexicalConflict { witness: … })`.

Consequence, measured rather than argued: adding the C# contextual keywords as rules does not work. `GET > IDENTIFIER`
dominance does not help, because dominance is consulted only after lengths are equal and both rules span the same three
bytes; `int get;` — legal C# and legal here today — stops scanning. Twenty-nine contextual words were probed (`get`, `set`, `init`, `value`, `add`, `remove`, `var`, `async`, `await`,
`yield`, `partial`, `where`, `when`, `nameof`, `file` and fifteen more); every one of them parses as an identifier here,
which is the correct C# answer in most positions and the wrong one in accessor position. The discriminator that has to work end to end is:

```csharp
class C { int get; int Value { get { return get; } } }
```

`get` must be an identifier as the field name and the return value, and the accessor keyword inside the braces. Nothing in
this description can express that, so no `GET` rule exists and accessor names are read as `IDENTIFIER` — accepted, with the
structural reading preserved by the accessor-position rule rather than by a terminal.

**Required contract:** authored contextual admission (a rule id admitted by a named context, with the *generated parser*
able to request the context and commit the proposal) plus a non-global `TokenSource` in the driving CLI so a description can
be checked and run through `pyglot-lab` without a bespoke host. Until then, contextual keywords in any language profile here
are either all-identifiers (this description) or broken in the positions that made them contextual.

### B. Adjacency of two operator tokens, decided by the parser

C# has one byte pair that means two different things depending on what the parser is doing: `>>` is the shift operator in
`x >> 2`, and it is *two independent closing brackets* in `List<List<int>>`. Roslyn resolves it in the parser by splitting
the token. Neither of the two spellings available here can have both readings:

| Input | C# (reference parser) | This description |
|---|---|---|
| `List<List<int>> values;` | accepted | accepted |
| `int result = x >> 2;` | accepted | accepted |
| `x >>= 2;` | accepted (`>>=` is one token) | accepted (`GREATER_GREATER_EQUAL` is one rule) |
| `x > >= 2;` | rejected, CS1525 at 105–107 | rejected |
| `x > > 2;` | rejected, CS1525 at 64–65 | **accepted** |
| `x > /* c */ > 2;` | rejected, CS1525 at 72–73 | **accepted** |

Scanning `>>` as a single terminal gets rows 2–5 right and loses row 1, because maximal munch glues the two brackets and the
parser cannot ask for them separately. Composing `ShiftOperator = GREATER GREATER` in the grammar, which is what this
description ships, gets rows 1–4 right and loses rows 5–6: the grammar sees two `GREATER` *terminals* and has no way to
demand that they came from adjacent characters. The scanner already discarded the answer when it filtered trivia. This is
the scanner deciding a lexical question on the grammar's behalf, and it is why the two rows above are declared limitations
instead of being softened into "trivia are not preserved": they are real over-acceptances, with reference-parser evidence.

**Required contract**, in order of preference:

1. **Parser-directed splitting of a scanned operator token.** Given the scanned span and the parser state, let the plan
   request the prefix tokenization (`GREATER_GREATER` → `GREATER` at `n..n+1` and `GREATER` at `n+1..n+2`), with sub-token
   spans derived from the original so diagnostics still address the source. This closes rows 1–6 exactly.
2. Failing that, **trailing adjacency that survives trivia filtering** — a predicate a grammar rule can require over two
   consecutive tokens ("no source characters, including trivia, between them"). That closes row 5 and 6 but still needs
   something from (1) for row 1, so it is a partial fix and should not be mistaken for the whole answer.

### C. Conflict reporting that names the state, and the binding-shaped decisions

Two smaller, concrete asks:

* `pyglot-lab check` reports a conflict as `{kind, lookahead, participants, symbol}` with no item and no state, so
  localizing one of 380 conflicts meant deleting alternatives and rule groups — 245 probe runs before the faster method
  (replace a whole rule with a placeholder terminal and watch the count drop) found the two that mattered. A conflict record
  carrying the conflicting item(s) and one witness input would turn that archaeology into a reading task, for every language
  description in this collection, not just this one.
* The constructs in the third bullet of *Known unsupported* are not really grammar bugs: they are decisions C# makes with
  binding (does this name denote a type?) or with an unbounded context (the type grammar re-entered under relational
  look-ahead). They are out of scope for a recognition-only subset and are declared as such. The ask is only that the
  generated plan refuse them *with a named reason a description can cite*, rather than as an anonymous
  `Unsupported(RequiresDeterminization)`, which is what several of the removals actually reported.

## Corpus

`corpus.json` holds 19 accepted and 12 rejected cases; `coverage-gaps.json` holds 20 rejected cases that are valid C#.
Rejected cases pin `failure_kind` **and** the UTF-8 byte span, so a change that moves a diagnostic is visible:

* `lexical_failure` — `unterminated-string`, and the gap fixtures whose first token has no rule at all
  (`interpolated-string`, `raw-string`, `inactive-directive-region`);
* `unexpected_token` — the parser's own rejection, e.g. `nested-generic-unclosed` at 124–128, `shift-as-two-relations` at
  164–166, `reserved-word-as-field-name` at 209–214;
* `early_eof` — `unclosed-class` at 117.

`internal` and `parse_conflict` never appear: a generator conflict or an infrastructure error is not evidence that a program
is invalid, and the validator refuses them. The two fixtures that C# *does* reject and that this description accepts
(`x > > 2`, named initializer elements) are absent for the mirror-image reason — a corpus case may only assert what the
description actually does.

`coverage-gaps.json` is separate because "this subset rejects it" and "this is not valid C#" are different claims. Every gap
fixture is valid C# at the pinned language version — established by the driver below, not by inspection — and the runner
asserts the rejection, its kind and its span, so a gap that silently closes turns the run red until the fixture moves into
`corpus.json` and the declarations change with it.

## Independent comparison

`oracle/run-oracle.sh BUILD_DIR FILE.cs [LanguageVersion]` builds and runs a small driver against
`Microsoft.CodeAnalysis.CSharp` **4.12.0** (pinned by `oracle/CSharpOracle.csproj` and `oracle/packages.lock.json`;
`BUILD_DIR` receives all build output, which keeps generated files out of the repository). It parses the same bytes at the
pinned version **and** at `LanguageVersion.Preview`, and reports three channels instead of one flat diagnostic list:

| Channel | Definition | How this description uses it |
|---|---|---|
| `syntaxErrors` | parse errors that also occur at `Preview`, so no version gate can explain them | the comparison channel: valid fixtures must have none, invalid fixtures must have one |
| `languageVersionDiagnostics` | errors present at the pinned version and absent at `Preview` | proof that a rejection is a *version* restriction, not a grammar fact |
| `compilerDiagnostics` | compilation-stage errors from binding | ignored: recognition does not bind, and asserting these would make the corpus claim semantic analysis |

Running the driver over every fixture is what produced the classifications in both manifests, and it is the reason the
numeral rules say what they say: `1_`, `1__`, `12__`, `0x1_`, `0b1_`, `1.5_` are CS1013; `1.` is CS1001; while `1__0`,
`1___0`, `1____2`, `1_____2`, `1__2___3`, `1__0.5__5`, `0x1__F`, `0b1__0`, `1.f` and `1.e3` are clean. The digit run in the
lexer is `[0-9]+ ("_"+ [0-9]+)*` (the `DEC_DIGITS` fragment) because that is exactly that language; an earlier
spelling `[0-9](?:_+[0-9])*` was wrong for
a reason worth recording, since it is the kind of mistake that reads like a generator bug: each iteration after the first
must open with a separator, so `f123` against `[a-z][0-9](?:_+[0-9])*` yields the token `f1` and a failure at offset 2 —
the partial token is the proof the star took its empty iteration correctly. The leading `+` was the bug, not the star.

Two named divergences are recorded in `language.json` (`independent_comparison.oracles[0].known_divergences`): the `>>`
adjacency over-acceptance and the initializer-element structural mismatch. A divergence that stops reproducing is a
signal to re-read the rules, not to delete the row.

The adoption change added one measured probe here, not a fixture: the x-escape width. The strings `"a\x4"`, `"a\x41"`,
`"a\x416"` and `"a\x4166"` all parse with no syntax error at `CSharp12` (Roslyn 4.12), so the pair's one-to-four x
width, carried into the native `ESCAPE_BODY` unchanged, agrees with the reference parser and differs only from the
published lexical grammar's exactly-four spelling. That is a recorded measurement of a boundary the shipped fixtures
do not exercise, deliberately kept out of the corpus so it cannot soften into a conformance claim.

The driver needs the .NET SDK (net9.0 target) and network access on its first run to restore the pinned package into
`NUGET_PACKAGES`. Everything else in this description verifies offline.

## Combined concise adoption

The production description is one combined concise source, `language.pyglot`: a `lexer` section and a `parser` section
in a single file, compiled through the combined source front end into the same scanner plan and parser plan the former
split pair (`grammar.pyglot` + `lexer.lex`) produced. The pair was retired in the same change that adopted the combined
file; its semantic commentary — the conflict-cost ledger at each grammar rule, the numeral boundaries measured against
the reference parser, why `VERBATIM_STRING` emits `STRING`, why the sign classes quote their scalars (a bare `[+-]` is
a *range* on this core and silently includes the comma) — lives on in the combined file's comments, and its
verification history lives here and in `language.json`'s `combined_adoption_note`. This file was derived **directly
from the pair**: the migration carried no C# candidate, so there was no candidate to select between — the
identity-preserving spelling was authored from the pair itself and then proved against it.

Concise constructs the description uses:

| Construct | Where | Replaces |
|---|---|---|
| Named literal rules, implicit emit | the 77 reserved-word rules (`ABSTRACT = "abstract"` … `WHILE = "while"`) and the 48 operator and punctuation rules | the redundant `-> SELF` arrows on 130 lexical rules |
| `fragment` + Unicode property classes | `IDENTIFIER_START`, `IDENTIFIER_PART` (`\p{L}`, `\p{Nl}`, `\p{Nd}`, `\p{Pc}`, `\p{Mn}`, `\p{Mc}`, `\p{Cf}`); `IDENTIFIER = "@"? IDENTIFIER_START IDENTIFIER_PART*` | the whole-rule raw regex that `IDENTIFIER` was |
| Numeral-language fragments | `DEC_DIGITS`, `HEX_DIGITS`, `BIN_DIGITS`, `REAL_SUFFIX`, composed in `REAL` and `INTEGER` (continuation lines for the alternation) | the whole-rule raw regexes that `REAL` and `INTEGER` were |
| Counted repetition inside a fragment | `ESCAPE_BODY`'s `[0-9A-Fa-f]{1,4}`, `[0-9A-Fa-f]{4}`, `[0-9A-Fa-f]{8}` | the raw regex's `x{1,4}`, `u{4}`, `U{8}` |
| Code-point and class escapes | `\u{85}`, `\u{2028}`, `\u{2029}` in the trivia rules; `\t \n \r \\ \" \] \-` as class members | the raw route's `\u0085` and friends |
| Native alternation and negated classes | `CHARACTER`, `STRING`, and `VERBATIM_STRING = "@" "\"" ([^\"] \| "\"\"")* "\""`; `BLOCK_COMMENT`'s star-run nesting `( [^*] \| "*"+ [^* /] )* "*"+ "/"` | the three literal raw regexes and the block-comment raw regex |
| Non-default emit arrow | `VERBATIM_STRING -> STRING` | kept, load-bearing: a verbatim token was always observed as terminal `STRING` (the pair's own evidence), and the rule name is not that terminal |
| `-> skip` | `LINE_COMMENT`, `BLOCK_COMMENT`, `WHITESPACE` | unchanged, three trivia rules |
| Pairwise dominance | the 77 `KEYWORD > IDENTIFIER` edges | unchanged, restated verbatim |
| Productions and axiom | the 127 grammar productions, `axiom CompilationUnit` | unchanged, byte-identical to the pair's grammar |
| Explicit `terminal NAME` declarations | exactly one: `terminal VERBATIM_STRING` | the pair's 130 declarations: 129 of those identities are emitted by the lexical rules, which a combined source resolves against automatically; the kept declaration is the pair's dead-but-declared vocabulary (see the `parser` section comment) |

**No terminal identity changes.** The terminal environment is the same 131 identities — the 130 the lexical rules emit
(`STRING` is emitted by two rules, `STRING` and `VERBATIM_STRING`; `ARROW` is emitted by the pair's `ARROW = "->"` rule
and referenced by no production, both carried over) plus the declared-only `VERBATIM_STRING`; all 134 lexical rule
names in the same order (131 emitting, three skipping), the 127 productions and `axiom CompilationUnit` the pair had
are preserved. The old-to-new mapping a comparing tool must be given — the runner never infers one — is

```text
every terminal identity → itself    every authored rule name → itself
```

applied to both the `terminal` and the `rule` field of every token observation. Because that mapping is the identity,
the evidence below is not merely equal *under a mapping* but **byte-equal** to the retired pair's, and anything a
consumer selects by name (`IDENTIFIER`, `VERBATIM_STRING` as a rule, `SHIFT`-adjacent operators, `ARROW`) keeps working
untouched. The seven rules the combined file adds are `fragment`s: they produce no terminal identity and no rule
observation, so the vocabulary is unchanged rather than renamed.

**Dominance is load-bearing here, and it is unchanged.** `IDENTIFIER` is an identifier-shaped rule, so arbitration is
what decides that `while` is `WHILE` while `whileish` is `IDENTIFIER`: the 77 `KEYWORD > IDENTIFIER` edges are carried
over verbatim. That was exercised rather than assumed — keyword-prefix identifiers, `@`-escaped identifiers, the `>>`
versus `> >` maximal-munch behaviour, verbatim doubled quotes at EOF, comment-nesting and comment-terminator edges,
digit separators including the adversarial trailing `_`, every escape cardinality from both sides, and Unicode
identifiers with combining marks (`x` + U+0300 continues via `Mn`, U+200D continues via `Cf`, U+00A0 and U+3000
separate via `Zs`) — a deterministic differential battery of 1117 seeded inputs (seed 20261213; generator and driver
committed as [`oracle/lexical-differential-probe.py`](oracle/lexical-differential-probe.py)), each input scanned with
both spellings of the lexer at the two core revisions `tools/pyglot-pin.json` named at the time of that recorded run:
4468 scans, token records and stop records identical on every one, zero timeouts. Those inputs are migration
evidence, not shipped corpus cases, so they stay a recorded measurement rather than a maintained conformance claim.

**Verification (reproducible).** Recorded with a `pyglot-lab` built from the combined-support runner revision the
collection pinned at the time of the adoption — pyglot-examples draft `02b595a6387082edb717b07cde8f54ac0c08693b`,
whose `Cargo.lock` links core `2366c222db7a473b63dc796d892bbe7ac672fad3` — and rerun from that same tree with the
dependency rev rewritten to the core revision pinned then (`dcb2492c5010ce1499e8e94865930525215a052d`), so the
parity claim did not depend on which of the two that runner resolved. The manifests and the Roslyn differential were
re-executed on 2026-12-14 against the pairing [`tools/pyglot-pin.json`](../../tools/pyglot-pin.json) names now, a runner
whose `Cargo.lock` resolves exactly the core revision the pin records, and reproduced it unchanged: 31/31 and 20/20 with
rc 0, 1503 corpus token observations with 31 stop records and 505 gap observations with 20 stop records (the figures the
migration record quotes, identical because the description did not move), and 51 fixtures against Roslyn with 0 failures.
The split-baseline parity battery below is not re-runnable from this tree — it needs the retired split pair recovered
from an ancestor revision — so its byte-identity statement stays dated evidence about the revisions it names:

```sh
# 1. both manifests through the combined entry: 31/31 and 20/20, rc 0, and the
#    text output is byte-identical to the split pair's
pyglot-lab corpus languages/csharp/corpus.json
pyglot-lab corpus languages/csharp/coverage-gaps.json

# 2. evidence parity against the retired split baseline. Recover the pair and its
#    split-form manifests from an ancestor revision still carrying them (change
#    yvuwyvmn, commit 7e6cf6cb…), e.g.
#      jj file show -r yvuwyvmn languages/csharp/lexer.lex > baseline/lexer.lex
#    then capture token evidence for the baseline and for the combined file and
#    compare them. The declared mapping is the identity, so the expected result is
#    byte-equality, not merely field-equality: 1503 corpus token observations
#    (3006 terminal + rule fields, one of them the rule VERBATIM_STRING observed as
#    terminal STRING) with 31 stop records (30 end_of_input, 1 lexical_failure), and
#    505 gap-manifest observations (1010 fields) with 20 stop records (17 end_of_input,
#    3 lexical_failure). All six artifacts — both manifests, both core revisions, plus
#    the text verdicts — are byte-identical.
pyglot-lab corpus BASELINE-corpus.json --evidence tokens --format json
pyglot-lab corpus languages/csharp/corpus.json --evidence tokens --format json

# 3. the independent oracle differential is unchanged by the migration: 51 fixtures
#    checked against Roslyn's CSharp12 syntax channel, 0 failed, and the report is
#    byte-identical to the same script run against the parent revision's inputs
python3 scripts/check_csharp_oracle.py --build-dir BUILD_DIR

# 4. the lexical boundary battery around the nine rewritten rules (migration
#    evidence, not manifest cases): the committed generator re-creates the same
#    1117 seeded inputs (seed 20261213) and the driver scans each with both
#    spellings at both core revisions — 4468 scans, 0 record differences and
#    0 timeouts as recorded at adoption. One fresh process per scan, so the
#    full sweep is slow in a debug build. The retired lexer is recovered as in
#    step 2; the native spelling is the combined file's own lexer section.
jj file show -r yvuwyvmn languages/csharp/lexer.lex > baseline/lexer.lex
awk '/^lexer$/{f=1;next} /^parser$/{f=0} f' languages/csharp/language.pyglot \
    > baseline/lexer-native.lex
python3 languages/csharp/oracle/lexical-differential-probe.py \
    --runner-a BUILD_A/pyglot-lab --runner-b BUILD_B/pyglot-lab \
    --old-lexer baseline/lexer.lex --new-lexer baseline/lexer-native.lex \
    --workdir probe-run

# 5. collection validation, which re-renders the capability matrix and fails on drift
python3 scripts/validate_collection.py
```

## Roadmap

Deferred on purpose, in dependency order, each with the shape of the boundary it needs:

1. **Directive-aware acquisition.** This is the one that gates real-world input. The intended boundary is
   `original source → directive-aware token acquisition → active significant tokens → generated parser`, where the
   acquisition layer evaluates `#if`/`#elif`/`#else`/`#endif` against supplied symbols, emits only the active tokens to the
   parser, and *retains* directive spans and inactive regions for consumers that need them (formatters, IDEs, diff tools).
   The discriminator that must pass is:

   ```csharp
   #if false
   This is not valid C# code!
   #endif
   class C {}
   ```

   Today this is a `lexical_failure` at the `#`. A description cannot fake it by skipping lines: an inactive region may
   contain unterminated strings and unbalanced braces, which is exactly why the filtering has to happen before tokenization
   is trusted rather than after.
2. **Interpolated strings.** `$"…"` needs hole scanning with brace-depth tracking, i.e. acquisition with remembered depth;
   today the `$` is a lexical failure at its own byte.
3. **Raw string literals.** The closing delimiter must repeat the opener's quote count — remembered state, same class of
   gap as Lua's long brackets, which has a worked consumer example elsewhere in this collection.
4. **The requirement-B splitting contract**, which would close the two declared over-acceptances and let `>>` be scanned as
   one token again.
5. **Contextual keywords** once requirement A exists, which then admits `where` constraints, `when` filters, `async`/
   `await`, `yield`, `var`, `nameof` in member position and the rest of the contextual vocabulary as real rules instead of
   identifiers.

## Provenance and license

Extracted from the C# 1.x experiment in the experiments repository (`experiments/csharp-1.x/csharp1.lex` and its grammar)
and reconciled against the pinned generator and the reference parser — not re-authored from a specification. Corrections
carried in this version, each recorded at the rule that carries it: the `catch` clause gained its parenthesized parameter
group (the inherited shape accepted `catch Exception e { }`, which C# does not, and cost six conflicts; the current shape
costs none), a `*=`-duplicated terminal was dropped, `COALESCE`, `COALESCE_EQUAL`, `EQUAL_GREATER` and `DOT_DOT` were added,
the digit runs were rewritten to the measured separator language, and the inherited claim that an older C# permits a
trailing digit separator was refuted by measurement (CS1013). The lexical source also keeps a `GREATER_GREATER_EQUAL` rule
while right shift itself is composed in the grammar — see requirement B for why that asymmetry is forced.

Fixtures were authored for this description and then run through the reference parser; none came from a specification, a
test suite or a third-party grammar. No third-party grammar, parser or corpus text is incorporated: Roslyn is invoked only
as an external oracle and no diagnostic text is reproduced here.

License: `MIT OR Apache-2.0`, matching the repository root; see [`NOTICE`](../../NOTICE).

## Status

`candidate`. The grammar is deterministic, both runner manifests pass through the pinned runner (31/31 and 20/20 at the
revision this was written), the combined adoption left the token evidence byte-identical to the retired split pair's
at both verified core revisions (*Combined concise adoption* above), the collection validator passes, and every
fixture classification is derived from a reference
parser run rather than from inspection. It is not `usable`: no consumer outside this repository selects it yet, the two
over-acceptances in requirement B are unresolved, the contextual-keyword position in requirement A is a contract the core
does not yet offer, and independent review of the grammar, the fixture classifications and this README is pending.
