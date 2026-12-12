#!/usr/bin/env python3
"""Render docs/capability-matrix.md from the collection's capability evidence.

The matrix is a VIEW over evidence, never a second source of truth:

* ``docs/capability-vocabulary.json`` defines the canonical capability IDs and
  the categories that keep the collection's distinctions unflattened;
* ``languages/*/language.json``'s ``capability_evidence`` array asserts the
  per-language facts (status, construct, exact evidence reference, scope);
* this script renders the two into ``docs/capability-matrix.md``.

``scripts/validate_collection.py`` regenerates the matrix and fails when the
committed file differs, so the matrix cannot silently drift from its evidence
sources. Planned profiles are deliberately NOT rendered here: they have no
manifest and no measured evidence, so their capability requirements live in
``docs/collection-policy.md`` as planning, visibly separate from validated
support. Every measured claim is scoped by the version/profile named in each
evidence entry and by the runner/core revision in ``tools/pyglot-pin.json``,
which is the only place those revisions are written down.

Standard library only, on purpose: same contract as ``validate_collection.py``
(fresh checkout, consumer vendor copy and CI, no build step).

Usage:
    python3 scripts/generate_capability_matrix.py          # print to stdout
    python3 scripts/generate_capability_matrix.py --write  # rewrite the doc
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES_DIR = ROOT / "languages"
VOCABULARY = ROOT / "docs" / "capability-vocabulary.json"
MATRIX_DOC = ROOT / "docs" / "capability-matrix.md"

# Stable short codes for the summary grid. Text codes, not symbols: a grid of
# check marks would flatten the distinctions the detail section preserves.
# "declared-limitation" is kept distinct from "observed-gap" on purpose: the
# collection separates under-acceptance (coverage_gaps: valid input the profile
# rejects) from over-acceptance / structural divergences (documented_divergences:
# the profile accepts or reads source differently than the reference), and the
# matrix must not collapse the two directions into one "gap" mark.
STATUS_SHORT = {
    "implemented": "impl",
    "observed-gap": "gap",
    "declared-limitation": "lim",
    "unmeasured-omission": "omit",
    "not-applicable": "n/a",
}
# "unknown" is deliberately not an entry status: no evidence is represented by the
# absence of a capability_evidence entry (the "—" cell), which the legend explains as
# "not assessed, or not selected as a discriminator". An entry status always carries
# evidence, so an "unknown" entry would be self-contradictory.
STATUSES = list(STATUS_SHORT)
NO_EVIDENCE = "—"


def _severity_order() -> dict[str, int]:
    # Lower index = more severe; a multi-fact cell shows its most severe status.
    return {
        "observed-gap": 0,
        "declared-limitation": 1,
        "unmeasured-omission": 2,
        "not-applicable": 3,
        "implemented": 4,
    }


def load_vocabulary() -> tuple[list[dict], dict]:
    data = json.loads(VOCABULARY.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise SystemExit(f"{VOCABULARY}: unsupported schema_version")
    capabilities = data["capabilities"]
    seen: set[str] = set()
    for cap in capabilities:
        if cap["id"] in seen:
            raise SystemExit(f"{VOCABULARY}: duplicate capability id {cap['id']}")
        seen.add(cap["id"])
        if cap["category"] not in data["categories"]:
            raise SystemExit(f"{VOCABULARY}: {cap['id']} has unknown category {cap['category']!r}")
    return capabilities, data["categories"]


def load_profiles() -> list[dict]:
    profiles = []
    for language_dir in sorted(p for p in LANGUAGES_DIR.iterdir() if p.is_dir()):
        manifest_path = language_dir / "language.json"
        if not manifest_path.is_file():
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        profiles.append({
            "dir": language_dir,
            "id": manifest["id"],
            "language": manifest["language"],
            "language_version": manifest["language_version"],
            "profile": manifest["profile"],
            "status": manifest["status"],
            "evidence": manifest.get("capability_evidence", []),
        })
    return profiles


def evidence_index(profiles: list[dict]) -> dict[tuple[str, str], list[dict]]:
    index: dict[tuple[str, str], list[dict]] = {}
    for profile in profiles:
        for entry in profile["evidence"]:
            key = (entry["id"], profile["id"])
            index.setdefault(key, []).append(entry)
    return index


def short_code(entries: list[dict] | None) -> str:
    if not entries:
        return NO_EVIDENCE
    # A cell may carry several facts (e.g. generated gap + host-acquisition
    # note). The summary shows the most severe status present; the detail
    # section keeps every fact.
    order = _severity_order()
    worst = min(entries, key=lambda e: order.get(e["status"], len(order)))
    return STATUS_SHORT.get(worst["status"], worst["status"])


def render(capabilities: list[dict], profiles: list[dict]) -> str:
    index = evidence_index(profiles)
    columns = [p["id"] for p in profiles]
    lines: list[str] = []
    add = lines.append

    add("# Capability matrix")
    add("")
    add("<!-- generated by scripts/generate_capability_matrix.py -- edit that and the")
    add("     evidence sources, never this file; scripts/validate_collection.py fails")
    add("     if this file differs from a fresh render -->")
    add("")
    add("Language-vs-capability **requirements** matrix for the descriptions in this")
    add("collection. It is a generated view over two evidence sources — the capability")
    add("vocabulary and each description's `capability_evidence` — so it cannot drift")
    add("from them silently: `scripts/validate_collection.py` regenerates it and fails")
    add("on any difference. It records what is **measured** for the current profiles;")
    add("it is not a claim of full language support, and planned profiles are not here")
    add("(their capability requirements are planning, in `docs/collection-policy.md`).")
    add("")
    add("## How to read a cell")
    add("")
    add("A cell carries the facts recorded for one (capability, profile) pair. The")
    add("summary grid uses short codes; the detail sections keep every fact, including")
    add("several for one pair (for example a generated-path gap plus a separate")
    add("host-acquisition demonstration).")
    add("")
    add("| Code | Meaning |")
    add("|---|---|")
    add("| `impl` | implemented and exercised by the current profile, with resolvable evidence |")
    add("| `gap` | observed gap: valid source input the profile rejects (under-acceptance), with a pinned witness |")
    add("| `lim` | declared limitation: a documented divergence such as over-acceptance against the reference or a structural non-equivalence; neither an under-acceptance gap nor clean support |")
    add("| `omit` | unmeasured omission: declared out of scope but carries no witness fixture |")
    add("| `n/a` | not applicable to this language/profile; a reason is recorded with the cell |")
    add("| `—` | unknown: no `capability_evidence` entry recorded — not assessed, or not selected as a discriminator for this profile |")
    add("")
    add("The categories below keep the distinctions this collection must not flatten:")
    add("lexical notation, stateful acquisition, virtual-token")
    add("acquisition, parser-selected lexical goals, grammar conflict, preprocessing,")
    add("semantic validation, resource policy and source fidelity are different claims,")
    add("and a grammar conflict is never reported as a scanner insufficiency, nor a")
    add("scanner insufficiency as a construction-budget refusal.")
    add("")
    add("**Scoping.** Every measured claim is scoped by the version/profile named in its")
    add("evidence entry and by the runner/core revision in `tools/pyglot-pin.json` (the")
    add("canonical declaration; revisions are not repeated here). A declared omission is")
    add("a scope statement, not an architectural blocker, and a host-acquisition")
    add("demonstration is evidence about a boundary, never a claim that the generated")
    add("path supports the construct.")
    add("")
    add("## Profiles in scope")
    add("")
    add("| Column | Language | Version | Profile | Status |")
    add("|---|---|---|---|---|")
    for profile in profiles:
        add(f"| `{profile['id']}` | {profile['language']} | {profile['language_version']} "
            f"| {profile['profile']} | {profile['status']} |")
    add("")
    add("## Summary grid")
    add("")
    header = "| Capability | " + " | ".join(f"`{c}`" for c in columns) + " |"
    add(header)
    add("|---" * (len(columns) + 1) + "|")
    for cap in capabilities:
        cells = [short_code(index.get((cap["id"], c))) for c in columns]
        add(f"| `{cap['id']}` | " + " | ".join(cells) + " |")
    add("")
    add("## Capability detail")
    add("")
    add("One subsection per capability: the observable requirement, then the recorded")
    add("evidence for each profile that has any. A capability with no recorded evidence")
    add("for a profile is not assessed for it; the summary grid shows `—`.")
    add("")
    for cap in capabilities:
        add(f"### `{cap['id']}`")
        add("")
        add(f"*Category:* {cap['category']}  ")
        add(f"*Observable requirement:* {cap['requirement']}")
        add("")
        rows = [(profile, index[(cap["id"], profile["id"])])
                for profile in profiles if (cap["id"], profile["id"]) in index]
        if not rows:
            add("*No recorded evidence for any profile in scope.*")
            add("")
            continue
        add("| Profile | Status | Construct | Evidence | Scope |")
        add("|---|---|---|---|---|")
        for profile, entries in rows:
            for entry in entries:
                evidence = ", ".join(f"`{ref}`" for ref in entry["evidence"])
                note = f" — {entry['note']}" if entry.get("note") else ""
                add(f"| `{profile['id']}` | {entry['status']} | {entry['construct']} "
                    f"| {evidence}{note} | {entry['scope']} |")
        add("")
    add("---")
    add("")
    add("*Generated by `scripts/generate_capability_matrix.py`. Capability definitions:")
    add("`docs/capability-vocabulary.json`. Per-language assertions:")
    add("`languages/*/language.json`. Planning for profiles not yet in the collection:")
    add("`docs/collection-policy.md`.*")
    add("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    capabilities, _categories = load_vocabulary()
    profiles = load_profiles()
    text = render(capabilities, profiles)
    if "--write" in argv:
        MATRIX_DOC.write_text(text, encoding="utf-8")
        print(f"wrote {MATRIX_DOC.relative_to(ROOT)} "
              f"({len(capabilities)} capabilities × {len(profiles)} profiles)")
        return 0
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))