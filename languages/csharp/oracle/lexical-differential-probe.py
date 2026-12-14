#!/usr/bin/env python3
"""Lexical differential probe for the C# combined-concise adoption.

The adoption replaced nine whole-rule raw regexes with native concise
expressions and folded the split pair into one combined source. The shipped
manifests pin what the corpus exercises; this probe pins what the corpus does
not: the boundary classes around the rewritten rules — digit-separator runs
(including the adversarial trailing separator), every numeral continuation and
suffix shape, every escape at both sides of each cardinality bound, verbatim
strings with doubled quotes at the end of input, comment nesting and
terminator edges (NEL, LINE SEPARATOR, PARAGRAPH SEPARATOR included), and
Unicode identifiers with combining marks and joiners.

Method: a seeded generator (seed 20261213, below) emits 1117 inputs. Each input
is scanned by `pyglot-lab scan` with the retired raw lexer and the native lexer
section, against each of the two verified core revisions named in
tools/pyglot-pin.json; the per-route JSON outputs are compared byte-for-byte.
The expected result is zero diffs: the native spelling must accept, reject and
segment exactly what the raw pair did on every generated boundary input. A
single diff is a migration defect to root-cause, not noise to report around.

Reproduction (from a checkout; the split lexer is recovered from an ancestor
revision still carrying it):

    jj file show -r yvuwyvmn languages/csharp/lexer.lex > /tmp/old.lex
    awk '/^lexer$/{f=1;next} /^parser$/{f=0} f' languages/csharp/language.pyglot > /tmp/new.lex
    python3 languages/csharp/oracle/lexical-differential-probe.py \\
        --runner-a BUILD_A/pyglot-lab --runner-b BUILD_B/pyglot-lab \\
        --old-lexer /tmp/old.lex --new-lexer /tmp/new.lex

where BUILD_A resolves core 2366c222db7a473b63dc796d892bbe7ac672fad3 through
Cargo.lock and BUILD_B is the same runner rebuilt with the dependency rev
rewritten to dcb2492c5010ce1499e8e94865930525215a052d — the two core revisions the
collection pinned at the time of the recorded run, not what tools/pyglot-pin.json
names today (any two runner builds, or one build passed twice as a degenerate control,
are what the flags actually ask for). One scan is one fresh process (a plan build per scan),
so the full 4 × 1117-scan run takes on the order of ninety minutes in a debug
build. Inputs are migration evidence for the spelling change, not shipped
corpus cases: they stay a recorded measurement, not a maintained conformance
claim.
"""

import argparse
import os
import random
import subprocess
import sys
import time

# Inputs are generated from this seed and nothing else; do not "improve" the
# generator without recording that the recorded measurement predates the change.
SEED = 20261213


def generate_inputs():
    """Return a list of (name, source) — deterministic for a given seed."""
    random.seed(SEED)

    def digit_run(nmax=3):
        out = ["1", "0", "42", "1000000"]
        for _ in range(60):
            g = random.randint(1, nmax)
            parts = [
                "".join(
                    random.choice("0123456789") if i else random.choice("123456789")
                    for i in range(random.randint(1, 3))
                )
            ]
            for _ in range(g):
                parts.append(
                    "".join(random.choice("0123456789") for _ in range(random.randint(1, 3)))
                )
            out.append("_".join(parts))
            if random.random() < 0.15:
                out[-1] = out[-1] + "_"  # adversarial trailing separator (must fail on both)
            if random.random() < 0.1:
                out.append(out[-1] + "__" + "__".join(random.choice("01") for _ in range(2)))
        return out

    ints = digit_run()
    ints += ["0x" + s for s in digit_run(2)]
    ints += ["0X" + "F_1", "0b" + "".join(random.choice("01") for _ in range(3))]
    ints += ["0b1_0_1", "0xF_F", "0x1__2"]
    for s in ["u", "U", "l", "L", "ul", "UL", "Lu", "lu", "LU", "lU", "Lu", "ul"]:
        ints += [p + s for p in random.sample(ints[:20], 6)]

    reals = []
    for d in random.sample(digit_run(), 25):
        reals += [d + ".", "1.f", "1.f", "1.e3", "1.e+3", "1.e-3", "1.E3f", d + ".5",
                  d + ".5f", d + "e9m", ".5", ".5f", ".5e1", "1.f", "1.d", "1.m",
                  "1.F", "1.D", "1.M"]
    reals += ["1__2.3__4", "0.0", ".0e0f", "1.5E+3F"]

    esc = ["\\'", '\\"', "\\\\", "\\0", "\\a", "\\b", "\\f", "\\n", "\\r", "\\t",
           "\\v", "\\?", "\\x41", "\\x1F", "\\x0A", "\\u0041", "\\u1F5E",
           "\\U0001F600", "\\xA", "\\x1234", "\\uABCD", "\\U0010FFFF"]
    chars = ["'" + e + "'" for e in esc]
    chars += ["'a'", "'Z'", "'0'", "' '", "'\\'"]
    for bad in ["'ab'", "'\\x'", "'\\x12345'", "'\\u12'", "'\n'", "''", "'\\q'"]:
        chars.append(bad)

    strs = ['""', '"a"', '" a b c"'.replace(" a", "a")] + ['"x' + e + 'y"' for e in esc]
    strs += ['"line1\\nline2"']
    for bad in ['"unterminated', '"a\\\nb"', '"x\\z"']:
        strs.append(bad)

    verbs = ['@""', '@"a"', '@"a""b"', '@"C:\\templates\\readme.md"', '@"line1\nline2"',
             '@"say ""hi"""', '@"trail""', '@"x""""y"']

    ids = ["x", "_x", "__", "var", "async", "await", "get", "set", "init", "yield",
           "partial", "@" + "int", "@_", "@if", "a1", "a_1", "Widget", "é", "Ω",
           "Ꭰx", "a٠b", "a‍b", "x\u0300y", "ab_12", "@" + "if"]

    comments = ["// line", "// end after code 42", "// NEL\u0085 tail", "// LS\u2028 tail",
                "// PS\u2029 tail", "/*b*/", "/**/", "/* * / */", "/*a*b**/",
                "/* // inner */", "/*/", "/* unterminated **", "/* /* */", "/**/x"]

    ws = [" ", "\t", "\n", "\r\n", "\x0b", "", "\u0085", "\u2028", "\u2029",
          "\u00a0", "\u3000", "  \t \n"]

    fail_single = ["1_", "0x", "0b", "1.5.", "`", "\u00a0x", "x\ty"]

    cat = 0
    inputs = []
    for pool, name in [(ints, "int"), (reals, "real"), (chars, "char"), (strs, "str"),
                       (verbs, "verb"), (ids, "id"), (comments, "comment"),
                       (fail_single, "fail")]:
        for x in pool[:200]:
            inputs.append((f"{name}-{cat}", x))
            cat += 1
    for k in range(600):
        n = random.randint(2, 7)
        parts = []
        for _ in range(n):
            pool = random.choice([ints, reals, chars, strs, verbs, ids, comments])
            parts.append(random.choice(pool[:150]))
        inputs.append((f"mix-{k}", random.choice(ws).join(parts)))
    return inputs


def scan(runner, lexer, src, timeout=60):
    t0 = time.time()
    try:
        r = subprocess.run(
            [runner, "scan", lexer, "--input", src, "--format", "json"],
            capture_output=True, text=True, timeout=timeout,
        )
        return r.stdout, time.time() - t0, None
    except subprocess.TimeoutExpired:
        return "", time.time() - t0, "TIMEOUT"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runner-a", required=True,
                    help="first pyglot-lab build (recorded run: the one resolving core 2366c222…)")
    ap.add_argument("--runner-b", required=True,
                    help="second pyglot-lab build (recorded run: core dcb2492c…, the rev pinned then)")
    ap.add_argument("--old-lexer", required=True, help="retired raw lexer.lex (split form)")
    ap.add_argument("--new-lexer", required=True, help="native lexer section (split form)")
    ap.add_argument("--workdir", default="probe-run", help="where inputs and outputs go")
    args = ap.parse_args()

    indir = os.path.join(args.workdir, "in")
    outdir = os.path.join(args.workdir, "out")
    os.makedirs(indir, exist_ok=True)
    os.makedirs(outdir, exist_ok=True)

    inputs = generate_inputs()
    for name, src in inputs:
        with open(os.path.join(indir, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(src + "\n")
    print(f"inputs={len(inputs)} seed={SEED}", flush=True)

    diffs = timeouts = 0
    slowest = (0.0, "")
    for name, _ in inputs:
        src = os.path.join(indir, name + ".txt")
        for route, runner in (("A", args.runner_a), ("B", args.runner_b)):
            for side, lexer in (("old", args.old_lexer), ("new", args.new_lexer)):
                out, dt, err = scan(runner, lexer, src)
                if dt > slowest[0]:
                    slowest = (dt, f"{route}/{side}/{name}")
                if err:
                    timeouts += 1
                    print(f"TIMEOUT {route} {side} {name}", flush=True)
                    out = "TIMEOUT"
                with open(os.path.join(outdir, f"{route}-{side}-{name}.json"), "w") as f:
                    f.write(out)
        for route in ("A", "B"):
            o = open(os.path.join(outdir, f"{route}-old-{name}.json")).read()
            n = open(os.path.join(outdir, f"{route}-new-{name}.json")).read()
            if o != n:
                diffs += 1
                print(f"DIFF {route} {name}\n  old: {o[:400]}\n  new: {n[:400]}", flush=True)
    print(f"PROBE_DONE inputs={len(inputs)} scans={4 * len(inputs)} "
          f"diffs={diffs} timeouts={timeouts} slowest={slowest[0]:.2f}s {slowest[1]}",
          flush=True)
    return 1 if diffs or timeouts else 0


if __name__ == "__main__":
    sys.exit(main())
