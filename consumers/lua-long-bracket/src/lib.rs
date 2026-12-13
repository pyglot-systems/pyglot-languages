//! Stateful long-bracket token acquisition for the `lua-5.4-expanded` description.
//!
//! ## Why this exists outside the description
//!
//! A Lua long bracket is delimited by a *remembered* count: `[` `=`*n `[` opens and
//! `]` `=`*n `]` closes, and the content ends at the **first** closer of that exact
//! level. No finite pattern in the description can encode it: a bounded pattern
//! either swallows the statement boundary between two adjacent long strings or
//! truncates at a near-miss closer (both measured, recorded in
//! `languages/lua-5.4-expanded/README.md`). The delimiter count is therefore host
//! state, which puts this construct on the *token-acquisition* side of the
//! finite-recognition boundary, not in the description's lexical rules.
//!
//! This crate is a **demonstration consumer**, not a scanner library: it shows which
//! public core contracts are sufficient to acquire such tokens and which are not.
//! It recognises everything through the pinned core recognizer — it never
//! re-implements scanning. Per level it adds one *literal* closer rule to the
//! description's own `LexicalSpec` and drives `ContextualScanner`, whose contexts
//! restrict rule participation at an explicit cursor.
//!
//! ## The acquire/commit boundary this code encodes
//!
//! * **Context-dependent participation before arbitration.** The description's rule
//!   set is requested only at committed token starts; closer acquisition is requested
//!   in a context containing only that level's closer rule, and stepping in a context
//!   containing only the fallback scalar rule. Participation is resolved first, so
//!   maximal-munch arbitration cannot reach across the acquisition decision.
//! * **A closer is accepted only when it starts exactly at the committed cursor.**
//!   Skip rules participate in every context and cannot be excluded, so a closer
//!   proposal that begins *after* the cursor has passed through skipped input (a
//!   `--` line comment inside the content would swallow the real closer). The
//!   consumer distrusts that proposal and steps one scalar instead. This is the only
//!   way to keep the extent honest under the current plan builder, and it is the
//!   reason long comments remain a declared gap.
//! * **Acquired lookahead survives until the consumption boundary.** `peek` and
//!   `token_span` are pure (the core documents `ContextualScanner::request` as pure
//!   lookahead too, and `TokenSource::peek` takes `&self`); `bump` is the only
//!   effectful operation and moves the cursor past the acquired span. Nothing
//!   re-tokenizes a committed token: the cursor only ever advances past committed
//!   spans, and mid-content re-requests happen at uncommitted positions.
//! * **First-newline/value normalization is not here.** Turning the acquired extent
//!   into a Lua string value (dropping an immediately following newline) is a
//!   consumer/semantic concern, deliberately outside this crate and outside core.

use pyglot::lex::{
	ContextualRequest, ContextualScanner, ContextualScannerPlan, Disposition, LexicalRuleId,
	LexicalSpec, LexicalSpecBuilder, RegularExpression,
};
use pyglot::parser::ParseFailure;
use pyglot::pilot::types::{NoTokenCause, TokenSource};
use pyglot::pilot::{TargetSpan, TerminalSymbol};
use pyglot::source_environment::{self, LinkedLanguage};

/// Terminal this consumer emits for an acquired long bracket. It is not hardcoded:
/// [`LongBracketAcquirer::build`] reads the description's own `STRING` terminal off
/// its `LexicalSpec`, so the acquired token is the authored terminal, not a new one.
const STRING_TERMINAL: &str = "STRING";

/// Terminal authored for the per-level closer rules. These rules exist so the
/// generated recognizer, not host code, decides where a long bracket ends; they are
/// never emitted to the parser.
const CLOSER_TERMINAL: &str = "LONG_BRACKET_CLOSER";

/// One acquired token plus the exact global byte span it covers.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AcquiredToken {
	pub terminal: String,
	pub start: usize,
	pub end: usize,
}

/// Failure to build the plans this consumer drives.
#[derive(Debug)]
pub enum BuildError {
	/// The combined description did not compile. The combined front end reports the
	/// `lexer` section, the `parser` section and a missing `lexer` section through one
	/// error, so the two halves are no longer separately classifiable here.
	CombinedSource(String),
	/// The contextual plan (participation sets) was rejected.
	Contextual(String),
	/// The description does not author a `STRING` terminal, so there is nothing to
	/// acquire a long bracket into.
	NoStringTerminal,
}

/// Plans for one combined description plus the delimiter levels remembered for one source.
///
/// The level set is host state discovered from the source text: `[=n[` occurrences.
/// That is the stateful half of long-bracket acquisition — the count is *remembered*,
/// not recognized — while the closer itself stays a recognizer rule.
pub struct LongBracketAcquirer {
	/// The compiled combined description. It owns the parser plan compiled from the
	/// `parser` section, and `ParserPlan` is not cloneable, so the handle is stored
	/// rather than the plan.
	language: LinkedLanguage,
	plan: ContextualScannerPlan,
	/// Context holding the description's own rules, requested at token starts.
	base: pyglot::lex::ContextHandle,
	/// Per-level closer contexts, indexed by delimiter level. The admitted set is the
	/// contiguous prefix 0..=max, so `get(level)` is the direct lookup.
	closers: Vec<pyglot::lex::ContextHandle>,
	string_terminal: TerminalSymbol,
}

impl LongBracketAcquirer {
	/// Builds plans for one combined description (`language.pyglot`: a `lexer` section
	/// and a `parser` section), admitting one closer context per level in `levels` (the
	/// delimiter counts the consumer remembers for this source; see [`discover_levels`]).
	///
	/// The lexical specification is read off the *linked* language instead of being
	/// re-parsed from a separate lexer file: the spec copied and widened here is the one
	/// the description's own scanner plan is built from, so a demonstration consumer
	/// cannot drift from the description whose gap it demonstrates.
	pub fn build(combined_source: &str, levels: &[usize]) -> Result<Self, BuildError> {
		let language = source_environment::compile(combined_source)
			.map_err(|error| BuildError::CombinedSource(format!("{error:?}")))?;
		let spec = language
			.lexical_spec()
			.ok_or_else(|| BuildError::CombinedSource("description has no lexer section".to_string()))?;
		let string_terminal = terminal_of(spec, STRING_TERMINAL).ok_or(BuildError::NoStringTerminal)?;

		// A LexicalSpec is not extensible in place: definitions, rules and dominance
		// edges are three separate surfaces, and a host that copies only the rules
		// fails compilation with `UnknownDefinition` because rules reference named
		// fragments by name. All three are copied here.
		let mut builder = LexicalSpecBuilder::new();
		for definition in spec.definitions() {
			builder.define(definition.name.clone(), definition.expression.clone());
		}
		let description_rules: Vec<LexicalRuleId> = spec
			.rules()
			.iter()
			.map(|rule| {
				builder.rule_with_provenance(
					rule.pattern.clone(),
					rule.disposition.clone(),
					rule.provenance.clone().unwrap_or_else(|| "description".to_string()),
				)
			})
			.collect();
		// Dominance edges are authored per pair and are not transitive, so a host
		// extending a description must restate them.
		// Rule identities are opaque, so an edge is restated by locating each side in
		// the source spec and taking the copy made at the same position.
		let locate = |target: LexicalRuleId| {
			spec.rules().iter().position(|rule| rule.id == target).expect("dominance endpoint is a spec rule")
		};
		for &(dominant, submissive) in spec.dominance() {
			builder.dominates(description_rules[locate(dominant)], description_rules[locate(submissive)]);
		}

		// One literal closer rule per level, admitted as the contiguous prefix
		// 0..=max(levels) so the lookup by delimiter count is a direct index. The context
		// set is fixed at plan construction — the core refuses to admit a context to an
		// existing plan — which is why the consumer discovers the source's delimiter
		// levels before building. A literal closer is constructible for any level, which
		// is what keeps the count host state instead of a bounded family of patterns.
		let admitted = levels.iter().copied().max().map_or(0, |max_level| max_level);
		let closer_rules: Vec<LexicalRuleId> = (0..=admitted)
			.map(|level| {
				builder.emit(RegularExpression::literal(format!("]{}]", "=".repeat(level))), CLOSER_TERMINAL)
			})
			.collect();
		// No content rule is authored here. A catch-all "any scalar" rule was tried and
		// the plan builder refused it: it ties at equal span with the description's
		// whitespace and length rules (witnesses "\t" and "#") until the host states a
		// dominance edge for every such pair; and even admitted only in its own context
		// it cannot drive stepping, because skip rules join every context and one
		// speculative line-comment skip runs past the closer the content still needs.
		// So the consumer steps content by byte arithmetic and asks the recognizer only
		// the question that needs a recognizer: does a closer start *exactly here*.
		let spec = builder.build();

		let mut contexts: Vec<Vec<LexicalRuleId>> = vec![description_rules.clone()];
		let mut closer_contexts = Vec::with_capacity(closer_rules.len());
		for rule in &closer_rules {
			closer_contexts.push(contexts.len());
			contexts.push(vec![*rule]);
		}
		let plan = ContextualScannerPlan::build_default(&spec, &contexts)
			.map_err(|error| BuildError::Contextual(format!("{error:?}")))?;
		let base = plan
			.context(&description_rules)
			.map_err(|error| BuildError::Contextual(format!("{error:?}")))?;
		let closers = closer_contexts
			.iter()
			.map(|&index| {
				plan.context(&contexts[index])
					.map_err(|error| BuildError::Contextual(format!("{error:?}")))
			})
			.collect::<Result<Vec<_>, _>>()?;
		Ok(Self { language, plan, base, closers, string_terminal })
	}

	/// Returns the closer context for `level`, or `None` when the consumer did not
	/// remember that delimiter count for this source.
	pub fn closer_context(&self, level: usize) -> Option<&pyglot::lex::ContextHandle> {
		self.closers.get(level)
	}

	/// Acquires every token of `text`. Acquisition stops at a lexical failure: an
	/// unremembered delimiter level surfaces as a failure at the opener's own span,
	/// which is why the source's levels are discovered before the plan is built.
	pub fn acquire(&self, text: &str) -> Vec<AcquiredToken> {
		let mut source = self.source(text);
		let mut tokens = Vec::new();
		loop {
			match source.peek() {
				Some(terminal) => {
					let span = source.token_span().expect("a present token has a span");
					tokens.push(AcquiredToken { terminal: terminal.name().to_string(), start: span.start, end: span.end });
					source.bump();
				},
				None => return tokens,
			}
		}
	}

	/// Parses `text` through the real ELR(1) parser over the acquired token stream.
	///
	/// This is the point of the crate: the inputs the description rejects as coverage
	/// gaps parse here, with global spans, because the delimiter count is remembered
	/// host-side and the closer is still decided by the generated recognizer.
	pub fn parse(&self, text: &str) -> Result<Vec<AcquiredToken>, ParseError> {
		let mut source = self.source(text);
		self.language
			.parser()
			.parse(&mut source)
			.map_err(|failure| ParseError { failure, tokens: source.committed.clone() })?;
		Ok(source.committed)
	}

	/// Creates an acquiring [`TokenSource`] over `text` at byte offset zero.
	pub fn source<'a>(&'a self, text: &'a str) -> LongBracketSource<'a> {
		LongBracketSource { acquirer: self, text, cursor: 0, committed: Vec::new() }
	}
}

/// A parse failure together with the tokens acquired before it.
#[derive(Debug)]
pub struct ParseError {
	pub failure: ParseFailure,
	pub tokens: Vec<AcquiredToken>,
}

/// The acquiring [`TokenSource`]: pure lookahead, effectful `bump`.
pub struct LongBracketSource<'a> {
	acquirer: &'a LongBracketAcquirer,
	text: &'a str,
	/// Committed byte cursor. It only ever moves forward past committed spans.
	cursor: usize,
	/// Evidence for the "no silent re-tokenization" test.
	pub committed: Vec<AcquiredToken>,
}

impl LongBracketSource<'_> {
	/// The committed cursor: the explicit lexical continuation identity.
	pub fn cursor(&self) -> usize {
		self.cursor
	}

	/// The lookahead token and its global span, or `None` with its cause.
	///
	/// Pure: repeated calls at the same cursor are the only way the parser looks
	/// ahead, and none of them moves `cursor`.
	fn lookahead(&self) -> Result<Option<(TerminalSymbol, TargetSpan)>, NoTokenCause> {
		if self.cursor >= self.text.len() {
			return Ok(None);
		}
		let scanner = ContextualScanner::new(self.text, &self.acquirer.plan);
		if let Some(level) = opener_level(self.text, self.cursor) {
			return self.acquire_bracket(&scanner, level, self.cursor).map(|span| Some((self.acquirer.string_terminal.clone(), span)));
		}
		match scanner.request(&self.acquirer.base, self.cursor) {
			Ok(ContextualRequest::Token(proposal)) => {
				// `request` skips whitespace internally, so the token start it reports,
				// not the raw cursor, is where an opener can begin. The skipped prefix is
				// not part of the token, so acquisition re-anchors there: in
				// `local a = [[x]]` the opener sits two bytes past the committed cursor.
				if proposal.span().start > self.cursor {
					if let Some(level) = opener_level(self.text, proposal.span().start) {
						return self
							.acquire_bracket(&scanner, level, proposal.span().start)
							.map(|span| Some((self.acquirer.string_terminal.clone(), span)));
					}
				}
				Ok(Some((proposal.terminal().clone(), TargetSpan { start: proposal.span().start, end: proposal.span().end })))
			},
			Ok(ContextualRequest::Eof) => Ok(None),
			// A base-context failure is reported at the offending scalar, which is what
			// the description's own lexical diagnostics do.
			Ok(ContextualRequest::Failure(failure)) => {
				Err(NoTokenCause::LexicalFailure { span: Some(TargetSpan { start: failure.span.start, end: failure.span.end }) })
			},
			// A request error is a protocol violation (invalid cursor/context), never a
			// token: report it as a lexical failure at the cursor so the parser's
			// diagnostic points at the committed position instead of guessing.
			Err(_) => Err(NoTokenCause::LexicalFailure { span: Some(TargetSpan { start: self.cursor, end: self.cursor }) }),
		}
	}

	/// Acquires the long bracket whose opener starts at `anchor` at delimiter `level`.
	fn acquire_bracket(
		&self,
		scanner: &ContextualScanner<'_, '_>,
		level: usize,
		anchor: usize,
	) -> Result<TargetSpan, NoTokenCause> {
		let closer_context = self.acquirer.closer_context(level).ok_or(NoTokenCause::LexicalFailure {
			span: Some(TargetSpan { start: anchor, end: anchor + level + 2 }),
		})?;
		self.acquire_long_bracket(scanner, closer_context, level, anchor)
	}

	/// Walks content one scalar at a time until a closer starts *exactly* at the
	/// stepping cursor, then returns the whole long-bracket span from the opener.
	///
	/// A closer proposal that starts later than the cursor has passed through skipped
	/// input (skip rules participate in every context and cannot be excluded), so it
	/// is not trusted: stepping continues one scalar past the cursor instead.
	fn acquire_long_bracket(
		&self,
		scanner: &ContextualScanner<'_, '_>,
		closer_context: &pyglot::lex::ContextHandle,
		level: usize,
		start: usize,
	) -> Result<TargetSpan, NoTokenCause> {
		let mut cursor = start + level + 2;
		if cursor > self.text.len() {
			return Err(NoTokenCause::LexicalFailure { span: Some(TargetSpan { start, end: self.text.len() }) });
		}
		loop {
			match scanner.request(closer_context, cursor) {
				Ok(ContextualRequest::Token(proposal))
					if proposal.span().start == cursor =>
				{
					return Ok(TargetSpan { start, end: proposal.span().end });
				},
					// `Eof`, `Failure` and a proposal that starts later than the cursor all
				// mean the same thing here: no closer starts at this byte. `Eof` in
				// particular follows *speculative* skips, so it does not mean end of
				// content — a comment inside the content would otherwise end the bracket.
				_ => {},
			}
			// Byte-step one scalar. Termination is decided by byte position, never by a
			// request outcome, for the same reason.
			cursor += scalar_len(self.text, cursor);
			if cursor > self.text.len() {
				return Err(NoTokenCause::LexicalFailure { span: Some(TargetSpan { start, end: self.text.len() }) });
			}
		}
	}
}

/// The acquire/commit boundary as the parser sees it.
///
/// `peek`, `token_span`, `eof_location` and `no_token_cause` are pure re-derivations
/// of the lookahead at the committed cursor; `bump` is the only operation that moves
/// the cursor, and it moves it past the acquired span so the acquired token is never
/// re-tokenized.
impl TokenSource for LongBracketSource<'_> {
	fn peek(&self) -> Option<TerminalSymbol> {
		self.lookahead().ok().flatten().map(|(terminal, _)| terminal)
	}

	fn bump(&mut self) {
		if let Ok(Some((terminal, span))) = self.lookahead() {
			self.committed.push(AcquiredToken { terminal: terminal.name().to_string(), start: span.start, end: span.end });
			self.cursor = span.end;
		}
	}

	fn token_span(&self) -> Option<TargetSpan> {
		self.lookahead().ok().flatten().map(|(_, span)| span)
	}

	fn eof_location(&self) -> Option<TargetSpan> {
		self.lookahead().ok().flatten().is_none().then(|| TargetSpan { start: self.cursor, end: self.cursor })
	}

	fn no_token_cause(&self) -> NoTokenCause {
		match self.lookahead() {
			Ok(Some(_)) | Ok(None) => NoTokenCause::EndOfInput,
			Err(cause) => cause,
		}
	}
}

/// Reads the delimiter level of a long-bracket opener at `cursor`, or `None` when the
/// bytes there do not form one. This is host-side memory of the count: the description
/// cannot carry it, and the recognizer never sees it.
pub fn opener_level(text: &str, cursor: usize) -> Option<usize> {
	// Direct byte indexing, not iterator `last()`: `Bytes::last()` runs to the end of
	// the source, which silently reports every opener as absent.
	let bytes = text.as_bytes();
	if bytes.get(cursor)? != &b'[' {
		return None;
	}
	let mut index = cursor + 1;
	let mut level = 0;
	while bytes.get(index)? == &b'=' {
		level += 1;
		index += 1;
	}
	(bytes.get(index)? == &b'[').then_some(level)
}

/// Discovers the delimiter levels used by a whole source snapshot.
///
/// The consumer is file-scoped, so the level set can be remembered before the plan is
/// built. A *streaming* consumer cannot: the core admits contexts only at plan
/// construction (`ContextualScannerPlan::context` rejects an unadmitted set), which is
/// the measured contract gap this crate reports rather than works around.
pub fn discover_levels(text: &str) -> Vec<usize> {
	let mut levels = Vec::new();
	for cursor in 0..text.len() {
		if !text.is_char_boundary(cursor) {
			continue;
		}
		if let Some(level) = opener_level(text, cursor) {
			if !levels.contains(&level) {
				levels.push(level);
			}
		}
	}
	levels.sort_unstable();
	levels
}

/// Byte length of the scalar starting at `cursor` (at least one).
fn scalar_len(text: &str, cursor: usize) -> usize {
	text[cursor..].chars().next().map_or(1, |ch| ch.len_utf8())
}

/// Returns the authored terminal symbol named `name`, if some rule emits it.
fn terminal_of(spec: &LexicalSpec, name: &str) -> Option<TerminalSymbol> {
	spec.rules().iter().find_map(|rule| match &rule.disposition {
		Disposition::Emit(terminal) if terminal.name() == name => Some(terminal.clone()),
		_ => None,
	})
}

