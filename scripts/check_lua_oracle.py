#!/usr/bin/env python3
"""Differential test of the Lua 5.4 expanded description against the reference compiler.

Three claims are compared, and they are three different claims:

* the **corpus** expectation (`corpus.json`): is this input valid Lua 5.4 syntax that this
  profile claims to recognise?
* the **gap** expectation (`coverage-gaps.json`): this input *is* valid Lua 5.4 and this
  profile does *not* recognise it -- a statement about Pyglot's coverage, not about Lua;
* Pyglot's actual verdict for both, from the pinned ``pyglot-lab`` corpus runner, so the
  description is consumed by the real scanner and parser and not by a reimplementation;
* the PUC-Rio reference implementation's verdict.

The oracle is deliberately the *compiler*, ``luac -p``, and that is also its limit:
``-p`` parses **and** compiles, so a non-zero exit mixes syntax errors with context and
semantic errors (``unknown attribute 'x'``, ``goto`` into the scope of a label, a
``<const>`` without an initializer, duplicate labels). For the one place where that extra
power disagrees with the syntax claim -- a valid attribute *word* that is not ``const`` or
``close`` -- the divergence below is named and asserted. Cases of the same class where the
corpus makes no claim are simply absent from the corpus, so a compiler oracle's extra
authority is never mistaken for syntax evidence.

A gap fixture is required to be accepted by the oracle. That direction matters: a fixture
the reference rejects is an *invalid input*, and keeping it in the gap manifest would let a
description look conformant by moving real programs into the "unsupported" column.

Any disagreement must be one of the documented divergences below, and a documented
divergence that *stops* happening is also a failure: divergences are asserted, not ignored.

Exit status: 0 when everything agrees, or disagrees only as documented.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGUAGE_DIR = ROOT / "languages" / "lua-5.4-expanded"

# Documented divergences: case name -> oracle -> (verdict that oracle produces, why).
# The corpus keeps the *syntax* claim; these entries say which oracle deliberately
# disagrees with it and why that disagreement is outside the syntax question.
DOCUMENTED_DIVERGENCES: dict[str, dict[str, tuple[str, str]]] = {
    "attribute-unknown-name": {
        "luac": ("reject", "`luac -p` reports \"unknown attribute\" -- Lua 5.4's grammar takes any NAME "
                           "between `<` and `>` and resolves the meaningful words (const, close) as a "
                           "compile-time semantic check, so the syntax claim (accepted) stands and the "
                           "compiler's verdict is about meaning, not syntax"),
    },
}

# Cases where the oracle agrees with the verdict but cannot decide the question the corpus
# is asking. Reported so that agreement is never mistaken for evidence.
SEMANTIC_NOTES: dict[str, str] = {
    "attribute-list": "the oracle accepts; the *binding* of an attribute to a name is Lua semantics and was "
                      "measured by running `lua5.4` (assigning the attributed name is refused), not inferred "
                      "from the reference manual's printed grammar",
    "goto-label": "the oracle accepts; label scoping (`goto` into the scope of a local) is a compile-time "
                  "context check the oracle would also report, so acceptance here is not evidence about it",
    "attribute-const": "the oracle accepts; the read-only effect of <const> is semantic, the corpus claims syntax",
}

ACCEPT, REJECT = "accept", "reject"


def verdict(ok: bool) -> str:
    return ACCEPT if ok else REJECT


def luac_verdict(luac: str, path: Path) -> str:
    """Reference verdict: `luac -p` parses and compiles without writing an output file."""
    result = subprocess.run([luac, "-p", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode == 0:
        return ACCEPT
    if result.returncode == 1:
        return REJECT
    raise SystemExit(f"{luac} exited {result.returncode} on {path}; only 0 (accepted) and 1 (diagnostic) are expected")


def pyglot_lab(lab: str, manifest_path: Path) -> dict[str, dict]:
    """Run the pinned corpus runner and return per-case verdicts from its JSON protocol."""
    result = subprocess.run([lab, "corpus", str(manifest_path), "--format", "json"],
                            capture_output=True, text=True)
    if not result.stdout.strip():
        raise SystemExit(
            f"cannot run the corpus runner {lab!r}:\n{result.stderr.strip()}\n"
            "Build it from the revision declared in tools/pyglot-pin.json, then point this "
            "script at it with --lab PATH or $PYGLOT_LAB.")
    payload = json.loads(result.stdout)
    cases = {case["name"]: case for case in payload["cases"]}
    print(f"pyglot-lab: protocol {payload.get('protocol')} mode {payload.get('mode')} "
          f"({manifest_path.name}): {payload.get('passed')} passed, {payload.get('failed')} failed")
    if payload.get("failed"):
        raise SystemExit("the corpus runner itself reports failures; fix the description before comparing oracles")
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lab", default=os.environ.get("PYGLOT_LAB", "pyglot-lab"),
                        help="pyglot-lab binary (default: $PYGLOT_LAB, else PATH lookup)")
    parser.add_argument("--luac", default=os.environ.get("LUAC", "luac5.4"),
                        help="Lua 5.4 compiler binary (default: $LUAC, else luac5.4)")
    parser.add_argument("--language-dir", default=str(LANGUAGE_DIR), help="description directory to check")
    args = parser.parse_args()

    language_dir = Path(args.language_dir).resolve()
    corpus_path = language_dir / "corpus.json"
    gaps_path = language_dir / "coverage-gaps.json"
    if not gaps_path.is_file():
        manifest = json.loads((language_dir / "language.json").read_text(encoding="utf-8"))
        raise SystemExit(f"{gaps_path} is missing; language.json declares coverage_gaps "
                         f"as {manifest.get('coverage_gaps', {}).get('manifest')!r} and a gapless description "
                         "would need that declaration removed as well")

    lab = shutil.which(args.lab) or (args.lab if Path(args.lab).is_file() else None)
    luac = shutil.which(args.luac) or (args.luac if Path(args.luac).is_file() else None)
    if luac is None:
        raise SystemExit(f"luac not found ({args.luac}): the differential needs the reference implementation; "
                         "install Lua 5.4 rather than reducing the comparison")
    if lab is None:
        raise SystemExit(f"pyglot-lab not found ({args.lab}); see tools/pyglot-pin.json for the pinned build command")

    print(f"oracle: {luac} --version -> {subprocess.run([luac, '-v'], capture_output=True, text=True).stdout.strip()}\n")
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    gaps = json.loads(gaps_path.read_text(encoding="utf-8"))
    parser_cases = pyglot_lab(lab, corpus_path)
    parser_cases.update(pyglot_lab(lab, gaps_path))
    print()

    used_divergences: set[tuple[str, str]] = set()
    problems: list[str] = []
    agreeing = 0
    comparisons = 0

    print(f"{'case':34s} {'claim':10s} {'pyglot':6s} {'luac':6s}  verdict")
    print("-" * 110)
    groups = [("corpus", corpus_path, corpus["cases"]), ("gap", gaps_path, gaps["cases"])]
    for kind, manifest_path, cases in groups:
        base = manifest_path.parent
        for case in cases:
            name = case["name"]
            fixture = base / case["input"]
            comparisons += 1
            claims_oracle_acceptance = case["accepted"] if kind == "corpus" else True
            expected_profile = ACCEPT if case["accepted"] else REJECT
            pyglot = parser_cases[name]
            if pyglot["accepted"] != case["accepted"]:
                problems.append(f"{name}: corpus runner disagrees with the {kind} expectation")
            if not pyglot.get("matched", True):
                problems.append(f"{name}: corpus runner reports a span or failure-category mismatch")
            oracle = luac_verdict(luac, fixture)
            notes: list[str] = []

            if kind == "gap":
                # A coverage gap is only a coverage gap while the reference accepts the input.
                if oracle != ACCEPT:
                    problems.append(f"{name}: declared as a coverage gap but the reference implementation now "
                                    "rejects it -- it is an invalid input, not a gap; re-triage the fixture")
                    notes.append("STALE gap: the oracle no longer accepts this input")
                elif expected_profile != REJECT:
                    problems.append(f"{name}: gap case must assert accepted=false")
                else:
                    agreeing += 1
                    notes.append("declared coverage gap (oracle accepts, profile rejects)")
            else:
                expected_oracle = ACCEPT if claims_oracle_acceptance else REJECT
                if oracle == expected_profile:
                    agreeing += 1
                else:
                    documented = DOCUMENTED_DIVERGENCES.get(name, {}).get("luac")
                    if documented is None:
                        problems.append(f"{name}: UNDOCUMENTED divergence -- luac says {oracle}, "
                                        f"corpus says {expected_profile}")
                        notes.append("UNDOCUMENTED divergence")
                    else:
                        want, why = documented
                        used_divergences.add((name, "luac"))
                        if oracle != want:
                            problems.append(f"{name}: documented luac divergence no longer reproduces "
                                            f"(expected {want}, got {oracle}) -- either the toolchain or the "
                                            "profile changed; re-derive it")
                            notes.append("STALE documented divergence")
                        else:
                            notes.append(f"documented divergence ({why.split(' -- ')[0]})")
            if name in SEMANTIC_NOTES:
                notes.append("semantic limit of the comparison")
            label = "valid" if case["accepted"] else "invalid" if kind == "corpus" else "gap"
            print(f"{name:34s} {label:10s} {verdict(pyglot['accepted']):6s} {oracle:6s}  "
                  f"{'; '.join(notes) if notes else 'agree'}")

    # A documented divergence that never fired is as informative as an undocumented one.
    for name, oracles in DOCUMENTED_DIVERGENCES.items():
        for oracle in oracles:
            if (name, oracle) not in used_divergences:
                problems.append(f"{name}/{oracle}: documented divergence was never exercised -- "
                                "the fixture, the oracle or the table is out of date")

    print("-" * 110)
    print(f"{len(corpus['cases'])} conformance fixtures + {len(gaps['cases'])} gap fixtures, "
          f"{comparisons} oracle comparisons, {agreeing} agreeing, "
          f"{len(used_divergences)} asserted documented divergences")
    if problems:
        print("\n".join(f"FAIL  {problem}" for problem in problems))
        return 1
    print("OK  every disagreement is a documented divergence, every documented divergence reproduced, "
          "and every declared gap is still valid Lua 5.4")
    return 0


if __name__ == "__main__":
    sys.exit(main())
