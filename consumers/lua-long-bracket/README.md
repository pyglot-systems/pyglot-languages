# Lua long-bracket acquisition consumer

A demonstration **token-acquisition consumer** for the long-bracket family declared as a
coverage gap in [`languages/lua-5.4-expanded`](../../languages/lua-5.4-expanded/README.md).
It is evidence about a boundary, not a scanner library and not a second lexer: it adds no
lexer mode, no Lua semantics, and no core hook. It drives the pinned core through its
public API only.

## What it establishes

The two long-bracket inputs the description rejects **parse through the real ELR(1)
parser** here, with exact global byte spans, because the delimiter count is *remembered*
in host state while the question that actually needs a recognizer — does a closer start
at this byte — is still answered by the generated scanner.

```sh
export CARGO_TARGET_DIR=$HOME/target          # any writable target directory
cargo test                                     # offline works once the pinned core is in the cargo cache
```

`cargo test` output of record: `test result: ok. 12 passed; 0 failed`. The core revision is
the one in [`tools/pyglot-pin.json`](../../tools/pyglot-pin.json);
`scripts/validate_collection.py` asserts this crate's dependency rev equals it, so the pin
stays declared in exactly one place.

## The acquire/commit boundary in this code

* **Context-dependent participation before arbitration.** The description's own rule set
  is requested at committed token starts; closer acquisition is requested in a context
  containing only that level's literal closer rule. Participation is resolved before
  maximal-munch arbitration, which is what keeps a level-1 content `]]` from ending the
  token.
* **A closer counts only when it starts exactly at the stepping byte.** Skip rules join
  every context and cannot be excluded, so a proposal beginning later than the requested
  cursor has already run through skipped input; the consumer distrusts its extent and
  steps one scalar instead. `[[ -- not a comment ]]` is one token because of this rule,
  not in spite of it.
* **Acquired lookahead survives until the consumption boundary.** `peek`, `token_span`,
  `eof_location` and `no_token_cause` re-derive the same lookahead without moving the
  cursor; `bump` is the only effectful step, and it moves past the acquired span, so a
  committed token is never re-tokenized. The parity test asserts that a source without
  long brackets tokenizes byte-for-byte like the pinned `GlobalScanner`. Two further pins cover the negative and the
  boundary side of byte stepping: an unterminated bracket fails at its own opener span with no `STRING` committed
  (the rest of the file is not silently swallowed into one token), and multi-byte content is stepped in whole scalars
  so the stepping cursor never lands inside a scalar.
* **Value normalization stays out.** Dropping the newline immediately after an opener is a
  semantic concern of whoever consumes the `STRING` terminal, not part of acquisition.

## What this measured about the public API

Recorded here because they are contract findings, and deliberately *not* worked around
inside the core (which this repository does not own):

1. **Contexts are admitted only at plan construction.** `ContextualScannerPlan::context`
   refuses a set that was not passed to `build`, so a *streaming* acquisition consumer
   cannot widen its delimiter-level family mid-stream. This crate is therefore
   file-scoped: it discovers the source's levels, then builds. A streaming consumer needs
   a post-build context admission (or a per-request rule-subset request).
2. **Skip rules participate in every context.** `build` adds them to every effective set,
   so a comment-start sequence inside content can be skipped past a closer. Content is
   consequently stepped by byte arithmetic, and the same fact is why the Lua *long
   comment* stays a declared gap rather than becoming a consumer feature.
3. **`Eof` after speculative skips carries no position and no skip trace.** A consumer
   built on `ContextualRequest` therefore cannot honour `TokenSource::eof_location`'s
   promise of a position "after any trailing whitespace": measured on
   `"local s = [=[ a ]] b ]=]\n"`, the honest EOF position here is 24 while the source
   length is 25.
4. **Equal-span ties need one dominance edge per pair.** A catch-all "any scalar" rule was
   rejected by the plan builder against the description's whitespace and length rules
   (witnesses `"\t"` and `"#"`), and because skip rules join every context the host would
   need an edge per skip rule. Dominance is non-transitive, so there is no "fallback
   last" declaration.
5. **A `LexicalSpec` is not extensible in place.** Definitions, rules and dominance edges
   are three separate surfaces; copying only the rules fails compilation with
   `UnknownDefinition` because rules reference named fragments by name. Rule identities are
   opaque, so a host restates an edge by locating each side in the source spec.
6. **No host-authored proposal exists.** A token whose extent no single rule matched can
   only be composed by the consumer answering `TokenSource::token_span`; `commit` accepts
   nothing the recognizer did not produce. That is fine for a demonstration and is the
   reason the acquired extent is assembled here rather than injected.

## Out of scope

Long comments (`--[[ … ]]`) and the interpreter line: both need position-dependent skip
participation, which is a lexical-contract question for the description and the core, not
something this consumer can decide. Lua number, escape and string-equality semantics stay
inside the description and its consumers.
