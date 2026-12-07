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
* every referenced path is an existing regular file inside its own description
  directory (no traversal, no symlink escape),
* declared lexical capabilities versus the raw regexes actually present,
* license files and the NOTICE covering every manifest license expression,
* the per-language README sections a consumer needs to trust the description,
* and that no internal coordination or host-path text leaked into public content.

It deliberately does NOT parse grammars, run scanners or compare against oracles:
recognition behaviour belongs to ``pyglot-lab corpus`` and
``scripts/check_json_oracle.py``.

Exit status: 0 when every check passes, 1 otherwise.
"""

from __future__ import annotations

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
                     "LICENSE-APACHE", "NOTICE", "docs", "languages", "scripts", "tools"}
# SPDX id -> the license-text file name this repository uses for it.
LICENSE_FILES = {"MIT": "LICENSE-MIT", "Apache-2.0": "LICENSE-APACHE"}
CASE_FIELDS = {"name", "input", "accepted", "failure_kind", "span"}
MANIFEST_PATH_FIELDS = [("entry", "grammar"), ("entry", "lexer"), ("corpus",), ("coverage",)]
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
    # an unknown key here is a contract violation rather than a warning.
    check(set(corpus) == {"grammar", "lexer", "cases"},
          f"{where}: keys are exactly grammar, lexer, cases (got {sorted(corpus)})")
    check(corpus.get("grammar") == manifest["entry"]["grammar"],
          f"{where}: grammar agrees with the manifest entry")
    check(corpus.get("lexer") == manifest["entry"]["lexer"],
          f"{where}: lexer agrees with the manifest entry")
    validate_path(language_dir, corpus.get("grammar"), f"{where}: grammar")
    validate_path(language_dir, corpus.get("lexer"), f"{where}: lexer")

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
        gaps = raw_regex_rules((language_dir / manifest["entry"]["lexer"]).read_text(encoding="utf-8"))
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


def main() -> int:
    if not LANGUAGES_DIR.is_dir():
        print(f"FAIL  languages/: directory missing under {ROOT}")
        return 1
    language_dirs = sorted(path for path in LANGUAGES_DIR.iterdir() if path.is_dir())
    if not check(len(language_dirs) > 0, f"languages/: at least one language directory (found {len(language_dirs)})"):
        return 1

    identities: set[tuple[str, str, str, bool]] = set()
    ids: set[str] = set()
    licenses: set[str] = set()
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
        validate_corpus(language_dir, manifest)
        validate_readme(language_dir, manifest)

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
