#!/usr/bin/env python3
"""Differential test of the pyglot-query description against independent oracles.

For every conformance fixture this reports four verdicts side by side:

* the corpus expectation (the language claim, independently reviewed against
  the description and the reference model before it was pinned),
* the description's actual verdict, obtained by running the pinned ``pyglot-lab``
  corpus runner -- so the authored description is consumed by the real scanner
  and parser, not by a reimplementation,
* the preserved Python reference model (``oracle/query_reference_model.py``),
  an independent character-level model of the strict query compiler,
* core's ``compile_query`` verdict, driven through the pinned runner's
  ``search --query`` path.

Framing (the rule this script exists to enforce): the existing core compiler
is a syntax oracle for the description, NOT an oracle for its own correctness.
The fixtures carry independently reviewed verdicts; the differential never
assumes the compiler is right. Any disagreement — between the model and the
compiler, the description and either host, or the corpus and any of them — is
a failure to investigate and report, never silently resolved by picking a side.

``compile_query`` classification through ``search --query`` (the pinned runner
revision has no other front end for the query compiler; ``search`` builds the
description's plan, then calls ``compile_query``, then schema-prepares the
result):

* exit 0 (matches) or exit 1 (no matches): ``compile_query`` accepted the
  query (a success report; schema preparation may also have succeeded),
* exit 2 with protocol kind ``query_syntax``: ``compile_query`` REJECTED,
* exit 2 with protocol kind ``query_schema``: ``compile_query`` ACCEPTED but
  schema preparation rejected the query against this description's own schema.
  That is the expected outcome for almost every fixture: the example names
  (``X``, ``Range``, ``Member``, …) are query-language examples, not node kinds
  of the query grammar itself, so the classification reads the error kind, not
  the exit status alone,
* any other error kind, or exit 2 without a protocol JSON payload: a tooling,
  argument or grammar problem — this script fails loudly instead of guessing.

Resource policy is asserted separately and for its reasons: the grammar
accepts all four boundary fixtures (``resource-policy.json``), and the host
rejects exactly the two oversized inputs with its policy messages ("query
exceeds 16 KiB limit", "query nesting exceeds 128 nodes"). The description
must never claim the grammar itself rejects oversized input; this script is
what keeps that claim honest in the other direction too.

Randomized differential: the default run adds a deterministic subset drawn
from the contribution's seed-193 stream (the first N random inputs and the
first N generated/mutated inputs — reaching the generated family consumes the
random family's stream draws first, exactly as the contribution's sweep did).
For each sampled input the model, the description (batched through one
temporary corpus manifest) and ``compile_query`` must agree. Sampled inputs
assert AGREEMENT ONLY: the temporary manifest carries a placeholder failure
category for model-rejected samples solely to satisfy the manifest schema, and
that placeholder is never compared — only acceptance is. Sample sizes are far
below the host resource bounds, so no sample conflates syntax with policy.

``--full`` additionally runs the contribution's complete sweep (seed 193:
30,000 random + 10,000 generated/mutated, both model sides compared on
acceptance and raw tree, counts asserted against the recorded result) and a
wider capped Rust-side sample (``--rust-samples``, default 1000). The full
sweep itself is cheap (~2 s); the Rust-side sample costs one ``search``
invocation per sample (~5 ms each). ``--full`` is a separate expensive check
and never part of the default verification cycle.

Exit status: 0 when everything agrees or disagrees only as documented.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGUAGE_DIR = ROOT / "languages" / "pyglot-query"
# One combined concise description (a `lexer` section and a `parser` section in
# one source); the corpus manifests name it directly, and the search path gets
# the same bytes through the transport-level section split below.
SOURCE = LANGUAGE_DIR / "language.pyglot"
CORPUS = LANGUAGE_DIR / "corpus.json"
RESOURCE_CORPUS = LANGUAGE_DIR / "resource-policy.json"

# The model is imported from the description directory; never drop a
# __pycache__ (which would embed an absolute host path) into the source tree.
sys.dont_write_bytecode = True
sys.path.insert(0, str(LANGUAGE_DIR / "oracle"))
import query_reference_model as model  # noqa: E402  (path set up above)

# Documented divergences: case name -> host -> (verdict, why). Currently
# EMPTY on purpose: every asserted input agrees across all sides, and a
# disagreement is a failure to report rather than a divergence to absorb. If
# the compiler's behaviour ever changes relative to the description, the
# reviewed host-policy difference belongs here with its reason — asserted,
# never ignored — following the pattern of scripts/check_json_oracle.py.
DOCUMENTED_DIVERGENCES: dict[str, dict[str, tuple[str, str]]] = {}

# The contribution's random-input alphabet and stream parameters, preserved so
# the sampled differential draws from the same deterministic stream.
SUBSET_PER_FAMILY = 150
FULL_RUST_SAMPLES = 1000
# The runner's search path needs one input document; it is only ever read
# after the query is compiled and schema-prepared, and every fixture/query
# under test fails before matching, but it must be a document the description
# itself accepts so a future schema-valid query still exercises the path.
MINIMAL_INPUT = "(X)\n"
# Placeholder failure category for temporary-manifest samples that the model
# rejects. The corpus runner requires a category on every rejected case; this
# one exists only to satisfy the manifest schema and is never compared.
PLACEHOLDER_FAILURE_KIND = "unexpected_token"


def find_lab(explicit: str | None) -> str:
    candidate = explicit or os.environ.get("PYGLOT_LAB") or shutil.which("pyglot-lab")
    if candidate is None:
        raise SystemExit(
            "pyglot-lab not found; pass --lab PATH or set PYGLOT_LAB to the runner built from "
            "the revision declared in tools/pyglot-pin.json"
        )
    return candidate


def split_sections(source: str) -> tuple[str, str]:
    """Cut the combined description for the runner's split-file ``search`` transport.

    The runner's search path still loads a grammar file and a lexer file (only the
    corpus command takes a combined manifest), so feeding the adopted combined
    description to ``compile_query`` needs a transport-level split at the file's own
    top-level section markers — the same boundary the combined front end cuts, with
    no re-authored rules on either side. One mechanical adaptation is required: the
    combined front end resolves grammar references against the lexer section's
    emitted identities, while the split grammar front end needs them *declared*, so
    each non-fragment, non-skipped lexer rule name is re-declared as a ``terminal``
    line — derivable from the lexer text itself, and quoted-literal rules such as
    ``"("`` need no declaration because an inline literal carries its own terminal
    identity. The oracle's independence is untouched: ``compile_query`` is still
    core's, and the lexical rules and productions are carried verbatim.
    """
    lines = source.splitlines()
    try:
        lexer_at = lines.index("lexer")
        parser_at = lines.index("parser", lexer_at + 1)
    except ValueError:
        raise SystemExit(f"{SOURCE}: no top-level `lexer`/`parser` section markers to split")
    lexer_body = lines[lexer_at + 1:parser_at]
    declarations = []
    for line in lexer_body:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("fragment"):
            continue
        if "-> skip" in stripped or stripped.startswith('"') or "=" not in stripped:
            continue
        declarations.append(f"terminal {stripped.split('=', 1)[0].strip()}")
    return ("\n".join(lexer_body), "\n".join(declarations + [""] + lines[parser_at + 1:]))


def run_lab(lab: str, arguments: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([lab, *arguments], capture_output=True, text=True)


def run_corpus_manifest(lab: str, manifest: Path) -> dict[str, dict]:
    """Run one corpus manifest and return {case name: result row}.

    Fails loudly on any protocol-level error (the manifest or the description
    is malformed): only per-case rows are compared, never exit-status guesses.
    """
    result = run_lab(lab, ["corpus", str(manifest), "--format", "json"])
    if not result.stdout.strip():
        raise SystemExit(f"corpus runner produced no protocol output for {manifest}:\n{result.stderr}")
    payload = json.loads(result.stdout)
    if payload.get("ok") is False or "cases" not in payload:
        raise SystemExit(f"corpus runner failed on {manifest}: {payload}")
    return {row["name"]: row for row in payload["cases"]}


def compile_query_verdict(lab: str, source: str, minimal_input: Path,
                          split_pair: tuple[Path, Path]) -> tuple[bool, str]:
    """Drive core's compile_query through the runner's search path.

    ``split_pair`` is (grammar path, lexer path): the adopted combined file's
    section bodies cut for the split-file transport, written once into the run's
    temporary directory (the search command's file transport predates combined
    manifests; see ``split_sections``).

    Returns (accepted, detail). ``accepted`` is the compile_query verdict;
    a ``query_schema`` error means compile_query accepted and schema
    preparation rejected, which still counts as a syntax acceptance.
    """
    grammar_path, lexer_path = split_pair
    result = run_lab(
        lab,
        ["search", "--grammar", str(grammar_path), "--lexer", str(lexer_path),
         "--query", source, "--input", str(minimal_input), "--format", "json"],
    )
    if result.returncode in (0, 1):
        payload = json.loads(result.stdout)
        if payload.get("ok") is not True:
            raise SystemExit(f"search returned success status with a non-success payload: {payload}")
        return True, "accepted-and-prepared"
    if result.returncode == 2:
        if not result.stdout.strip():
            raise SystemExit(
                f"search exited 2 without protocol output (argument or tooling error):\n{result.stderr}"
            )
        payload = json.loads(result.stdout)
        kind = payload.get("kind")
        message = payload.get("message", "")
        # Schema-preparation messages can echo the whole query back; keep the
        # detail bounded so the report stays readable on boundary fixtures.
        if len(message) > 80:
            message = message[:77] + "..."
        if kind == "query_syntax":
            return False, f"query_syntax: {message}"
        if kind == "query_schema":
            return True, f"query_schema (compile_query accepted; schema prep: {message})"
        raise SystemExit(f"search reported unexpected error kind {kind!r}: {payload}")
    raise SystemExit(f"search exited {result.returncode} unexpectedly: {result.stderr}")


def build_sample_manifest(directory: Path, samples: list[tuple[str, str, bool]]) -> Path:
    """Write a temporary corpus manifest over sampled inputs.

    ``samples`` is a list of (case name, source, model-accepted). The expected
    acceptance is the model's verdict — the differential claim is agreement
    between the three implementations — and the failure category is the
    documented placeholder (never compared; see module docstring).
    """
    cases = []
    for name, source, accepted in samples:
        path = directory / f"{name}.pgq"
        path.write_bytes(source.encode("utf-8"))
        case = {"name": name, "input": f"{name}.pgq", "accepted": accepted}
        if not accepted:
            case["failure_kind"] = PLACEHOLDER_FAILURE_KIND
        cases.append(case)
    manifest = {
        "language": SOURCE.name,
        "cases": cases,
    }
    # The runner resolves manifest references inside the manifest directory,
    # so the combined description is copied into the temporary directory.
    shutil.copyfile(SOURCE, directory / SOURCE.name)
    manifest_path = directory / "samples.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return manifest_path


def sampled_differential(
    lab: str,
    samples: list[tuple[str, str]],
    temporary: Path,
    problems: list[str],
    split_pair: tuple[Path, Path],
) -> int:
    """Compare model, description and compile_query over sampled sources.

    Returns the number of disagreements. Each disagreement is reported with
    all three verdicts; none is silently resolved.
    """
    # Guard: sampled inputs must stay far below the host resource bounds so a
    # sample can never conflate a syntax verdict with resource policy.
    for _, source in samples:
        if len(source.encode("utf-8")) > 4096:
            problems.append(f"sample unexpectedly large ({len(source.encode())} bytes); "
                            "the sampled differential must stay below host resource policy")
    manifest_samples = []
    model_verdicts = {}
    for name, source in samples:
        accepted = model.strict(source) is not None
        model_verdicts[name] = accepted
        manifest_samples.append((name, source, accepted))
    rows = run_corpus_manifest(lab, build_sample_manifest(temporary, manifest_samples))
    disagreements = 0
    for name, source in samples:
        row = rows[name]
        description_accepted = bool(row["accepted"])
        compiler_accepted, detail = compile_query_verdict(lab, source, temporary / "minimal.pgq", split_pair)
        model_accepted = model_verdicts[name]
        if not (description_accepted == model_accepted == compiler_accepted):
            disagreements += 1
            problems.append(
                f"{name}: sources disagree — model={model_accepted} description={description_accepted} "
                f"compile_query={compiler_accepted} ({detail}) for {source!r}"
            )
    return disagreements


def sweep_samples(count: int) -> list[tuple[str, str]]:
    """The first ``count`` random inputs of the seed-193 stream."""
    rng = random.Random(model.SWEEP_SEED)
    return [(f"rnd-{i:05d}", source)
            for i, source in enumerate(model.random_samples(count, rng))]


def generated_samples(count: int) -> list[tuple[str, str]]:
    """The first ``count`` generated/mutated inputs of the seed-193 stream.

    The contribution's sweep drew the random family first, so reproducing its
    generated family consumes the random family's stream draws before the
    generator runs.
    """
    rng = random.Random(model.SWEEP_SEED)
    for _ in range(model.RANDOM_COUNT):
        rng.choices(model.SWEEP_ALPHABET, k=rng.randrange(25))
    return [(f"gen-{i:05d}", model.generated_sample(rng)) for i in range(count)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lab", help="path to the pyglot-lab runner binary (default: $PYGLOT_LAB or PATH)")
    parser.add_argument("--full", action="store_true",
                        help="also run the contribution's complete seed-193 sweep and a wider "
                             "Rust-side sample; expensive, never part of the default cycle")
    parser.add_argument("--rust-samples", type=int, default=FULL_RUST_SAMPLES,
                        help=f"Rust-side sample size for --full (default {FULL_RUST_SAMPLES})")
    parser.add_argument("--subset", type=int, default=SUBSET_PER_FAMILY,
                        help=f"default-run subset size per family (default {SUBSET_PER_FAMILY})")
    parser.add_argument("--keep-temp", action="store_true", help="keep the temporary differential directory")
    args = parser.parse_args()

    lab = find_lab(args.lab)
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    problems: list[str] = []
    used_divergences: set[tuple[str, str]] = set()

    # --- 1. the description against its own conformance corpus -------------
    rows = run_corpus_manifest(lab, CORPUS)
    for case in corpus["cases"]:
        row = rows[case["name"]]
        if not row["matched"]:
            problems.append(f"{case['name']}: the description fails its own corpus expectation "
                            f"(actual accepted={row['accepted']}, kind={row.get('failure_kind')}, span={row.get('span')})")

    # --- 2. the resource-policy group: the grammar accepts all four --------
    resource_rows = run_corpus_manifest(lab, RESOURCE_CORPUS)
    for name, row in resource_rows.items():
        if not row["matched"]:
            problems.append(f"resource-policy/{name}: the grammar must accept every boundary input "
                            f"(host resource policy is not grammar); actual accepted={row['accepted']}")

    # --- 3. fixture table: expectation vs model vs compiler ----------------
    print(f"{'fixture':32s} {'corpus':>7s} {'model':>7s} {'compile_query':>14s}  note")
    temporary = Path(tempfile.mkdtemp(prefix="pyglot-query-oracle-"))
    try:
        minimal = temporary / "minimal.pgq"
        minimal.write_text(MINIMAL_INPUT, encoding="utf-8")
        # One section split for the whole run: the search command's split-file
        # transport, carrying the adopted combined description's own section bodies.
        lexer_section, parser_section = split_sections(SOURCE.read_text(encoding="utf-8"))
        split_lexer = temporary / "combined-lexer.lex"
        split_grammar = temporary / "combined-grammar.pyglot"
        split_lexer.write_text(lexer_section, encoding="utf-8")
        split_grammar.write_text(parser_section, encoding="utf-8")
        split_pair = (split_grammar, split_lexer)
        for case in corpus["cases"]:
            source = (LANGUAGE_DIR / case["input"]).read_text(encoding="utf-8")
            expected = bool(case["accepted"])
            model_accepted = model.strict(source) is not None
            compiler_accepted, detail = compile_query_verdict(lab, source, minimal, split_pair)
            note = ""
            if model_accepted != expected:
                problems.append(f"{case['name']}: reference model disagrees with the corpus expectation "
                                f"(model={model_accepted}, corpus={expected}) — report, do not pick a side")
                note += "MODEL-CORPUS "
            if compiler_accepted != expected:
                problems.append(f"{case['name']}: core compile_query disagrees with the corpus expectation "
                                f"(compiler={compiler_accepted} [{detail}], corpus={expected}) — report, do not pick a side")
                note += "COMPILER-CORPUS "
            for host, accepted in (("model", model_accepted), ("compile_query", compiler_accepted)):
                if not accepted and host in DOCUMENTED_DIVERGENCES.get(case["name"], {}):
                    used_divergences.add((case["name"], host))
            print(f"{case['name']:32s} {str(expected):>7s} {str(model_accepted):>7s} "
                  f"{str(compiler_accepted):>14s}  {note}{detail if not compiler_accepted else ''}")

        # --- 4. resource-policy hosts: verdicts AND rejection reasons -------
        policy_expectations = {
            # name: (model/compiler accepted, rejection-reason substring when rejected)
            "nesting-depth-128": (True, None),
            "nesting-depth-129": (False, "nesting exceeds 128 nodes"),
            "byte-limit-16384": (True, None),
            "byte-limit-16385": (False, "16 KiB limit"),
        }
        for name, (expected_accepted, reason) in policy_expectations.items():
            source = (LANGUAGE_DIR / "fixtures" / "resource-policy" / f"{name}.pgq").read_text(encoding="utf-8")
            model_accepted = model.strict(source) is not None
            compiler_accepted, detail = compile_query_verdict(lab, source, minimal, split_pair)
            grammar_accepted = bool(resource_rows[name]["accepted"])
            if not (grammar_accepted and model_accepted == expected_accepted == compiler_accepted):
                problems.append(f"resource-policy/{name}: expected grammar-accept with model/compiler={expected_accepted}; "
                                f"got grammar={grammar_accepted} model={model_accepted} compiler={compiler_accepted}")
            if not expected_accepted and reason is not None and reason not in detail:
                problems.append(f"resource-policy/{name}: rejection reason is host resource policy, not syntax; "
                                f"expected a message containing {reason!r}, got {detail!r}")
            print(f"resource-policy/{name:19s} {str(expected_accepted):>7s} {str(model_accepted):>7s} "
                  f"{str(compiler_accepted):>14s}  grammar={grammar_accepted}; {detail}")

        # --- 5. deterministic random subset (default run) ------------------
        subset = sweep_samples(args.subset) + generated_samples(args.subset)
        subset_disagreements = sampled_differential(lab, subset, temporary, problems, split_pair)
        print("-" * 96)
        print(f"{len(subset)} sampled inputs (seed-193 stream prefix, {args.subset} per family): "
              f"{subset_disagreements} disagreements")

        # --- 6. --full: the contribution's complete sweep + wider sample ---
        if args.full:
            print("-" * 96)
            print("running the contribution's complete seed-193 sweep (both model sides) ...")
            observed = model.sweep()
            print(f"sweep observed: {json.dumps(observed)}")
            print(f"recorded:       {json.dumps(model.RECORDED_COUNTS)}")
            if observed != model.RECORDED_COUNTS:
                problems.append(f"full sweep counts differ from the recorded result: {observed}")
            half = max(1, args.rust_samples // 2)
            full_sample = sweep_samples(half) + generated_samples(args.rust_samples - half)
            print(f"running Rust-side differential over {len(full_sample)} further samples ...")
            full_disagreements = sampled_differential(lab, full_sample, temporary, problems, split_pair)
            print(f"{len(full_sample)} samples: {full_disagreements} disagreements")
    finally:
        if args.keep_temp:
            print(f"temporary directory kept: {temporary}")
        else:
            shutil.rmtree(temporary, ignore_errors=True)

    for name, hosts in DOCUMENTED_DIVERGENCES.items():
        for host in hosts:
            if (name, host) not in used_divergences:
                problems.append(f"{name}/{host}: documented divergence was never exercised — "
                                "the fixture, the oracle or the table is out of date")

    print("-" * 96)
    if problems:
        print("\n".join(f"FAIL  {problem}" for problem in problems))
        return 1
    print("OK  corpus, reference model and core compile_query agree on every fixture and sample; "
          "resource-policy rejections carry their policy reasons")
    return 0


if __name__ == "__main__":
    sys.exit(main())