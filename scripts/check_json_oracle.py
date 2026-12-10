#!/usr/bin/env python3
"""Differential test of the JSON description against independent oracles.

For every corpus fixture this reports four things side by side:

* the corpus expectation (the language claim: is this input a JSON text?),
* Pyglot's actual verdict, obtained by running the pinned ``pyglot-lab`` corpus
  runner -- so the description is consumed by the real scanner and parser, not by
  a reimplementation,
* the Python standard library ``json`` verdict (``strict=True``),
* the ``jq`` verdict.

Any disagreement must be one of the documented divergences below, and a documented
divergence that *stops* happening is also a failure: divergences are asserted, not
ignored. A host that silently becomes stricter or looser therefore breaks this
script instead of quietly changing what the profile is claimed to accept.

Oracle invocations were chosen deliberately:
* Python: ``json.loads(text, strict=True, parse_constant=...)``. Two separate
  leniencies have to be pinned down here, and they are easy to conflate:
  ``strict`` governs raw control characters *inside strings* only (whitespace
  handling is identical in both modes), while ``NaN`` / ``Infinity`` /
  ``-Infinity`` are accepted regardless of ``strict`` -- they are JavaScript
  literals the decoder accepts by design, reached through a separate hook. So
  the RFC 8259 number-syntax claim requires ``parse_constant`` to refuse them;
  measured on Python 3.14, ``strict=True`` alone still accepted ``NaN``,
  ``Infinity``, ``-Infinity`` and ``[NaN]``, which would have made this oracle
  silently disagree with the corpus on four fixtures.
  A ``parse_constant`` hook that raised on *numbers* would be wrong in the other
  direction: ``1e400`` and ``1e999`` are valid RFC 8259 syntax that overflow
  Python's float model into ``inf``, and recognition is not value
  representation, so those stay accepted (see the number-exponent-overflow
  fixture).
* jq: ``jq empty`` on the exact fixture bytes on stdin. NOT ``jq -e .``: with
  ``-e`` the exit status also encodes "last output value was null or false", so
  ``false`` and ``null`` as whole documents would be misreported as parse
  failures. ``jq empty`` exits 0 on a successful parse and 5 on a parse error,
  which is the recognition question being asked. Stdin (not a file argument)
  keeps the input bytes identical to what Pyglot and Python are given.

Neither oracle is a single authority, and the table below is the inventory of
where each host is looser than RFC 8259: jq additionally accepts a leading byte
order mark, a stream of several texts, an empty stream, ``01``, ``00``, ``.5``,
``+1``, ``NaN``, ``Infinity``, ``-Infinity`` and ``[NaN]``, and is *stricter* on
escaped surrogate well-formedness; Python (with the hooks above) rejects all of
those and agrees with the corpus on every number and member fixture measured.
Both hosts accept ``-0``, which is valid syntax. A reader can therefore see which
host accepted what instead of inferring it from a single "reference" verdict.

Exit status: 0 when everything agrees or disagrees only as documented.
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
LANGUAGE_DIR = ROOT / "languages" / "json"

# Documented divergences: case name -> oracle -> (verdict that oracle produces, why).
# The *corpus* keeps the language claim; these entries say which host deliberately
# disagrees with the language claim, and why that disagreement is a host policy
# rather than a defect in the description.
DOCUMENTED_DIVERGENCES: dict[str, dict[str, tuple[str, str]]] = {
    "bom-prefixed": {
        "jq": ("accept", "jq skips a leading byte order mark; RFC 8259 8.1 forbids adding one and allows "
                         "rejecting a document that carries one, so the profile is strict and jq is not"),
    },
    "leading-zero": {
        "jq": ("accept", "jq's number lexer accepts leading zeros (01 -> 1); RFC 8259 6 forbids them, and "
                         "Python rejects them too"),
    },
    "bare-plus": {
        "jq": ("accept", "jq accepts a leading plus sign on a number; RFC 8259 6 has no plus form, and "
                         "Python rejects it"),
    },
    "extra-top-level-value": {
        "jq": ("accept", "jq input is a *stream* of JSON texts, so `null true` is two legal documents; the "
                         "corpus asks whether one JSON text was given, which it is not"),
    },
    "empty-input": {
        "jq": ("accept", "the same stream framing in the other direction: an empty stream holds zero JSON texts, "
                         "which jq reports as a successful parse, while RFC 8259 requires one text to be present "
                         "(Pyglot reports early_eof at 0..0, Python 'Expecting value')"),
    },
    "number-nan": {
        "jq": ("accept", "jq evaluates the JavaScript literal NaN; RFC 8259 6 has no number grammar for a "
                         "name, so the profile rejects it. Python rejects it too once parse_constant refuses "
                         "the non-standard constants (strict=True alone does not)"),
    },
    "number-infinity": {
        "jq": ("accept", "same JavaScript-literal leniency as NaN; no RFC 8259 production matches it"),
    },
    "number-negative-infinity": {
        "jq": ("accept", "the minus-prefixed literal is reached by a different decoder path in Python (the "
                         "constant name arrives as '-Infinity'), so it is pinned separately from Infinity"),
    },
    "number-double-zero": {
        "jq": ("accept", "jq reads 00 as the number zero; RFC 8259 6 allows at most one leading zero, so 00 is "
                         "two adjacent number tokens and Pyglot reports unexpected_token where the second one "
                         "starts. Python rejects it too. This is the multi-token shape of the leading-zero rule, "
                         "pinned apart from 01 because the failing token is a whole number rather than a digit"),
    },
    "number-leading-dot": {
        "jq": ("accept", "jq accepts .5; RFC 8259 6 makes the integer part mandatory and the fraction optional, "
                         "so a leading decimal point is not a number at all. Python rejects it too"),
    },
    "array-nan": {
        "jq": ("accept", "the same literal leniency inside an array, which is where real jq-produced dumps put "
                         "it: the rejection is not a top-of-document special case"),
    },
    "escaped-lone-surrogate": {
        "jq": ("reject", "jq checks escaped surrogate well-formedness, a decoding/interop policy layered "
                         "above the grammar; the RFC grammar is four hex digits with no such condition, so "
                         "the profile accepts and jq does not"),
    },
}

# Cases where an oracle agrees with the verdict but cannot decide the question the
# corpus is actually asking. Reported so that agreement is never mistaken for evidence.
SEMANTIC_NOTES: dict[str, str] = {
    "duplicate-keys": "all three accept and Python/jq apply last-wins; duplicate handling is mapping-construction "
                      "policy (RFC 8259 4), so oracle agreement here says nothing about semantics",
    "unicode-spans": "oracles accept; byte-span assertions are Pyglot-side evidence, no oracle reports spans",
    "empty-input": "all three reject; Python and jq report 'no value', Pyglot reports early_eof at 0..0",
}

ACCEPT, REJECT = "accept", "reject"


def verdict(ok: bool) -> str:
    return ACCEPT if ok else REJECT


def _reject_nonstandard_constant(name: str) -> float:
    """Refuse the JavaScript literals Python's decoder accepts by default.

    ``parse_constant`` is called for ``NaN``, ``Infinity`` and ``-Infinity`` only,
    never for ordinary numbers, so raising here removes the non-standard value
    literals without touching RFC 8259 number syntax -- in particular a literal
    that overflows the host float model (``1e400``) never reaches this function
    and stays accepted.
    """
    raise ValueError(f"non-standard constant {name!r} is not RFC 8259 JSON syntax")


def python_verdict(raw: bytes) -> str:
    try:
        json.loads(raw.decode("utf-8"), strict=True, parse_constant=_reject_nonstandard_constant)
        return ACCEPT
    except (UnicodeDecodeError, ValueError):
        return REJECT


def jq_verdict(jq_binary: str, raw: bytes) -> str:
    result = subprocess.run([jq_binary, "empty"], input=raw, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode == 0:
        return ACCEPT
    if result.returncode == 5:
        return REJECT
    raise SystemExit(f"jq exited {result.returncode}; only 0 (parsed) and 5 (parse error) are expected")


def pyglot_lab(lab: str, corpus: Path) -> dict[str, dict]:
    """Run the pinned corpus runner and return per-case verdicts from its JSON protocol."""
    result = subprocess.run([lab, "corpus", str(corpus), "--format", "json"],
                            capture_output=True, text=True)
    if not result.stdout.strip():
        raise SystemExit(
            f"cannot run the corpus runner {lab!r}:\n{result.stderr.strip()}\n"
            "Build it from the revision declared in tools/pyglot-pin.json, then point this "
            "script at it with --lab PATH or $PYGLOT_LAB.")
    payload = json.loads(result.stdout)
    cases = {case["name"]: case for case in payload["cases"]}
    print(f"pyglot-lab: protocol {payload.get('protocol')} mode {payload.get('mode')}: "
          f"{payload.get('passed')} passed, {payload.get('failed')} failed\n")
    if payload.get("failed"):
        raise SystemExit("the corpus runner itself reports failures; fix the description before comparing oracles")
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lab", default=os.environ.get("PYGLOT_LAB", "pyglot-lab"),
                        help="pyglot-lab binary (default: $PYGLOT_LAB, else PATH lookup)")
    parser.add_argument("--jq", default=os.environ.get("JQ", "jq"), help="jq binary (default: $JQ, else PATH lookup)")
    parser.add_argument("--language-dir", default=str(LANGUAGE_DIR), help="description directory to check")
    args = parser.parse_args()

    language_dir = Path(args.language_dir).resolve()
    corpus_path = language_dir / "corpus.json"
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    base = corpus_path.parent

    lab = shutil.which(args.lab) or (args.lab if Path(args.lab).is_file() else None)
    jq_binary = shutil.which(args.jq) or (args.jq if Path(args.jq).is_file() else None)
    if jq_binary is None:
        raise SystemExit(f"jq not found ({args.jq}): the differential requires both oracles; "
                         "install jq rather than reducing the comparison")
    if lab is None:
        raise SystemExit(f"pyglot-lab not found ({args.lab}); see tools/pyglot-pin.json for the pinned build command")

    parser_cases = pyglot_lab(lab, corpus_path)
    used_divergences: set[tuple[str, str]] = set()
    problems: list[str] = []
    agreeing = 0

    print(f"{'case':22s} {'corpus':6s} {'pyglot':6s} {'python':6s} {'jq':6s}  verdict")
    print("-" * 96)
    for case in corpus["cases"]:
        name = case["name"]
        raw = (base / case["input"]).read_bytes()
        expected = ACCEPT if case["accepted"] else REJECT
        pyglot = parser_cases[name]
        if pyglot["accepted"] != case["accepted"]:
            problems.append(f"{name}: corpus runner disagrees with the corpus expectation")
        if not pyglot.get("matched", True):
            problems.append(f"{name}: corpus runner reports a span or failure-category mismatch")
        results = {"python": python_verdict(raw), "jq": jq_verdict(jq_binary, raw)}
        notes = []
        for oracle, got in results.items():
            if got == expected:
                agreeing += 1
                continue
            documented = DOCUMENTED_DIVERGENCES.get(name, {}).get(oracle)
            if documented is None:
                problems.append(f"{name}: UNDOCUMENTED divergence -- {oracle} says {got}, corpus says {expected}")
                notes.append(f"UNDOCUMENTED {oracle} divergence")
                continue
            want, why = documented
            used_divergences.add((name, oracle))
            if got != want:
                problems.append(f"{name}: documented {oracle} divergence no longer reproduces "
                                f"(expected {want}, got {got}) -- either the host changed or the "
                                "profile did; re-derive it")
                notes.append(f"STALE {oracle} divergence")
            else:
                notes.append(f"documented {oracle} divergence ({why.split(';')[0]})")
        if name in SEMANTIC_NOTES:
            notes.append("semantic limit of the comparison")
        print(f"{name:22s} {expected:6s} {verdict(pyglot['accepted']):6s} {results['python']:6s} "
              f"{results['jq']:6s}  {'; '.join(notes) if notes else 'agree'}")

    # A documented divergence that never fired is as informative as an undocumented one.
    for name, oracles in DOCUMENTED_DIVERGENCES.items():
        for oracle in oracles:
            if (name, oracle) not in used_divergences:
                problems.append(f"{name}/{oracle}: documented divergence was never exercised -- "
                                "the fixture, the oracle or the table is out of date")

    total = len(corpus["cases"]) * len(("python", "jq"))
    print("-" * 96)
    print(f"{len(corpus['cases'])} fixtures, {total} oracle comparisons, {agreeing} agreeing, "
          f"{len(used_divergences)} asserted documented divergences")
    if problems:
        print("\n".join(f"FAIL  {problem}" for problem in problems))
        return 1
    print("OK  every disagreement is a documented host-policy divergence and every documented divergence reproduced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
