#!/usr/bin/env python3
"""Static validator for the language description collection.

Standard library only, on purpose: this must run in a fresh checkout, in a consumer's
vendor copy and in CI without a build step or a dependency resolution.

It checks the *contract* around a description, which nothing else checks end to end:

* layout and required files per language directory,
* ``language.json`` schema, value domains, identity uniqueness and promotion rule,
* corpus manifest schema (mirroring the ``pyglot-lab`` runner, which rejects unknown
  fields), unique case names, the valid/invalid assertion shape and the
  failure-category vocabulary -- including the rule that ``internal`` and
  ``parse_conflict`` never belong in a conformance corpus,
* the description entry form: exactly one combined ``language`` source or a split
  ``grammar`` + ``lexer`` pair, agreed between the manifest and its runner manifests,
* every referenced path is an existing regular file inside its own description
  directory (no traversal, no symlink escape),
* declared lexical capabilities versus the raw regexes actually present,
* license files and the NOTICE covering every manifest license expression,
* the per-language README sections a consumer needs to trust the description,
* and that no internal coordination or host-path text leaked into public content.

It deliberately does NOT parse grammars, run scanners or compare against oracles:
recognition behaviour belongs to ``pyglot-lab corpus`` and
``scripts/check_json_oracle.py``.

The reported total is a diagnostic over the files actually on disk -- the public-text
scan walks ``docs/*.md`` including the generated ``capability-matrix.md`` -- so the same
revision can legitimately report different totals depending on generated artifacts
present in the checkout. ``0 failed`` is the invariant to script against, never an
exact total.

Exit status: 0 when every check passes, 1 otherwise.
"""

from __future__ import annotations

import fnmatch
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES_DIR = ROOT / "languages"

# Mirror of the lab corpus runner's vocabulary (crates/pyglot-lab/src/corpus.rs).
FAILURE_KINDS = ["unexpected_token", "early_eof", "lexical_failure", "parse_conflict", "internal"]
# A conformance corpus must never assert these: an internal error, budget exhaustion or
# grammar-generation conflict is not a legitimate rejection of a source-language input.
FORBIDDEN_FAILURE_KINDS = {"internal", "parse_conflict"}

MANIFEST = "language.json"
CORPUS = "corpus.json"
# The two description entry forms a manifest may name, mirroring the runner's
# corpus contract: one combined `language` source (a section-marked file whose
# lexer section carries the lexical rules) or a split `grammar` + `lexer` pair.
# A description directory's entry form is validated exactly once, in
# validate_manifest; corpus and gap manifests must use the same one.
LANGUAGE = "language.pyglot"
GRAMMAR = "grammar.pyglot"
LEXER = "lexer.lex"
README = "README.md"

REQUIRED_MANIFEST_FIELDS = [
    "schema_version", "id", "language", "language_version", "profile", "default",
    "subset_status", "subset_scope", "status", "entry", "corpus", "coverage",
    "covered_constructs", "known_unsupported", "provenance", "license",
    "test_corpus", "independent_comparison", "consumers",
]
SUBSET_STATUSES = {"full", "full-for-profile", "subset"}
# `candidate` is the rung between experimental and usable: content complete with corpus
# and independent comparison, but not yet consumed outside this repository.
STATUSES = {"experimental", "candidate", "usable", "maintained"}
LICENSE_EXPRESSIONS = {"MIT", "Apache-2.0", "MIT OR Apache-2.0", "Apache-2.0 OR MIT"}
RAW_REGEX_CAPABILITY = "lexer-source.raw-regex"
REQUIRED_README_SECTIONS = [
    "Consuming this description",
    "Covered constructs",
    "Known unsupported",
    "Lexical capability gaps",
    "Corpus",
    "Independent comparison",
    "Provenance and license",
    "Status",
]
ALLOWED_TOP_LEVEL = {".git", ".jj", ".gitignore", "AGENTS.md", "README.md", "LICENSE-MIT",
                     "LICENSE-APACHE", "NOTICE", ".github", "consumers", "docs", "languages", "scripts", "tools"}
# SPDX id -> the license-text file name this repository uses for it.
LICENSE_FILES = {"MIT": "LICENSE-MIT", "Apache-2.0": "LICENSE-APACHE"}
CASE_FIELDS = {"name", "input", "accepted", "failure_kind", "span"}
# A description that declares part of its language out of scope names the runner manifest
# holding those cases, the directory they live in, and why they are gaps rather than invalid
# inputs. See validate_coverage_gaps for the claim this separation preserves.
GAP_DECLARATION_FIELDS = {"manifest", "fixture_directory", "note"}
MANIFEST_PATH_FIELDS = [("corpus",), ("coverage",)]
# Capability matrix: a generated view (docs/capability-matrix.md) over two evidence
# sources — docs/capability-vocabulary.json (the capability requirements) and each
# manifest's optional capability_evidence array (the measured facts). The validator
# keeps both well-formed and the view from drifting; it does not restate the matrix.
CAPABILITY_VOCABULARY = Path("docs") / "capability-vocabulary.json"
CAPABILITY_MATRIX_DOC = Path("docs") / "capability-matrix.md"
CAPABILITY_MATRIX_GENERATOR = "generate_capability_matrix.py"
# Keep in sync with STATUS_SHORT in scripts/generate_capability_matrix.py. "unknown"
# is intentionally absent: no evidence is the absence of an entry (the "—" cell).
CAPABILITY_STATUSES = {"implemented", "observed-gap", "declared-limitation",
                       "unmeasured-omission", "not-applicable"}
CAPABILITY_EVIDENCE_FIELDS = {"id", "construct", "status", "evidence", "scope", "note"}
REQUIRED_CAPABILITY_EVIDENCE_FIELDS = {"id", "construct", "status", "evidence", "scope"}
# Sibling manifests whose case names a capability_evidence evidence reference may pin.
CAPABILITY_EVIDENCE_MANIFESTS = {CORPUS, "coverage-gaps.json", "resource-policy.json"}
# Internal coordination and host layout must never appear in a published description.
FORBIDDEN_PUBLIC_TEXT = ["_agent-workspaces", "Downloads/", "/home/", "pyglot-language-inventory",
                         "campaign", "coordinator", "agent-workspace"]

failures: list[str] = []
checks = 0


def check(condition: bool, description: str) -> bool:
    """Record one check and report its outcome immediately."""
    global checks
    checks += 1
    if not condition:
        failures.append(description)
        print(f"FAIL  {description}")
    return condition


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def inside(directory: Path, target: Path) -> bool:
    """True when `target` resolves inside `directory` (symlinks are resolved first)."""
    try:
        Path(target).resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def raw_regex_rules(text: str) -> list[str]:
    """Rule names whose pattern contains a raw `/.../` regex.

    Quoted literals and `#` comments are stripped first so that a literal `/` (JSON's
    solidus escape) or a slash inside prose is not mistaken for a raw regex delimiter.
    """
    rules = []
    for line in text.splitlines():
        line = re.sub(r"#.*$", "", line)
        line = re.sub(r'"(?:\\.|[^"\\])*"', "''", line)
        match = re.match(r"\s*(?:fragment\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if match and "/" in line.split("=", 1)[1]:
            rules.append(match.group(1))
    return rules


def validate_path(language_dir: Path, value: object, where: str) -> bool:
    """A manifest/corpus path must be relative, traversal-free and a real file inside the directory."""
    if not isinstance(value, str) or not value:
        return check(False, f"{where}: must be a non-empty relative path (got {value!r})")
    if value.startswith("/") or ".." in Path(value).parts:
        return check(False, f"{where}: must be traversal-free and manifest-contained (got {value!r})")
    target = language_dir / value
    if target.is_symlink():
        return check(False, f"{where}: symlinks are not allowed ({value})")
    if not target.is_file():
        return check(False, f"{where}: referenced file does not exist ({value})")
    return check(inside(language_dir, target), f"{where}: {value} resolves inside its description directory")


def validate_manifest(language_dir: Path) -> dict | None:
    manifest_path = language_dir / MANIFEST
    if not check(manifest_path.is_file(), f"{rel(language_dir)}: {MANIFEST} present"):
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        check(False, f"{rel(manifest_path)}: parses as JSON ({error})")
        return None
    where = rel(manifest_path)

    missing = [field for field in REQUIRED_MANIFEST_FIELDS if field not in manifest]
    check(not missing, f"{where}: required fields present (missing {missing})")
    if missing:
        return None

    check(manifest["schema_version"] == 1, f"{where}: schema_version is 1")
    check(manifest["id"] == language_dir.name, f"{where}: id matches the directory name ({manifest['id']})")
    check(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", manifest["id"]) is not None,
          f"{where}: id is a lowercase directory-safe slug")
    for field in ("language", "language_version", "profile"):
        check(isinstance(manifest[field], str) and manifest[field].strip() != "",
              f"{where}: {field} is a non-empty string")
    check(isinstance(manifest["default"], bool), f"{where}: default is a boolean")
    check(manifest["subset_status"] in SUBSET_STATUSES,
          f"{where}: subset_status in {sorted(SUBSET_STATUSES)} (got {manifest['subset_status']!r})")
    check(isinstance(manifest["subset_scope"], str) and manifest["subset_scope"].strip() != "",
          f"{where}: subset_scope states the profile scope in words")
    check(manifest["status"] in STATUSES, f"{where}: status in {sorted(STATUSES)} (got {manifest['status']!r})")
    for field in ("covered_constructs", "known_unsupported"):
        value = manifest[field]
        ok = isinstance(value, list) and value and all(isinstance(item, str) and item.strip() for item in value)
        check(ok, f"{where}: {field} is a non-empty list of non-empty strings")
    if manifest["subset_status"] != "full":
        check(len(manifest["known_unsupported"]) > 0 and manifest["subset_scope"].strip() != "",
              f"{where}: non-full profile states its scope and its unsupported behaviour")
    check(manifest["license"] in LICENSE_EXPRESSIONS,
          f"{where}: license is a known expression (got {manifest['license']!r})")

    validate_entry(language_dir, manifest, where)
    for spec in MANIFEST_PATH_FIELDS:
        if len(spec) == 2:
            group, field = spec
            value = manifest.get(group, {}).get(field) if isinstance(manifest.get(group), dict) else None
            validate_path(language_dir, value, f"{where}: {group}.{field}")
        else:
            (key,) = spec
            validate_path(language_dir, manifest.get(key), f"{where}: {key}")

    capabilities = manifest.get("required_capabilities", [])
    check(isinstance(capabilities, list)
          and all(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", item) for item in capabilities),
          f"{where}: required_capabilities is a list of dotted-lowercase capability names")

    provenance = manifest["provenance"]
    for field in ("origin", "third_party", "spec_references"):
        present = field in provenance and provenance[field]
        check(bool(present), f"{where}: provenance.{field} is stated")
    check(isinstance(provenance.get("spec_references"), list),
          f"{where}: provenance.spec_references is a list")

    consumers = manifest["consumers"]
    check(isinstance(consumers.get("known"), list) and isinstance(consumers.get("planned"), list),
          f"{where}: consumers.known and consumers.planned are lists")
    # Promotion rule: `maintained` claims external consumption, so it cannot be granted
    # while no external consumer actually selects this description.
    if manifest["status"] == "maintained":
        check(len(consumers.get("known", [])) > 0,
              f"{where}: status=maintained requires at least one known consumer")

    comparison = manifest["independent_comparison"]
    check(isinstance(comparison.get("method"), str) and comparison["method"].strip() != "",
          f"{where}: independent_comparison.method names the comparison")
    check(isinstance(comparison.get("oracles"), list) and len(comparison["oracles"]) > 0,
          f"{where}: independent_comparison.oracles is non-empty")
    return manifest


def validate_entry(language_dir: Path, manifest: dict, where: str) -> dict | None:
    """The description entry is exactly one combined source or one split pair.

    The runner refuses mixed or empty entries as ``corpus_format`` errors rather than
    silently prioritising one form, so an entry that names both forms would make the
    description loadable by the validator's checks but not by the tool that produces
    the corpus evidence. Returns the entry's path fields (key -> value) for the
    per-manifest agreement checks, or None when the entry is malformed.
    """
    entry = manifest.get("entry")
    if not check(isinstance(entry, dict), f"{where}: entry is an object"):
        return None
    combined, split = "language" in entry, {"grammar", "lexer"} <= set(entry)
    unknown = set(entry) - {"language", "grammar", "lexer"}
    check(not unknown, f"{where}: entry names no unknown fields (found {sorted(unknown)})")
    if not check(combined != split, f"{where}: entry names exactly one description form "
                                    f"(combined `language` or the split `grammar` + `lexer` pair; got {sorted(entry)})"):
        return None
    fields = {"language": entry["language"]} if combined else {key: entry[key] for key in ("grammar", "lexer")}
    for key, value in fields.items():
        validate_path(language_dir, value, f"{where}: entry.{key}")
    return fields


def validate_corpus(language_dir: Path, manifest: dict) -> None:
    corpus_path = language_dir / CORPUS
    where = rel(corpus_path)
    if not check(corpus_path.is_file(), f"{where}: present"):
        return
    try:
        corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        check(False, f"{where}: parses as JSON ({error})")
        return

    # The runner uses serde deny_unknown_fields: an unknown key is a hard error there, so
    # an unknown key here is a contract violation rather than a warning. The description
    # keys must use the manifest's entry form — one combined `language` or the split
    # `grammar` + `lexer` pair — and name exactly the files the manifest declares.
    combined = "language" in manifest["entry"]
    expected_keys = {"language", "cases"} if combined else {"grammar", "lexer", "cases"}
    check(set(corpus) == expected_keys,
          f"{where}: keys are exactly {sorted(expected_keys)} (got {sorted(corpus)})")
    for key in expected_keys - {"cases"}:
        check(corpus.get(key) == manifest["entry"][key],
              f"{where}: {key} agrees with the manifest entry")
        validate_path(language_dir, corpus.get(key), f"{where}: {key}")

    cases = corpus.get("cases")
    if not check(isinstance(cases, list) and len(cases) > 0, f"{where}: cases is a non-empty list"):
        return

    names, valid_count, invalid_count, kinds = [], 0, 0, set()
    for index, case in enumerate(cases):
        label = f"{where}: case[{index}]"
        if not check(isinstance(case, dict), f"{label}: is an object"):
            continue
        unknown = set(case) - CASE_FIELDS
        check(not unknown, f"{label}: no unknown fields (found {sorted(unknown)})")
        check({"name", "input", "accepted"} <= set(case), f"{label}: name, input, accepted present")
        if not {"name", "input", "accepted"} <= set(case):
            continue
        name, accepted = case["name"], case["accepted"]
        names.append(name)
        check(isinstance(name, str) and name.strip() != "", f"{label}: name is non-empty")
        check(isinstance(accepted, bool), f"{label}: accepted is a boolean")
        validate_path(language_dir, case["input"], f"{label} ({name}): input")

        if accepted:
            valid_count += 1
            check("failure_kind" not in case and "span" not in case,
                  f"{label} ({name}): an accepted case carries no failure_kind or span")
            continue

        invalid_count += 1
        kind = case.get("failure_kind")
        kinds.add(kind)
        check(isinstance(kind, str) and kind in FAILURE_KINDS,
              f"{label} ({name}): failure_kind is in the runner vocabulary (got {kind!r})")
        check(kind not in FORBIDDEN_FAILURE_KINDS,
              f"{label} ({name}): failure_kind is not {sorted(FORBIDDEN_FAILURE_KINDS)}: an "
              "infrastructure or generator failure is never a legitimate rejection")
        span = case.get("span")
        if span is not None:
            ok = (isinstance(span, dict) and set(span) == {"start", "end"}
                  and all(isinstance(v, int) and not isinstance(v, bool) for v in span.values())
                  and 0 <= span["start"] <= span["end"])
            check(ok, f"{label} ({name}): span is {{start,end}} byte offsets with start <= end (got {span!r})")

    check(len(names) == len(set(names)), f"{where}: case names are unique")
    test_corpus = manifest["test_corpus"]
    check(test_corpus.get("manifest") == CORPUS, f"{where}: manifest is named by the description manifest")
    check(test_corpus.get("valid_cases") == valid_count,
          f"{where}: test_corpus.valid_cases ({test_corpus.get('valid_cases')}) == {valid_count} accepted cases")
    check(test_corpus.get("invalid_cases") == invalid_count,
          f"{where}: test_corpus.invalid_cases ({test_corpus.get('invalid_cases')}) == {invalid_count} rejected cases")
    declared = set(test_corpus.get("invalid_failure_categories", []))
    check(declared == kinds - {None},
          f"{where}: test_corpus.invalid_failure_categories matches the corpus ({sorted(declared)} vs {sorted(k for k in kinds if k)})")
    excluded = set(test_corpus.get("excluded_failure_categories", []))
    check(FORBIDDEN_FAILURE_KINDS <= excluded,
          f"{where}: test_corpus.excluded_failure_categories names {sorted(FORBIDDEN_FAILURE_KINDS)}")
    check(invalid_count > 0, f"{where}: the corpus rejects inputs, not only accepts them")


def validate_coverage_gaps(language_dir: Path, manifest: dict) -> None:
    """Validate the declared-unsupported declaration and the runner manifest behind it.

    `coverage_gaps` is optional: a description whose grammar covers its entire profile
    declares none. When present, the separation of claims is enforced structurally. A gap
    case is *valid source-language input that this profile rejects*; a conformance corpus
    case is an input whose validity the corpus itself asserts. Mixing them would let a
    description look conformant by moving real programs into the invalid column, so a gap
    case may not live in `corpus.json`, may not assert `accepted: true`, and may not share
    a fixture file with a conformance case.
    """
    declaration = manifest.get("coverage_gaps")
    unsupported = language_dir / "fixtures" / "unsupported"
    if declaration is None:
        stray = sorted(path.name for path in unsupported.glob("*")) if unsupported.is_dir() else []
        check(not stray, f"{rel(language_dir / MANIFEST)}: fixtures/unsupported/ holds {stray} but the manifest "
                         "declares no coverage_gaps: an unsupported fixture that nothing runs is unverified")
        return

    where = f"{rel(language_dir / MANIFEST)}: coverage_gaps"
    if not check(isinstance(declaration, dict), f"{where}: is an object"):
        return
    check(set(declaration) == GAP_DECLARATION_FIELDS,
          f"{where}: keys are exactly {sorted(GAP_DECLARATION_FIELDS)} (got {sorted(declaration)})")
    note = declaration.get("note")
    check(isinstance(note, str) and len(note.strip()) >= 40,
          f"{where}: note explains why these inputs are gaps rather than invalid inputs")

    gaps_name = declaration.get("manifest")
    if not check(isinstance(gaps_name, str) and gaps_name.endswith(".json"),
                 f"{where}: manifest names a JSON runner manifest (got {gaps_name!r})"):
        return
    check(gaps_name != CORPUS,
          f"{where}: manifest is a separate file from {CORPUS}: gap cases and conformance cases assert different claims")
    if not validate_path(language_dir, gaps_name, f"{where}: manifest"):
        return

    directory = declaration.get("fixture_directory")
    if not check(isinstance(directory, str) and directory and not directory.startswith("/")
                 and ".." not in Path(directory).parts,
                 f"{where}: fixture_directory is a traversal-free relative path (got {directory!r})"):
        return
    directory_path = language_dir / directory
    if not check(directory_path.is_dir() and not directory_path.is_symlink(),
                 f"{where}: fixture_directory exists as a directory ({directory})"):
        return

    gaps_path = language_dir / gaps_name
    try:
        gaps = json.loads(gaps_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        check(False, f"{rel(gaps_path)}: parses as JSON ({error})")
        return
    where = rel(gaps_path)
    combined = "language" in manifest["entry"]
    expected_keys = {"language", "cases"} if combined else {"grammar", "lexer", "cases"}
    check(set(gaps) == expected_keys,
          f"{where}: keys are exactly {sorted(expected_keys)} (got {sorted(gaps)})")
    for key in expected_keys - {"cases"}:
        check(gaps.get(key) == manifest["entry"][key], f"{where}: {key} agrees with the manifest entry")

    cases = gaps.get("cases")
    if not check(isinstance(cases, list) and len(cases) > 0, f"{where}: cases is a non-empty list"):
        return

    conformance_inputs = {(language_dir / case["input"]).resolve()
                          for case in (json.loads((language_dir / CORPUS).read_text(encoding="utf-8"))["cases"]
                                       if (language_dir / CORPUS).is_file() else [])
                          if isinstance(case, dict) and isinstance(case.get("input"), str)}
    names, inputs, kinds = [], [], set()
    for index, case in enumerate(cases):
        label = f"{where}: case[{index}]"
        if not check(isinstance(case, dict), f"{label}: is an object"):
            continue
        unknown = set(case) - CASE_FIELDS
        check(not unknown, f"{label}: no unknown fields (found {sorted(unknown)})")
        if not check({"name", "input", "accepted"} <= set(case), f"{label}: name, input, accepted present"):
            continue
        name = case["name"]
        names.append(name)
        # The claim itself: valid input, rejected here, with the rejection pinned.
        check(case["accepted"] is False,
              f"{label} ({name}): a gap case asserts accepted=false -- a recognised construct belongs in the "
              "conformance corpus, not here")
        kind = case.get("failure_kind")
        kinds.add(kind)
        check(isinstance(kind, str) and kind in FAILURE_KINDS and kind not in FORBIDDEN_FAILURE_KINDS,
              f"{label} ({name}): failure_kind is a rejection category and not {sorted(FORBIDDEN_FAILURE_KINDS)}")
        span = case.get("span")
        check(isinstance(span, dict) and set(span) == {"start", "end"}
              and all(isinstance(v, int) and not isinstance(v, bool) for v in span.values())
              and 0 <= span["start"] <= span["end"],
              f"{label} ({name}): span pins where the gap is observed today")
        if not validate_path(language_dir, case["input"], f"{label} ({name}): input"):
            continue
        resolved = (language_dir / case["input"]).resolve()
        inputs.append(resolved)
        check(inside(directory_path.resolve(), resolved),
              f"{label} ({name}): input lives in fixture_directory {directory}")
        check(resolved not in conformance_inputs,
              f"{label} ({name}): the same fixture is also a conformance-corpus case; a file cannot assert both claims")

    check(len(names) == len(set(names)), f"{where}: case names are unique")
    check(len(inputs) == len(set(inputs)), f"{where}: each gap fixture is referenced once")
    on_disk = {path.resolve() for path in directory_path.rglob("*") if path.is_file()}
    check(set(inputs) == on_disk,
          f"{where}: the gap cases and the files in {directory} are the same set "
          f"(unreferenced {sorted(rel(language_dir / p) for p in on_disk - set(inputs))}, "
          f"missing {sorted(rel(language_dir / p) for p in set(inputs) - on_disk)})")


def validate_readme(language_dir: Path, manifest: dict) -> None:
    readme = language_dir / README
    where = rel(readme)
    if not check(readme.is_file(), f"{where}: present"):
        return
    text = readme.read_text(encoding="utf-8")
    for section in REQUIRED_README_SECTIONS:
        check(re.search(rf"^#+ .*{re.escape(section)}", text, re.MULTILINE) is not None,
              f"{where}: section '{section}' present")
    if RAW_REGEX_CAPABILITY in manifest.get("required_capabilities", []):
        entry = manifest["entry"]
        lexer_file = entry.get("language", entry.get("lexer"))
        gaps = raw_regex_rules((language_dir / lexer_file).read_text(encoding="utf-8"))
        check(len(gaps) > 0 and "Lexical capability gaps" in text,
              f"{where}: raw-regex rules {sorted(gaps)} are justified by a capability-gap section")


def validate_layout_and_licenses(language_dirs: list[Path], licenses: set[str]) -> None:
    for name in ("README.md", "AGENTS.md", "NOTICE"):
        check((ROOT / name).is_file(), f"{name}: present at the repository root")
    unexpected = sorted(p.name for p in ROOT.iterdir() if p.name not in ALLOWED_TOP_LEVEL)
    check(not unexpected, f"repository root: no unexpected entries (found {unexpected})")

    for language_dir in language_dirs:
        for name in (MANIFEST, CORPUS, README):
            check((language_dir / name).is_file(), f"{rel(language_dir)}: {name} present")
        for license_name in licenses:
            check((ROOT / LICENSE_FILES[license_name]).is_file(),
                  f"{LICENSE_FILES[license_name]}: present for license expression {sorted(licenses)}")
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8") if (ROOT / "NOTICE").is_file() else ""
        for license_name in licenses:
            check(license_name in notice, f"NOTICE: mentions {license_name} used by {rel(language_dir)}")


def scan_public_text(language_dirs: list[Path]) -> None:
    public_files = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "NOTICE"]
    public_files += sorted((ROOT / "docs").glob("*.md")) if (ROOT / "docs").is_dir() else []
    for language_dir in language_dirs:
        public_files += [path for path in sorted(language_dir.rglob("*")) if path.is_file()]
    for path in public_files:
        if not path.is_file() or path.suffix not in {".md", ".json", ".pyglot", ".lex", ".py", ".lua", ".txt"}:
            continue
        if path.suffix == ".json" and path.name not in {MANIFEST, CORPUS}:
            continue  # fixture contents are source-language inputs: arbitrary text is expected
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = [token for token in FORBIDDEN_PUBLIC_TEXT if token in text]
        check(not hits, f"{rel(path)}: free of internal coordination and host-path text (found {hits})")


def validate_pin_and_discoverability(language_dirs: list[Path]) -> None:
    """The canonical pin declaration exists and each description is discoverable from the root README.

    AGENTS.md forbids repeating the pinned revision in prose, so the validator is what proves
    the declaration is real and parseable rather than a dangling reference.
    """
    pin = ROOT / "tools" / "pyglot-pin.json"
    if check(pin.is_file(), "tools/pyglot-pin.json: canonical pin declaration present"):
        try:
            data = json.loads(pin.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            check(False, f"tools/pyglot-pin.json: parses as JSON ({error})")
            data = {}
        for section, field in (("runner", "revision"), ("runner", "crate"), ("core", "revision")):
            value = data.get(section, {}).get(field, "")
            check(isinstance(value, str) and value != "", f"tools/pyglot-pin.json: {section}.{field} is declared")
        check(isinstance(data.get("external_oracles"), list) and len(data.get("external_oracles", [])) > 0,
              "tools/pyglot-pin.json: external_oracles is non-empty")
    root_readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
    for language_dir in language_dirs:
        check(language_dir.name in root_readme,
              f"README.md: mentions {language_dir.name} so the description is discoverable from the root")


def validate_consumers() -> None:
    """Consumer crates stay demonstrations pinned to the same core revision as the evidence.

    A consumer is a host-side acquisition driver (see consumers/*/README.md), so its
    dependency declaration must resolve to the same core revision the collection's
    recognition evidence was produced against. `tools/pyglot-pin.json` remains the only
    place a revision is written down: this check compares against it, it does not restate
    it, and a tracked Cargo.lock would be a second declaration and is rejected.
    """
    consumers = ROOT / "consumers"
    if not consumers.is_dir():
        return
    pin = ROOT / "tools" / "pyglot-pin.json"
    core_revision = ""
    if pin.is_file():
        try:
            core_revision = json.loads(pin.read_text(encoding="utf-8")).get("core", {}).get("revision", "")
        except (OSError, json.JSONDecodeError):
            pass
    root_readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
    for consumer in sorted(path for path in consumers.iterdir() if path.is_dir()):
        name = consumer.name
        for required in ("Cargo.toml", "README.md"):
            check((consumer / required).is_file(), f"consumers/{name}: {required} present")
        check(any((consumer / "tests").glob("*.rs")) or (consumer / "src" / "lib.rs").is_file(),
              f"consumers/{name}: carries executable evidence (tests/) rather than prose only")
        manifest = consumer / "Cargo.toml"
        if manifest.is_file():
            text = manifest.read_text(encoding="utf-8")
            declared = re.findall(r'pyglot\s*=\s*\{[^}]*?rev\s*=\s*"([0-9a-f]{7,40})"', text, re.DOTALL)
            check(len(declared) == 1, f"consumers/{name}: declares exactly one pyglot git rev (found {len(declared)})")
            check(bool(declared) and bool(core_revision) and declared[0] == core_revision,
                  f"consumers/{name}: pyglot rev matches tools/pyglot-pin.json core.revision")
        # A build regenerates Cargo.lock locally; what must never happen is it being part
        # of the collection, which would be a second dependency declaration beside the pin.
        lock = consumer / "Cargo.lock"
        if lock.exists():
            patterns = [line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
                        if line.strip() and not line.startswith("#")]
            check(any(fnmatch.fnmatch(f"consumers/{name}/Cargo.lock", pattern) for pattern in patterns),
                  f"consumers/{name}: generated Cargo.lock is ignored rather than tracked")
        check(name in root_readme, f"README.md: mentions consumers/{name} so the demonstration is discoverable")


def load_capability_vocabulary() -> dict | None:
    """Load and structurally check docs/capability-vocabulary.json.

    The vocabulary is the single authority for capability ids, categories and the
    requirement wording the matrix renders. A duplicate id or an unknown category
    would make every cell that names it ambiguous, so both are checked here rather
    than left to the generator (which would only SystemExit at render time).
    """
    path = ROOT / CAPABILITY_VOCABULARY
    if not check(path.is_file(), f"{rel(path)}: capability vocabulary present"):
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        check(False, f"{rel(path)}: parses as JSON ({error})")
        return None
    if not check(isinstance(data, dict) and data.get("schema_version") == 1,
                 f"{rel(path)}: schema_version is 1"):
        return None
    categories = data.get("categories")
    if not check(isinstance(categories, dict) and len(categories) > 0,
                 f"{rel(path)}: categories is a non-empty object"):
        return None
    capabilities = data.get("capabilities")
    if not check(isinstance(capabilities, list) and len(capabilities) > 0,
                 f"{rel(path)}: capabilities is a non-empty list"):
        return None
    ids: list[str] = []
    for index, cap in enumerate(capabilities):
        label = f"{rel(path)} capabilities[{index}]"
        if not check(isinstance(cap, dict), f"{label}: is an object"):
            continue
        check({"id", "category", "requirement"} <= set(cap), f"{label}: id, category, requirement present")
        cap_id = cap.get("id")
        check(isinstance(cap_id, str) and cap_id.strip() != "", f"{label}: id is a non-empty string")
        check(isinstance(cap.get("category"), str) and cap.get("category") in categories,
              f"{label}: category {cap.get('category')!r} is declared")
        check(isinstance(cap.get("requirement"), str) and cap["requirement"].strip() != "",
              f"{label}: requirement states an observable requirement, not an implementation demand")
        if isinstance(cap_id, str):
            ids.append(cap_id)
    check(len(ids) == len(set(ids)), f"{rel(path)}: capability ids are unique")
    return data


def check_capability_evidence_ref(language_dir: Path, ref: object, where: str) -> None:
    """Resolve one capability_evidence evidence reference.

    Two forms. ``<manifest>#<case>`` pins an exact case id in a sibling corpus,
    coverage-gap or resource-policy manifest — the case must exist there. A bare
    relative path (README.md, language.json) names evidence that is prose or a
    whole manifest. Both must resolve inside the description directory: an evidence
    reference that points at nothing is a dangling claim, and one that escapes the
    directory would couple the matrix to host layout.
    """
    if not check(isinstance(ref, str) and ref.strip() != "", f"{where}: is a non-empty string"):
        return
    if "#" in ref:
        name, _, case = ref.partition("#")
        if not check(name in CAPABILITY_EVIDENCE_MANIFESTS,
                     f"{where}: manifest {name!r} is one of {sorted(CAPABILITY_EVIDENCE_MANIFESTS)}"):
            return
        target = language_dir / name
        if not check(target.is_file(), f"{where}: {name} exists"):
            return
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            check(False, f"{where}: {name} parses as JSON ({error})")
            return
        case_names = {c.get("name") for c in data.get("cases", []) if isinstance(c, dict)}
        check(case in case_names, f"{where}: case {case!r} exists in {name}")
    else:
        target = language_dir / ref
        check(target.exists(), f"{where}: path {ref!r} resolves inside the description directory")
        check(inside(language_dir, target), f"{where}: {ref!r} does not escape the description directory")


def validate_capability_evidence(language_dir: Path, manifest: dict, vocab_ids: set[str]) -> None:
    """Check one manifest's optional capability_evidence array.

    Absent is valid (every cell for that profile then renders "—"); present must be
    a list of well-formed entries whose capability id exists in the vocabulary, whose
    status is in the shared status set, whose scope names the version/profile it was
    measured against, and whose evidence references resolve. A not-applicable cell
    must carry a reason, per the collection policy.
    """
    where = f"{rel(language_dir / MANIFEST)} capability_evidence"
    evidence = manifest.get("capability_evidence")
    if evidence is None:
        return
    if not check(isinstance(evidence, list), f"{where}: is a list"):
        return
    for index, entry in enumerate(evidence):
        label = f"{where}[{index}]"
        if not check(isinstance(entry, dict), f"{label}: is an object"):
            continue
        unknown = set(entry) - CAPABILITY_EVIDENCE_FIELDS
        check(not unknown, f"{label}: no unknown fields (found {sorted(unknown)})")
        missing = REQUIRED_CAPABILITY_EVIDENCE_FIELDS - set(entry)
        check(not missing, f"{label}: required fields present (missing {sorted(missing)})")
        cap_id = entry.get("id")
        check(isinstance(cap_id, str) and cap_id in vocab_ids,
              f"{label}: id {cap_id!r} is a vocabulary capability")
        check(isinstance(entry.get("construct"), str) and entry["construct"].strip() != "",
              f"{label}: construct names the construct the fact is about")
        status = entry.get("status")
        check(isinstance(status, str) and status in CAPABILITY_STATUSES,
              f"{label}: status {status!r} is one of {sorted(CAPABILITY_STATUSES)}")
        check(isinstance(entry.get("scope"), str) and entry["scope"].strip() != "",
              f"{label}: scope names the version/profile the fact is measured against")
        if status == "not-applicable":
            check(str(entry.get("note", "")).strip() != "",
                  f"{label}: not-applicable records a reason in note")
        refs = entry.get("evidence")
        if not check(isinstance(refs, list) and len(refs) > 0, f"{label}: evidence is a non-empty list"):
            continue
        for ref in refs:
            check_capability_evidence_ref(language_dir, ref, f"{label} evidence {ref!r}")


def validate_capability_matrix(parsed_manifests: list[tuple[Path, dict]]) -> None:
    """Check the capability vocabulary, every capability_evidence array, and drift.

    The matrix document is a generated view. This check re-renders it from the
    current vocabulary and evidence and fails if the committed file differs, so the
    matrix cannot drift silently from its evidence sources. It also confirms the
    root README links the matrix so it stays discoverable.
    """
    vocab = load_capability_vocabulary()
    vocab_ids = {cap["id"] for cap in vocab["capabilities"] if isinstance(cap.get("id"), str)} if vocab else set()
    for language_dir, manifest in parsed_manifests:
        validate_capability_evidence(language_dir, manifest, vocab_ids)

    matrix_path = ROOT / CAPABILITY_MATRIX_DOC
    if not check(matrix_path.is_file(), f"{rel(matrix_path)}: capability matrix present"):
        return
    generator_path = Path(__file__).resolve().parent / CAPABILITY_MATRIX_GENERATOR
    if not check(generator_path.is_file(), f"scripts/{CAPABILITY_MATRIX_GENERATOR}: generator present"):
        return
    if str(generator_path.parent) not in sys.path:
        sys.path.insert(0, str(generator_path.parent))
    try:
        import generate_capability_matrix as generator
        capabilities, _categories = generator.load_vocabulary()
        profiles = generator.load_profiles()
        expected = generator.render(capabilities, profiles)
    except (Exception, SystemExit) as error:
        check(False, f"{rel(matrix_path)}: regenerates from the current vocabulary and evidence ({error})")
        return
    committed = matrix_path.read_text(encoding="utf-8")
    check(committed == expected,
          f"{rel(matrix_path)}: matches a fresh render of the vocabulary and capability_evidence "
          "(regenerate with: python3 scripts/generate_capability_matrix.py --write)")
    root_readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
    check("capability-matrix" in root_readme,
          "README.md: links docs/capability-matrix.md so the matrix is discoverable from the root")


def main() -> int:
    if not LANGUAGES_DIR.is_dir():
        print(f"FAIL  languages/: directory missing under {ROOT}")
        return 1
    validate_consumers()
    language_dirs = sorted(path for path in LANGUAGES_DIR.iterdir() if path.is_dir())
    if not check(len(language_dirs) > 0, f"languages/: at least one language directory (found {len(language_dirs)})"):
        return 1

    identities: set[tuple[str, str, str, bool]] = set()
    ids: set[str] = set()
    licenses: set[str] = set()
    parsed_manifests: list[tuple[Path, dict]] = []
    for language_dir in language_dirs:
        manifest = validate_manifest(language_dir)
        if manifest is None:
            continue
        identity = (manifest["language"], manifest["language_version"], manifest["profile"], manifest["default"])
        check(identity not in identities,
              f"{rel(language_dir / MANIFEST)}: identity {identity} is unique across the collection")
        check(manifest["id"] not in ids, f"{rel(language_dir / MANIFEST)}: id {manifest['id']} is unique")
        identities.add(identity)
        ids.add(manifest["id"])
        licenses |= {part.strip() for part in re.split(r"\s+OR\s+", manifest["license"])}
        parsed_manifests.append((language_dir, manifest))
        validate_corpus(language_dir, manifest)
        validate_coverage_gaps(language_dir, manifest)
        validate_readme(language_dir, manifest)

    validate_capability_matrix(parsed_manifests)
    validate_layout_and_licenses(language_dirs, licenses)
    validate_pin_and_discoverability(language_dirs)
    scan_public_text(language_dirs)

    print(f"\n{checks} checks, {len(failures)} failed, "
          f"{len(language_dirs)} language director{'y' if len(language_dirs) == 1 else 'ies'}")
    for failure in failures:
        print(f"  - {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
