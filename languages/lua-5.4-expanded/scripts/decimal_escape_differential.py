#!/usr/bin/env python3
"""Reference differential for the Lua decimal escape's value boundary.

Why this exists
---------------
`\\ddd` is the one place in this description where a *value* bound is a recognition fact:
`lstring.c`'s `read_escape` accumulates at most three decimal digits and only then refuses the
escape when the value they spell exceeds 255 (`decimal escape too large`), inside the scanner. A
rule can state the cardinality (`DIGIT{1,3}`) and be wrong, and it can state the bound inside the
escape and *still* be wrong, because the reference reads greedily and the verdict depends on the
characters that follow the digits. Both failures are silent under the shipped corpus: the corpus
carries a handful of over-range cases, while a rule that splits `\\256` as `\\25` plus a content
digit differs from the reference on thousands of inputs. This script is the evidence that the four
spellings of `\\ddd` are not equivalent, and that only the shipped one agrees with the reference.

What is compared (three independent verdicts per input)
------------------------------------------------------
1. `luac5.4 -p` -- the PUC-Rio reference compiler. Each input is one assignment
   `local subject = "<escape body>"`, so no context or semantic diagnostic can mix into the exit
   status: on these inputs a luac refusal is its lexer refusing a string literal. luac supplies
   the *expected* verdict, which is what makes the runner's failure count identical to the
   description-versus-reference disagreement count.
2. A procedural model of the reference lexer, written from the published escape set and
   independently of any grammar, reported per input before the description is measured. It is a
   second opinion about the reference, not a second implementation of the description.
3. The description itself, through the pinned `pyglot-lab` corpus runner -- one scanner-plan and
   one parser-plan build for the whole sweep -- so the shipped rule text is what is measured.

Requirements, because the recorded numbers depend on them
---------------------------------------------------------
* `luac5.4` on `PATH`, or `--luac PATH` (`LUAC` env as fallback). Recorded run: Lua 5.4.9. The
  script refuses to run without it: without a reference verdict there is nothing to disagree with.
  `--probe-edges` also needs it; only `--families` runs standalone.
* `pyglot-lab` built from the runner revision `tools/pyglot-pin.json` names, or any build that
  resolves the core revision that pin names. The recorded runs used pyglot-examples
  `02b595a6387082edb717b07cde8f54ac0c08693b` (its `Cargo.lock` links core
  `2366c222db7a473b63dc796d892bbe7ac672fad3`) and the same tree with the dependency rev rewritten
  to the core revision pinned then, `dcb2492c5010ce1499e8e94865930525215a052d`, which gave
  byte-identical output here. Re-run on 2026-12-14 with a `pyglot-lab` built `--locked` from the
  runner revision the pin names now, which resolves the core revision it names: the whole sweep
  reproduces the recorded numbers exactly, so the record is reproducible against the pin as it
  stands and not only against the revisions it named at the time of the adoption.
  The runner resolves a manifest's `language` relative to the manifest directory and rejects an
  absolute path, so the text under test is staged byte-for-byte next to the generated manifest.
* Nothing is written into the repository: inputs, manifest and staged description live in a
  temporary directory unless `--keep-workdir` names one.

Families, and how the total is arithmetic
-----------------------------------------
Seven exhaustive families, one sampled, one seeded; every size below is a count of *generated
cases*, and `--families` prints them (it needs neither `luac5.4` nor a runner):

| family | rule | size |
|---|---|---|
| `d1` | every one-digit escape `\\d` | 10 |
| `d1x` | the same ten, followed by a letter (a letter ends the digit run) | 10 |
| `d2` | every zero-padded two-digit escape `\\dd`, so `\\09` is included | 100 |
| `d2x` | the same hundred, followed by a letter | 100 |
| `d2tail` | every two-digit escape followed by `9`, `99`, `999` (100 x 3) | 300 |
| `d3` | every three-digit escape `\\ddd`, i.e. every value 000-999 | 1000 |
| `d3plus` | the same thousand, each with a fourth digit `7` appended | 1000 |
| `d4` | four-digit runs: every `v` in 0..9999 with `v % 7 == 0` (1429) plus the band 2500..2600 not already taken (87) | 1516 |
| `mix` | 1500 seeded literals from a 26-unit escape alphabet, length 1..6, seed 20261214 | 1500 |

Total **5536** cases. `mix` draws with replacement, so it repeats bodies internally and 21 of its
bodies also appear in the exhaustive families: the sweep carries **4996 distinct** escape bodies,
and a repeated body simply contributes the same verdict twice. `--families` recomputes both
numbers from the generator, so neither claim has to be trusted.

Shapes
------
`--shape shipped` measures `language.pyglot` as it stands. The three rejected spellings are
*derived from that text* by anchored single-line rewrites of the escape fragments
(`decimal_escape_shapes()`), so a change to the shipped rule text makes a control fail to derive
instead of silently measuring something else -- and every control is the rule it claims to be:

| shape | spelling | recorded disagreements (of 5536) |
|---|---|---|
| `shipped` | bounded long escape + short escape that must be followed by a non-digit unit | **0** |
| `unbounded` | the pre-fix `DIGIT{1,3}`, plain bodies | **3202**, all over-acceptance, shortest `\\256` |
| `long-only` | the bounded escape alone, no short escape | **910**, all over-rejection of one- and two-digit escapes |
| `long-short-union` | bounded escape + short escape in an ordinary union, plain bodies | **3202**, the *same* input set as `unbounded` |

Those counts are asserted (`--shape all` fails if they move), and the equivalence of the
`unbounded` and `long-short-union` disagreement *sets* is asserted too: it is the measurement that
shows adding a bound inside the escape is not the fix -- the body's non-digit-unit discipline is.
The counts were recorded at Lua 5.4.9; `read_escape` is unchanged across 5.4.x, so a move in a
count is a finding to investigate, not noise.

Escape-edge probe
-----------------
`--probe-edges` measures the neighbouring escape boundaries the corpus cannot fully pin, luac
against the description, and asserts the recorded facts: luac's `\\u{...}` maximum is exactly
0x7FFFFFFF (binary-searched, leading zeros irrelevant, so a value bound and not a length bound)
with no Unicode-range check below it, the description accepts above the bound -- the documented
over-acceptance -- and `\\x` requires exactly two hex digits on both sides. Nine probes are run
and each expectation is the *reference's* verdict, so the two over-acceptance probes are runner
failures on purpose and are asserted as exactly that set: a future narrowing of the rule turns the
probe red rather than quietly retiring the divergence.

Reproduction (from the repository root)
---------------------------------------
    LAB=/path/to/pinned/pyglot-lab
    python3 languages/lua-5.4-expanded/scripts/decimal_escape_differential.py --lab "$LAB" --families
    python3 languages/lua-5.4-expanded/scripts/decimal_escape_differential.py --lab "$LAB" --shape all
    python3 languages/lua-5.4-expanded/scripts/decimal_escape_differential.py --lab "$LAB" --probe-edges

`decimal-escape-differential-results.json`, next to this script, holds recorded runs of both
runner routes and the environment they were recorded in, keyed by the `language_sha256` each run
reports. It is evidence, not input: the script never reads it, and a re-run either reproduces the
recorded numbers or is measuring a description that has since moved.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LANGUAGE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LANGUAGE_DIR.parent.parent
SHIPPED_DESCRIPTION = LANGUAGE_DIR / "language.pyglot"
PREFIX = 'local subject = "'
SUFFIX = '"\n'
MIX_SEED = 20261214

# The escape alphabet the seeded family samples from: decimal escapes of every width, over-range
# values, and the non-decimal escapes, so a mixed literal exercises the body alternation and not
# only the escape rule itself.
MIX_UNITS = ["a", "0", "9", "z", "\\a", "\\n", "\\\\", "\\'", "\\x41", "\\u{7f}", "\\z  ",
             "\\0", "\\1", "\\12", "\\25", "\\255", "\\256", "\\999", "\\0000", "\\2a",
             "\\10x", "\\2557", "\\3", "\\99", "\\128", "\\1234"]

# The shipped escape fragments, verbatim. These are the anchors the control shapes are derived
# from; keep them in step with language.pyglot (a mismatch is a hard error, not a skipped control).
FRAG_LONG = 'fragment LONG_DECIMAL_ESCAPE = "\\\\" ([01] DIGIT{2} | "2" [0-4] DIGIT | "25" [0-5])'
FRAG_SHORT = 'fragment SHORT_DECIMAL_ESCAPE = "\\\\" DIGIT{1,2}'
FRAG_NONDECIMAL = ('fragment NONDECIMAL_ESCAPE = "\\\\" ([a b f n r t v \\" \' \\\\] | "x" HEXDIGIT{2} '
                   '| "u" "{" HEXDIGIT+ "}" | "z" [" " \\t \\r \\n \\v \\f]* | "\\r"? "\\n" | "\\r")')
FRAG_DOUBLE_UNIT = ('fragment DOUBLE_NONDIGIT_UNIT = [^0-9 \\" \\\\ \\r \\n] | LONG_DECIMAL_ESCAPE '
                    '| NONDECIMAL_ESCAPE')
FRAG_SINGLE_UNIT = ("fragment SINGLE_NONDIGIT_UNIT = [^0-9 ' \\\\ \\r \\n] | LONG_DECIMAL_ESCAPE "
                    "| NONDECIMAL_ESCAPE")
FRAG_DOUBLE_BODY = ('fragment DOUBLE_QUOTED_BODY = (DIGIT | SHORT_DECIMAL_ESCAPE* DOUBLE_NONDIGIT_UNIT)* '
                    'SHORT_DECIMAL_ESCAPE*')
FRAG_SINGLE_BODY = ("fragment SINGLE_QUOTED_BODY = (DIGIT | SHORT_DECIMAL_ESCAPE* SINGLE_NONDIGIT_UNIT)* "
                    "SHORT_DECIMAL_ESCAPE*")

# The pre-fix escape: cardinality only. Exactly the line that shipped before the boundary fix.
PREFIX_ESCAPE = ('fragment STRING_ESCAPE = "\\\\" ([a b f n r t v \\" \' \\\\] | DIGIT{1,3} | "x" HEXDIGIT{2} '
                 '| "u" "{" HEXDIGIT+ "}" | "z" [" " \\t \\r \\n \\v \\f]* | "\\r"? "\\n" | "\\r")')
PREFIX_DOUBLE_BODY = 'fragment DOUBLE_QUOTED_BODY = ([^\\\" \\\\ \\r \\n] | STRING_ESCAPE)*'
PREFIX_SINGLE_BODY = "fragment SINGLE_QUOTED_BODY = ([^' \\\\ \\r \\n] | STRING_ESCAPE)*"

# The controls' spelling of the same pieces under neutral names, so a control cannot accidentally
# reuse the shipped fragment it is supposed to be without.
NAIVE_LONG = 'fragment NAIVE_LONG = "\\\\" ([01] DIGIT{2} | "2" [0-4] DIGIT | "25" [0-5])'
NAIVE_SHORT = 'fragment NAIVE_SHORT = "\\\\" DIGIT{1,2}'
NAIVE_ESCAPE = ('fragment STRING_ESCAPE = "\\\\" ([a b f n r t v \\" \' \\\\] | "x" HEXDIGIT{2} '
                '| "u" "{" HEXDIGIT+ "}" | "z" [" " \\t \\r \\n \\v \\f]* | "\\r"? "\\n" | "\\r")')

DELETE = ""

SHAPES = {
    "shipped": [],
    "unbounded": [(FRAG_LONG, PREFIX_ESCAPE), (FRAG_SHORT, DELETE), (FRAG_NONDECIMAL, DELETE),
                  (FRAG_DOUBLE_UNIT, DELETE), (FRAG_SINGLE_UNIT, DELETE),
                  (FRAG_DOUBLE_BODY, PREFIX_DOUBLE_BODY), (FRAG_SINGLE_BODY, PREFIX_SINGLE_BODY)],
    "long-only": [(FRAG_LONG, NAIVE_LONG + "\n" + NAIVE_ESCAPE), (FRAG_SHORT, DELETE),
                  (FRAG_NONDECIMAL, DELETE), (FRAG_DOUBLE_UNIT, DELETE), (FRAG_SINGLE_UNIT, DELETE),
                  (FRAG_DOUBLE_BODY, 'fragment DOUBLE_QUOTED_BODY = ([^\\\" \\\\ \\r \\n] | NAIVE_LONG | STRING_ESCAPE)*'),
                  (FRAG_SINGLE_BODY, "fragment SINGLE_QUOTED_BODY = ([^' \\\\ \\r \\n] | NAIVE_LONG | STRING_ESCAPE)*")],
    "long-short-union": [(FRAG_LONG, NAIVE_LONG + "\n" + NAIVE_SHORT + "\n" + NAIVE_ESCAPE),
                         (FRAG_SHORT, DELETE), (FRAG_NONDECIMAL, DELETE),
                         (FRAG_DOUBLE_UNIT, DELETE), (FRAG_SINGLE_UNIT, DELETE),
                         (FRAG_DOUBLE_BODY, 'fragment DOUBLE_QUOTED_BODY = ([^\\\" \\\\ \\r \\n] | NAIVE_LONG | NAIVE_SHORT | STRING_ESCAPE)*'),
                         (FRAG_SINGLE_BODY, "fragment SINGLE_QUOTED_BODY = ([^' \\\\ \\r \\n] | NAIVE_LONG | NAIVE_SHORT | STRING_ESCAPE)*")],
}

# Recorded disagreement counts over the 5536 cases, asserted by --shape all.
EXPECTED_DISAGREEMENTS = {"shipped": 0, "unbounded": 3202, "long-only": 910, "long-short-union": 3202}
EXPECTED_DIRECTIONS = {
    "unbounded": {"luac=reject / description_accepted=True": 3202},
    "long-only": {"luac=accept / description_accepted=False": 910},
    "long-short-union": {"luac=reject / description_accepted=True": 3202},
}

# The escape edges the shipped corpus does not pin. `reference` and `description` are the recorded
# verdicts; --probe-edges asserts them.
EDGE_PROBES = [
    ("decimal-three-max", "\\255", True, True, "the largest value a decimal escape may spell"),
    ("decimal-over-value", "\\256", False, False, "value bound enforced by the scanner"),
    ("decimal-surplus-digit", "\\2555", True, True, "greedy: \\255 then a content digit"),
    ("unicode-below-private-use", "\\u{110000}", True, True,
     "not a Unicode scalar value; the reference does not range-check, so neither does the description"),
    ("unicode-max-value", "\\u{7FFFFFFF}", True, True, "the reference's own ceiling"),
    ("unicode-over-value", "\\u{80000000}", False, True,
     "documented over-acceptance: the reference says \"UTF-8 value too large\" here, the description has no value bound"),
    ("unicode-over-value-leading-zeros", "\\u{0000000000000000000000080000000}", False, True,
     "leading zeros do not help: the bound is on the value, not on the digit count"),
    ("hex-one-digit", "\\x4", False, False, "\\x needs exactly two hex digits, on both sides"),
    ("hex-two-then-digit", "\\x41f", True, True, "\\x41 then a content digit, as for \\ddd"),
]
UNICODE_MAX_ACCEPTED = 0x7FFFFFFF


# ------------------------------------------------------------------ generating inputs

def cases() -> list[tuple[str, str]]:
    """(family, escape body) pairs; the chunk wraps each body in one assignment."""
    out: list[tuple[str, str]] = []
    for d in range(10):
        out.append(("d1", f"\\{d}"))
        out.append(("d1x", f"\\{d}x"))
    for d in range(100):
        out.append(("d2", f"\\{d:02d}"))
        out.append(("d2x", f"\\{d:02d}x"))
    for v in range(1000):                      # the whole value boundary, 000-999
        out.append(("d3", f"\\{v:03d}"))
    for v in range(1000):                      # value boundary x greedy-longest interaction
        out.append(("d3plus", f"\\{v:03d}7"))
    d4 = {v for v in range(10000) if v % 7 == 0} | set(range(2500, 2601))
    for v in sorted(d4):                       # four-digit runs: sample plus the boundary band
        out.append(("d4", f"\\{v:04d}"))
    for first in range(100):                   # short escape followed by a digit run
        for tail in ("9", "99", "999"):
            out.append(("d2tail", f"\\{first:02d}{tail}"))
    rng = random.Random(MIX_SEED)
    for _ in range(1500):
        out.append(("mix", "".join(rng.choices(MIX_UNITS, k=rng.randrange(1, 7)))))
    return out


# ------------------------------------------------------------------ the reference model

def reference_accepts(body: str) -> bool:
    """Model of the reference lexer, restricted to the alphabet this script generates.

    Reads at most three decimal digits after a backslash and refuses the escape when the value they
    spell exceeds 255 -- the order `read_escape` uses, and the whole subject of this differential.
    The rest follows the published escape set. Deliberately naive: no lookahead, no grammar.
    """
    i, n = 0, len(body)
    while i < n:
        c = body[i]
        if c in ('"', "\r", "\n", "\0"):
            return False
        if c != "\\":
            i += 1
            continue
        i += 1
        if i >= n:
            return False
        d = body[i]
        if d.isdigit():
            j = i
            while j < n and j < i + 3 and body[j].isdigit():
                j += 1
            if int(body[i:j]) > 255:
                return False
            i = j
        elif d in "abfnrtv\\\"'":
            i += 1
        elif d == "x":
            if i + 2 >= n or any(body[k] not in "0123456789abcdefABCDEF" for k in (i + 1, i + 2)):
                return False
            i += 3
        elif d == "z":
            i += 1
            while i < n and body[i] in " \t\v\f\r\n":
                i += 1
        elif d == "u":
            if i + 1 >= n or body[i + 1] != "{":
                return False
            j = i + 2
            while j < n and body[j] in "0123456789abcdefABCDEF":
                j += 1
            if j == i + 2 or j >= n or body[j] != "}":
                return False
            i = j + 1
        else:
            return False
    return True


def luac_verdict(luac: str, path: Path) -> bool:
    return subprocess.run([luac, "-p", str(path)], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def luac_message(luac: str, path: Path) -> str:
    r = subprocess.run([luac, "-p", str(path)], capture_output=True, text=True)
    return "" if r.returncode == 0 else (r.stderr.strip().splitlines() or [""])[0]


# ------------------------------------------------------------------ rule shapes

def shape_text(shape: str, shipped: str) -> str:
    """One shape's description text, derived from the shipped text by anchored rewrites.

    Each rewrite is applied to exactly one occurrence of a whole line; a missing or ambiguous
    anchor is a hard failure, because a control that silently measures a different rule shape is
    worse than no control at all.
    """
    text = shipped
    for old, new in SHAPES[shape]:
        if text.count(old) != 1:
            raise SystemExit(
                f"cannot derive shape {shape!r}: the anchor\n  {old}\nappears {text.count(old)} "
                f"times in {SHIPPED_DESCRIPTION}, expected exactly once. The control shapes are "
                "defined relative to the shipped escape fragments; update this script together "
                "with the rule.")
        text = text.replace(old + "\n", (new + "\n") if new else "", 1)
    return text


# ------------------------------------------------------------------ measurement through the runner

def run_runner(lab: str, workdir: Path, case_defs: list[dict],
               description_text: str, label: str) -> dict[str, dict]:
    """Stage one description plus one manifest of `case_defs` and return per-case runner verdicts.

    `accepted` in each case definition is the *expected* verdict, so `matched` is exactly
    "description agrees with the expectation", and a rejected expectation also carries the failure
    kind the runner must produce: every input this script expects to be refused is refused by the
    reference's *lexer*, so a description that rejects at parse time instead of scan time is a
    disagreement, not a match.
    """
    staged = workdir / f"description-{label}.pyglot"
    staged.write_bytes(description_text.encode("utf-8"))
    manifest = workdir / f"manifest-{label}.json"
    manifest.write_text(json.dumps({"language": staged.name, "cases": case_defs}, indent=1),
                        encoding="utf-8")
    result = subprocess.run([lab, "corpus", str(manifest), "--format", "json"],
                            capture_output=True, text=True, cwd=str(workdir))
    if not result.stdout.strip():
        raise SystemExit(f"the runner produced no verdicts for {label!r}: "
                         f"{result.stderr.strip()[:600]}")
    payload = json.loads(result.stdout)
    if "cases" not in payload:
        raise SystemExit(f"the runner reported no cases for {label!r}: "
                         f"{json.dumps(payload)[:600]} {result.stderr.strip()[:300]}")
    verdicts = {c["name"]: c for c in payload["cases"]}
    missing = [d["name"] for d in case_defs if d["name"] not in verdicts]
    if missing:
        raise SystemExit(f"the runner omitted {len(missing)} cases of {label!r}, e.g. {missing[:3]}")
    verdicts["_protocol"] = {"protocol": payload.get("protocol"), "passed": payload.get("passed"),
                             "failed": payload.get("failed")}
    return verdicts


def write_inputs(workdir: Path, names: list[str], bodies: list[str]) -> list[Path]:
    in_dir = workdir / "inputs"
    in_dir.mkdir(exist_ok=True)
    paths = []
    for name, body in zip(names, bodies):
        path = in_dir / f"{name}.lua"
        path.write_text(PREFIX + body + SUFFIX, encoding="utf-8")
        paths.append(path)
    return paths


def measure_shape(lab: str, luac: str, shipped: str, shape: str, workdir: Path,
                  items: list[tuple[str, str]], oracle: list[bool]) -> dict:
    names = [f"{tag}-{idx:05d}" for idx, (tag, _) in enumerate(items)]
    bodies = [body for _, body in items]
    case_defs = []
    for name, body, accepted in zip(names, bodies, oracle):
        case = {"name": name, "input": f"inputs/{name}.lua", "accepted": accepted}
        if not accepted:
            case["failure_kind"] = "lexical_failure"
        case_defs.append(case)
    verdicts = run_runner(lab, workdir, case_defs, shape_text(shape, shipped), shape)
    protocol = verdicts.pop("_protocol")
    disagreements = [{"name": n, "body": bodies[k], "luac": "accept" if oracle[k] else "reject",
                      "description_accepted": verdicts[n].get("accepted"),
                      "failure_kind": verdicts[n].get("failure_kind")}
                     for k, n in enumerate(names) if not verdicts[n]["matched"]]
    directions: dict[str, int] = {}
    for d in disagreements:
        key = f"luac={d['luac']} / description_accepted={d['description_accepted']}"
        directions[key] = directions.get(key, 0) + 1
    return {"shape": shape, "cases": len(names), **protocol,
            "disagreements": len(disagreements),
            "disagreement_directions": directions,
            "shortest_disagreeing_body": min((d["body"] for d in disagreements), key=len, default=None),
            "first_disagreements": [(d["name"], d["body"], d["luac"]) for d in disagreements[:8]],
            "disagreement_names": [d["name"] for d in disagreements]}


# ------------------------------------------------------------------ escape-edge probe

def probe_edges(lab: str, luac: str, shipped: str, workdir: Path) -> tuple[dict, int]:
    """Measure the neighbouring escape boundaries, reference against description, and assert them.

    The value bound on `\\u{...}` is found by binary search rather than by reading a constant: the
    question the documentation has to answer is "where exactly does the reference stop accepting",
    and leading zeros decide whether that is a length bound or a value bound.
    """
    names = [p[0] for p in EDGE_PROBES]
    bodies = [p[1] for p in EDGE_PROBES]
    paths = write_inputs(workdir, names, bodies)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        reference = list(pool.map(lambda p: luac_verdict(luac, p), paths))
    messages = {n: luac_message(luac, p) for n, p in zip(names, paths) if not luac_verdict(luac, p)}

    lo, hi = 0x7FFF_F000, 0x1_0000_0000
    probe = workdir / "bisect.lua"
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        probe.write_text(f'{PREFIX}\\u{{{mid:x}}}{SUFFIX}', encoding="utf-8")
        if luac_verdict(luac, probe):
            lo = mid
        else:
            hi = mid
    probe.write_text(f'{PREFIX}\\u{{{lo:032x}}}{SUFFIX}', encoding="utf-8")
    leading_zeros_accepted = luac_verdict(luac, probe)

    # The expectation is the reference verdict, so a rejected expectation must name the failure kind
    # the reference's own scanner produces -- which for `\u{80000000}` the description does not
    # produce at all, and that mismatch is the documented divergence this probe asserts.
    case_defs = []
    for n, ref in zip(names, reference):
        case = {"name": n, "input": f"inputs/{n}.lua", "accepted": ref}
        if not ref:
            case["failure_kind"] = "lexical_failure"
        case_defs.append(case)
    verdicts = run_runner(lab, workdir, case_defs, shipped, "edges")
    protocol = verdicts.pop("_protocol")
    rows, bad = [], 0
    for (name, body, ref_expected, desc_expected, note), ref in zip(EDGE_PROBES, reference):
        desc = bool(verdicts[name].get("accepted"))
        row = {"name": name, "escape": body, "reference": "accept" if ref else "reject",
               "description": "accept" if desc else "reject",
               "reference_message": messages.get(name, ""), "note": note}
        rows.append(row)
        if ref != ref_expected:
            print(f"ASSERTION FAILED: {name}: reference verdict is {row['reference']}, "
                  f"documented as {'accept' if ref_expected else 'reject'}", file=sys.stderr)
            bad = 1
        if desc != desc_expected:
            print(f"ASSERTION FAILED: {name}: description verdict is {row['description']}, "
                  f"documented as {'accept' if desc_expected else 'reject'}", file=sys.stderr)
            bad = 1
    if lo != UNICODE_MAX_ACCEPTED:
        print(f"ASSERTION FAILED: the reference accepts up to 0x{lo:X}, documented ceiling "
              f"0x{UNICODE_MAX_ACCEPTED:X}", file=sys.stderr)
        bad = 1
    if not leading_zeros_accepted:
        print("ASSERTION FAILED: the maximum value with leading zeros is refused, so the bound "
              "would be a length bound after all", file=sys.stderr)
        bad = 1
    report = {"unicode_max_accepted_hex": f"0x{lo:X}",
              "unicode_first_rejected_hex": f"0x{hi:X}",
              "max_value_accepted_with_leading_zeros": leading_zeros_accepted,
              "runner_protocol": protocol["protocol"], "cases": len(names), **protocol,
              "edges": rows}
    return report, bad


# ------------------------------------------------------------------ entry point

def description_sha256() -> str:
    """Pin which exact description text a recorded run measured.

    The recorded-evidence file names this hash, so a maintainer re-running the script can tell whether
    they are reproducing the recorded measurement or measuring a description that has since moved. The
    escape fragments are separately pinned by the shape-derivation anchors, which abort if the rule text
    they rewrite is no longer there verbatim.
    """
    return hashlib.sha256(SHIPPED_DESCRIPTION.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Reference differential for the Lua description's escape boundaries")
    ap.add_argument("--lab", required=True,
                    help="pyglot-lab binary built at the revision pinned in tools/pyglot-pin.json")
    ap.add_argument("--luac", default=os.environ.get("LUAC", "luac5.4"),
                    help="reference compiler: luac -p gives the expected verdict (default luac5.4, $LUAC)")
    ap.add_argument("--shape", default="shipped", choices=(*SHAPES, "all"),
                    help="which escape spelling to measure (default: the shipped one)")
    ap.add_argument("--probe-edges", action="store_true",
                    help="measure the \\u{...} value bound and the \\x{2} edge instead of the sweep")
    ap.add_argument("--families", action="store_true",
                    help="print the family sizes and distinct-body count, then exit (needs no tools)")
    ap.add_argument("--expect-disagree", type=int, default=None,
                    help="assert this many disagreements for the measured shape(s)")
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--record", default=None, help="write the full result JSON here")
    ap.add_argument("--keep-workdir", default=None,
                    help="write inputs, manifests and staged descriptions here instead of a temporary directory")
    args = ap.parse_args()

    items = cases()
    families: dict[str, int] = {}
    for tag, _ in items:
        families[tag] = families.get(tag, 0) + 1
    bodies = [b for _, b in items]
    distinct = len(set(bodies))
    if args.families:
        print(json.dumps({"inputs": len(items), "distinct_bodies": distinct,
                          "families": dict(sorted(families.items())),
                          "mix_seed": MIX_SEED, "mix_units": len(MIX_UNITS)}, indent=2))
        return 0

    if not shutil.which(args.luac):
        raise SystemExit(f"{args.luac!r} not found. This differential needs the reference compiler "
                         "for its expected verdict; see the module docstring for requirements.")
    if not Path(args.lab).exists():
        raise SystemExit(f"{args.lab!r} is not a file; pass --lab a pyglot-lab built at the "
                         "revision pinned in tools/pyglot-pin.json.")
    shipped = SHIPPED_DESCRIPTION.read_text(encoding="utf-8")
    version = subprocess.run([args.luac, "-v"], capture_output=True, text=True)
    compiler = ((version.stdout or version.stderr).strip().splitlines() or [args.luac])[0]

    with tempfile.TemporaryDirectory(prefix="lua-escape-differential-") as tmp:
        workdir = Path(args.keep_workdir) if args.keep_workdir else Path(tmp)
        workdir.mkdir(parents=True, exist_ok=True)

        if args.probe_edges:
            report, bad = probe_edges(args.lab, args.luac, shipped, workdir)
            report["reference_compiler"] = compiler
            report["language"] = str(SHIPPED_DESCRIPTION.relative_to(REPO_ROOT))
            report["language_sha256"] = description_sha256()
            print(json.dumps(report, indent=2))
            if args.record:
                Path(args.record).write_text(json.dumps(report, indent=2), encoding="utf-8")
            return bad

        names = [f"{tag}-{idx:05d}" for idx, (tag, _) in enumerate(items)]
        # The same files serve both purposes: luac supplies the expected verdict, the runner
        # reads them again as the corpus inputs, so they stay in place for the whole sweep.
        paths = write_inputs(workdir, names, bodies)
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            oracle = list(pool.map(lambda p: luac_verdict(args.luac, p), paths))
        model = [reference_accepts(b) for b in bodies]
        model_disagree = sorted({items[k][1] for k in range(len(items)) if model[k] != oracle[k]},
                                key=len)
        if model_disagree:
            print(f"NOTE the procedural model disagrees with {args.luac} on "
                  f"{len(model_disagree)} distinct bodies, shortest {model_disagree[0]!r}: the "
                  "model is a second opinion, the compiler stays the expected verdict",
                  file=sys.stderr)

        shapes = tuple(SHAPES) if args.shape == "all" else (args.shape,)
        results = [measure_shape(args.lab, args.luac, shipped, shape, workdir, items, oracle)
                   for shape in shapes]
        report = {"language": str(SHIPPED_DESCRIPTION.relative_to(REPO_ROOT)),
                  "language_sha256": description_sha256(),
                  "reference_compiler": compiler,
                  "inputs": len(items), "distinct_bodies": distinct,
                  "families": dict(sorted(families.items())),
                  "mix_seed": MIX_SEED,
                  "luac_accepts": sum(oracle), "luac_rejects": len(oracle) - sum(oracle),
                  "procedural_model_agreeing_inputs": len(items) - sum(1 for k in range(len(items))
                                                                      if model[k] != oracle[k]),
                  "procedural_model_disagreeing_bodies": model_disagree[:12],
                  "recorded_expectations": EXPECTED_DISAGREEMENTS,
                  "shapes": [{k: v for k, v in r.items() if k != "disagreement_names"}
                             for r in results]}
        sets = {r["shape"]: set(r["disagreement_names"]) for r in results}
        if args.shape == "all":
            report["unbounded_and_union_agree_on_the_same_inputs"] = (
                sets["unbounded"] == sets["long-short-union"])
            report["unbounded_minus_long_only_size"] = len(sets["unbounded"] - sets["long-only"])
        print(json.dumps(report, indent=2))
        if args.record:
            Path(args.record).write_text(json.dumps(
                {**report, "disagreement_names": {r["shape"]: r["disagreement_names"]
                                                  for r in results}}, indent=2), encoding="utf-8")

        bad = 0
        for r in results:
            expected = (args.expect_disagree if args.expect_disagree is not None
                        else EXPECTED_DISAGREEMENTS[r["shape"]])
            if r["disagreements"] != expected:
                print(f"ASSERTION FAILED: shape {r['shape']!r} disagreed on {r['disagreements']} "
                      f"of {r['cases']} inputs, expected {expected}", file=sys.stderr)
                bad = 1
            if args.expect_disagree is None and r["shape"] in EXPECTED_DIRECTIONS and \
                    r["disagreement_directions"] != EXPECTED_DIRECTIONS[r["shape"]]:
                print(f"ASSERTION FAILED: shape {r['shape']!r} disagrees in the directions "
                      f"{r['disagreement_directions']}, expected "
                      f"{EXPECTED_DIRECTIONS[r['shape']]}", file=sys.stderr)
                bad = 1
        if args.shape == "all" and sets["unbounded"] != sets["long-short-union"]:
            print("ASSERTION FAILED: the bounded-union control no longer disagrees on exactly the "
                  "inputs the unbounded rule does -- the equivalence recorded in the docstring and "
                  "in README.md is no longer true", file=sys.stderr)
            bad = 1
        return bad


if __name__ == "__main__":
    raise SystemExit(main())
