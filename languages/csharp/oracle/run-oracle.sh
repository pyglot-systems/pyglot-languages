#!/usr/bin/env bash
# Independent comparison driver: run the pinned reference parser over one C# source file.
#
#   languages/csharp/oracle/run-oracle.sh BUILD_DIR SOURCE.cs [LanguageVersion]
#
# BUILD_DIR receives the restore and build outputs so the repository stays free of generated
# files (this repository ignores only target/, and a `dotnet build` would otherwise drop bin/ and
# obj/ next to the sources). LanguageVersion defaults to CSharp12, the version this description
# pins; the harness also runs the same source at LanguageVersion.Preview to separate a language
# version restriction from a lexical or grammar rejection. Exit status 0 means the parse is
# syntax-clean, 1 means it carries a syntax error, 2 means misuse.
#
# The first run restores Microsoft.CodeAnalysis.CSharp 4.12.0 from the lock file into
# NUGET_PACKAGES (default: BUILD_DIR/packages), so the route works in a fresh checkout with
# network access and nothing else installed. dotnet SDK 9 or newer is required (net9.0 TFM).
set -o pipefail

here=$(cd "$(dirname "$0")" && pwd)
build=${1:?usage: run-oracle.sh BUILD_DIR SOURCE.cs [LanguageVersion]}
source_file=${2:?usage: run-oracle.sh BUILD_DIR SOURCE.cs [LanguageVersion]}
version=${3:-CSharp12}

mkdir -p "$build"
build=$(cd "$build" && pwd)
export NUGET_PACKAGES=${NUGET_PACKAGES:-$build/packages}
props=(-p:BaseIntermediateOutputPath="$build/obj/" -p:OutputPath="$build/bin/")

dotnet restore --locked-mode "$here/CSharpOracle.csproj" "${props[@]}" || exit 2
dotnet build --no-restore -c Debug "$here/CSharpOracle.csproj" "${props[@]}" --nologo -v quiet || exit 2
exec dotnet "$build/bin/CSharpOracle.dll" "$source_file" "$version"
