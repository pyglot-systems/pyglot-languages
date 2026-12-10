//! Evidence that the declared long-bracket coverage gaps are acquisition gaps: the
//! same inputs parse through the pinned ELR(1) parser once the delimiter count is
//! remembered host-side, with exact global spans.

use std::fs;
use std::path::{Path, PathBuf};

use lua_long_bracket::{LongBracketAcquirer, discover_levels, opener_level};
use pyglot::lex::GlobalScannerPlan;
use pyglot::lexer_source;
use pyglot::lex::GlobalScanner;
use pyglot::pilot::types::TokenSource as _;
use pyglot::pilot::types::NoTokenCause;

fn description_dir() -> PathBuf {
	Path::new(env!("CARGO_MANIFEST_DIR")).join("../../languages/lua-5.4-expanded")
}

fn description() -> (String, String) {
	let dir = description_dir();
	let grammar =
		fs::read_to_string(dir.join("grammar.pyglot")).expect("description grammar is readable");
	let lexer = fs::read_to_string(dir.join("lexer.lex")).expect("description lexer is readable");
	(grammar, lexer)
}

/// Builds an acquirer remembering exactly the delimiter levels `text` uses.
fn acquirer_for(text: &str) -> LongBracketAcquirer {
	let (grammar, lexer) = description();
	LongBracketAcquirer::build(&grammar, &lexer, &discover_levels(text))
		.unwrap_or_else(|error| panic!("plan build failed: {error:?}"))
}

fn fixture(name: &str) -> String {
	fs::read_to_string(description_dir().join("fixtures/unsupported").join(name))
		.expect("declared gap fixture is readable")
}

/// The exact byte span of the long bracket opening at `open_at`, closing at the
/// **first** closer of the same level — the rule the description cannot express.
fn bracket_span(text: &str, open_at: usize, level: usize) -> (usize, usize) {
	let delimiter = "=".repeat(level);
	let closer = format!("]{delimiter}]");
	let content_start = open_at + 2 + delimiter.len();
	let close_at = text[content_start..].find(&closer).expect("fixture contains a closer");
	(open_at, content_start + close_at + closer.len())
}

#[test]
fn gap_fixture_long_bracket_parses_through_the_real_parser() {
	let text = fixture("long-bracket-string.lua");
	let levels = discover_levels(&text);
	assert!(!levels.is_empty(), "the gap fixture uses a long bracket");
	let parsed = acquirer_for(&text).parse(&text).expect("gap fixture parses once the level is remembered");
	assert!(!parsed.is_empty(), "the parse consumed acquired tokens");
}

/// The first long-bracket opener in `text` and its delimiter level.
fn first_opener(text: &str) -> Option<(usize, usize)> {
	(0..text.len()).filter(|&at| text.is_char_boundary(at)).find_map(|at| opener_level(text, at).map(|level| (at, level)))
}

#[test]
fn acquired_long_bracket_spans_are_exact_and_global() {
	let text = fixture("long-bracket-string.lua");
	let tokens = acquirer_for(&text).acquire(&text);
	let (open_at, level) = first_opener(&text).expect("the gap fixture opens a long bracket");
	let expected = bracket_span(&text, open_at, level);
	let acquired: Vec<_> = tokens
		.iter()
		.filter(|token| token.terminal == "STRING")
		.map(|token| (token.start, token.end))
		.collect();
	assert_eq!(acquired, vec![expected], "one STRING token per long bracket, at global offsets");
}

#[test]
fn adjacent_level_zero_long_brackets_stay_separate_tokens() {
	let text = "local a = [[one]]\nlocal b = [[two]]\n";
	let tokens = acquirer_for(text).acquire(text);
	let strings: Vec<_> = tokens
		.iter()
		.filter(|token| token.terminal == "STRING")
		.map(|token| (token.start, token.end))
		.collect();
	// A bounded pattern merged these into one token spanning 10..35, swallowing the
	// statement boundary; the remembered-level acquisition keeps them apart.
	assert_eq!(strings, vec![(10, 17), (28, 35)]);
	let locals = tokens.iter().filter(|token| token.terminal == "LOCAL").count();
	assert_eq!(locals, 2, "the statement boundary between the two long strings survives");
}

#[test]
fn near_miss_closer_is_content_not_a_boundary() {
	let text = "local s = [=[ a ]] b ]=]\nprint(s)\n";
	let tokens = acquirer_for(text).acquire(text);
	let strings: Vec<_> = tokens
		.iter()
		.filter(|token| token.terminal == "STRING")
		.map(|token| (token.start, token.end))
		.collect();
	assert_eq!(strings, vec![(10, 24)], "a level-0 closer inside level-1 content is content");
}

#[test]
fn comment_marker_inside_content_does_not_move_the_closer() {
	// `--` starts a comment anywhere else in this description; inside a long bracket it
	// is content. The consumer only trusts a closer that begins exactly at the stepping
	// cursor, because skip rules participate in every context and would otherwise
	// swallow the closer on that line.
	let text = "local c = [[ -- not a comment ]] local d = 1\n";
	let tokens = acquirer_for(text).acquire(text);
	let strings: Vec<_> = tokens
		.iter()
		.filter(|token| token.terminal == "STRING")
		.map(|token| (token.start, token.end))
		.collect();
	assert_eq!(strings, vec![(10, 32)]);
}

#[test]
fn unremembered_level_stops_acquisition_at_the_opener() {
	let text = "local x = [==[deep]==]\n";
	let (grammar, lexer) = description();
	// Deliberately remember only level 0, as a plan built for the wrong source would.
	let acquirer = LongBracketAcquirer::build(&grammar, &lexer, &[0]).expect("plan builds");
	let mut source = acquirer.source(text);
	while source.peek().is_some() {
		source.bump();
	}
	// The cursor is the end of the last committed token — the space before the opener
	// is not committed — while the failure span below carries the opener's own bytes.
	assert_eq!(source.cursor(), 9, "everything before the unremembered opener is committed");
	assert_eq!(
		source.no_token_cause(),
		NoTokenCause::LexicalFailure { span: Some(pyglot::pilot::TargetSpan { start: 10, end: 14 }) },
		"the refusal points at the opener bytes, not at a fabricated token"
	);
}

#[test]
fn repeated_lookahead_never_advances_the_cursor() {
	// `TokenSource::peek` takes `&self`, so a stateful acquisition consumer must keep
	// its acquisition pure: repeated lookahead at one cursor is idempotent and only
	// `bump` moves the cursor.
	let text = "local s = [=[ a ]] b ]=]\n";
	let acquirer = acquirer_for(text);
	let mut source = acquirer.source(text);
	let mut acquired = Vec::new();
	while let Some(terminal) = source.peek() {
		let span = source.token_span().expect("a token has a span");
		let cursor_before = source.cursor();
		for _ in 0..3 {
			assert_eq!(source.peek().unwrap().name(), terminal.name(), "lookahead is repeatable");
			assert_eq!(source.token_span().unwrap(), span, "and its span is stable");
			assert_eq!(source.cursor(), cursor_before, "and it never advances the cursor");
		}
		acquired.push((terminal.name().to_string(), span.start, span.end));
		source.bump();
		assert_eq!(source.cursor(), span.end, "bump is the only consumption step");
	}
	assert!(acquired.contains(&("STRING".to_string(), 10, 24)), "{acquired:?}");
	// The stream ends at the last committed token, one byte short of the source: the
	// trailing newline is whitespace the core skips inside `request`, and `Eof` carries
	// neither a position nor a skip trace, so a contextual-acquisition consumer cannot
	// report the post-whitespace EOF position its `eof_location` contract promises.
	assert_eq!(source.cursor(), 24, "EOF is reported at the last committed position");
}

#[test]
fn committed_spans_are_ordered_and_never_re_derived() {
	let text = "local a = [[one]] local b = [=[ two ]] three ]=] local c = 3\n";
	let tokens = acquirer_for(text).acquire(&text);
	let mut previous_end = 0;
	for token in &tokens {
		assert!(token.start >= previous_end, "tokens never overlap: {tokens:?}");
		assert!(token.end > token.start, "tokens make progress");
		previous_end = token.end;
	}
	assert!(tokens.iter().any(|token| (token.start, token.end) == (28, 48)), "level-1 bracket with a level-0 closer inside: {tokens:?}");
}

#[test]
fn sources_without_long_brackets_scan_exactly_like_the_pinned_scanner() {
	// The consumer must not perturb ordinary recognition: same terminals, same spans.
	let path = description_dir().join("fixtures/valid/functions-calls-and-tables.lua");
	let text = fs::read_to_string(path).expect("valid fixture is readable");
	assert!(!text.contains("[["), "this fixture must stay long-bracket free for the comparison");
	let (grammar, lexer_text) = description();
	let spec = lexer_source::parse(&lexer_text).expect("description lexer compiles");
	let plan = GlobalScannerPlan::build_default(&spec).expect("description scanner plan builds");
	let mut reference = GlobalScanner::new(&text, &plan);
	let mut expected = Vec::new();
	while let Some(token) = reference.peek() {
		let span = reference.token_span().expect("reference span");
		expected.push((token.name().to_string(), span.start, span.end));
		reference.bump();
	}
	let acquirer = LongBracketAcquirer::build(&grammar, &lexer_text, &discover_levels(&text))
		.expect("plan builds");
	let acquired = acquirer.acquire(&text);
	let actual: Vec<_> =
		acquired.iter().map(|token| (token.terminal.clone(), token.start, token.end)).collect();
	assert_eq!(actual, expected, "no silent re-tokenization outside the acquired family");
}

#[test]
fn discovered_levels_are_the_delimiter_counts_present_in_the_source() {
	let text = "local x = [==[ a ]==] .. [=[ b ]=] .. [[ c ]]";
	assert_eq!(discover_levels(text), vec![0, 1, 2]);
}

#[test]
fn unterminated_long_bracket_fails_without_swallowing_the_rest_of_the_source() {
	// The common malformed case: an opener with no closer at all. The failure must be
	// acquisition-local - it names where the bracket started - and must not quietly turn
	// the remainder of the file into one string token.
	let text = "local a = [[ content\nlocal b = 1\n";
	let acquirer = acquirer_for(text);
	let error = acquirer.parse(text).expect_err("an unterminated long bracket is not valid input");
	assert!(!error.tokens.iter().any(|token| token.terminal == "STRING"), "no STRING may be committed: {:?}", error.tokens);
	let last = error.tokens.last().expect("the tokens before the opener are committed");
	assert_eq!((last.terminal.as_str(), last.start, last.end), ("ASSIGN", 8, 9));
	let mut source = acquirer.source(text);
	while source.peek().is_some() {
		source.bump();
	}
	assert_eq!(
		source.no_token_cause(),
		NoTokenCause::LexicalFailure { span: Some(pyglot::pilot::TargetSpan { start: 10, end: text.len() }) },
		"the failure names the bracket rather than a guessed position"
	);
}

#[test]
fn multibyte_content_is_stepped_by_whole_scalars() {
	// Content stepping is byte arithmetic, so a cursor landing inside a multi-byte
	// scalar would panic on the next slice. Whole-scalar stepping is what keeps it on a
	// boundary, and the closer after the scalars must still be found at its own byte.
	let text = "local s = [[ \u{e9} \u{1f600} ]] more\n";
	let acquirer = acquirer_for(text);
	let tokens = acquirer.acquire(text);
	let string = tokens.iter().find(|token| token.terminal == "STRING").expect("one STRING token");
	assert_eq!(
		(string.start, string.end),
		bracket_span(text, 10, 0),
		"the closer after multi-byte content ends the token at its own byte"
	);
	assert_eq!(&text[string.start..string.end], "[[ \u{e9} \u{1f600} ]]");
}
