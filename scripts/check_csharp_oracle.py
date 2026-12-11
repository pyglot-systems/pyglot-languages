#!/usr/bin/env python3
"""Check C# manifest claims against the pinned Roslyn syntax channel.

The local driver is built once outside the checkout, then invoked for every corpus and
coverage-gap fixture. Its syntaxErrors channel is compared; language-version and
compilation diagnostics are intentionally not treated as parser evidence.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGUAGE_DIR = ROOT / "languages" / "csharp"
PROJECT = LANGUAGE_DIR / "oracle" / "CSharpOracle.csproj"


def run(command: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, capture_output=True, text=True, env=env)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--build-dir", type=Path, required=True,
                        help="external directory for all restore/build output")
    parser.add_argument("--dotnet", default="dotnet", help=".NET SDK command")
    args = parser.parse_args()

    build_dir = args.build_dir.resolve()
    build_dir.mkdir(parents=True, exist_ok=True)
    props = [f"-p:BaseIntermediateOutputPath={build_dir / 'obj'}/",
             f"-p:OutputPath={build_dir / 'bin'}/"]
    env = os.environ.copy()
    env["NUGET_PACKAGES"] = str(build_dir / "packages")
    restore = run([args.dotnet, "restore", "--locked-mode", str(PROJECT), *props], env=env)
    if restore.returncode:
        sys.stderr.write(restore.stdout + restore.stderr)
        return restore.returncode
    build = run([args.dotnet, "build", "--no-restore", "-c", "Debug", str(PROJECT),
                 *props, "--nologo", "-v", "quiet"], env=env)
    if build.returncode:
        sys.stderr.write(build.stdout + build.stderr)
        return build.returncode

    oracle = build_dir / "bin" / "CSharpOracle.dll"
    manifests = [("conformance", LANGUAGE_DIR / "corpus.json", False),
                 ("coverage gap", LANGUAGE_DIR / "coverage-gaps.json", True)]
    failures: list[str] = []
    checks = 0
    for claim, manifest_path, is_gap_manifest in manifests:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for case in manifest["cases"]:
            checks += 1
            expected_syntax_errors = False if is_gap_manifest else not case["accepted"]
            source = LANGUAGE_DIR / case["input"]
            result = run([args.dotnet, str(oracle), str(source), "CSharp12"], env=env)
            if result.returncode not in (0, 1):
                failures.append(f"{case['name']}: oracle exited {result.returncode}: {result.stderr.strip()}")
                continue
            try:
                observed = json.loads(result.stdout)
            except json.JSONDecodeError as error:
                failures.append(f"{case['name']}: oracle did not emit JSON ({error})")
                continue
            actual_syntax_errors = observed.get("hasSyntaxErrors")
            expected_exit = 1 if expected_syntax_errors else 0
            if actual_syntax_errors is not expected_syntax_errors or result.returncode != expected_exit:
                failures.append(
                    f"{case['name']} ({claim}): expected syntaxErrors={expected_syntax_errors}, "
                    f"got {actual_syntax_errors} (exit {result.returncode})")
    print(f"{checks} C# fixtures checked against Roslyn's CSharp12 syntax channel, "
          f"{len(failures)} failed")
    for failure in failures:
        print(f"FAIL  {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
