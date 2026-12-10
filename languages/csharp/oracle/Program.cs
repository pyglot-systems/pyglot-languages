// Roslyn differential harness for the Pyglot C# language description.
//
// Why the three channels are kept apart: a lexical or grammar gap, a language-version
// restriction and a semantic compilation error look identical in a flat diagnostic list, and
// only the first one is evidence about this description. The harness therefore runs the same
// source through two full pipeline passes (pinned version and Preview) and reports:
//
//   syntaxErrors               -- parse-tree errors that also occur at LanguageVersion.Preview,
//                                 where no version gate can fire, so they are pure lexical or
//                                 syntactic rejections. This is the channel the description is
//                                 compared against.
//   languageVersionDiagnostics -- errors present at the pinned version and absent at Preview.
//                                 Diffing the two passes covers both the parse-stage gates and
//                                 the compilation-stage ones (CS9058 "feature not available" and
//                                 friends), which a diagnostic-id allow list would have to
//                                 enumerate per compiler release.
//   compilerDiagnostics        -- errors that appear only in the compilation stage of the
//                                 Preview pass: binding, undeclared names, missing metadata.
//                                 Recognition evidence ignores this channel; a scanner or parser
//                                 does not bind names.
//
// Usage: CSharpOracle <source.cs> [LanguageVersion]   (default CSharp12)
// Exit status: 0 when the pinned-version parse is syntax-clean, 1 when it is not, 2 on misuse.
using System.Globalization;
using System.Text;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;

if (args.Length < 1)
{
    Console.Error.WriteLine("usage: CSharpOracle <source.cs> [LanguageVersion]");
    return 2;
}

if (!Enum.TryParse(args.Length > 1 ? args[1] : "CSharp12", ignoreCase: true, out LanguageVersion languageVersion) ||
    !Enum.IsDefined(typeof(LanguageVersion), languageVersion))
{
    Console.Error.WriteLine($"unknown language version: {(args.Length > 1 ? args[1] : string.Empty)}");
    return 2;
}

CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentUICulture = CultureInfo.InvariantCulture;

var path = Path.GetFullPath(args[0]);
var source = File.ReadAllText(path, new UTF8Encoding(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true));

var trustedAssemblies = AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES") as string
    ?? throw new InvalidOperationException("runtime did not provide trusted platform assemblies");
var references = trustedAssemblies
    .Split(Path.PathSeparator)
    .Where(candidate => candidate.EndsWith(".dll", StringComparison.OrdinalIgnoreCase))
    .Select(candidate => (MetadataReference)MetadataReference.CreateFromFile(candidate))
    .ToArray();

var pinned = RunPipeline(source, path, languageVersion, references);
var preview = RunPipeline(source, path, LanguageVersion.Preview, references);

// Set difference over stable diagnostic keys: the pinned pass minus the Preview pass is exactly
// what the pinned version forbids, whatever id the compiler happened to use for it.
var syntaxErrors = preview.parseErrors.Values.OrderBy(Start).ToArray();
var versionGated = pinned.allErrors.Keys
    .Where(key => !preview.allErrors.ContainsKey(key))
    .Select(key => pinned.allErrors[key])
    .OrderBy(Start)
    .ToArray();
var semanticErrors = preview.allErrors.Keys
    .Where(key => !preview.parseErrors.ContainsKey(key))
    .Select(key => preview.allErrors[key])
    .OrderBy(Start)
    .ToArray();

Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(new
{
    oracle = "Microsoft.CodeAnalysis.CSharp",
    packageVersion = typeof(CSharpSyntaxTree).Assembly.GetName().Version?.ToString(),
    languageVersion = languageVersion.ToString(),
    languageVersionEnumValues = Enum.GetNames<LanguageVersion>(),
    hasSyntaxErrors = syntaxErrors.Length > 0,
    hasLanguageVersionErrors = versionGated.Length > 0,
    hasSemanticErrors = semanticErrors.Length > 0,
    syntaxErrors = syntaxErrors.Select(AsRecord).ToArray(),
    languageVersionDiagnostics = versionGated.Select(AsRecord).ToArray(),
    compilerDiagnostics = semanticErrors.Select(AsRecord).ToArray(),
    parseWarnings = preview.warnings.Select(AsRecord).ToArray(),
}));
return syntaxErrors.Length > 0 ? 1 : 0;

static int Start(Diagnostic diagnostic) => diagnostic.Location.SourceSpan.Start;

static object AsRecord(Diagnostic diagnostic) => new
{
    id = diagnostic.Id,
    severity = diagnostic.Severity.ToString(),
    start = diagnostic.Location.SourceSpan.Start,
    end = diagnostic.Location.SourceSpan.End,
    message = diagnostic.GetMessage(),
};

// A diagnostic key is identity for the set difference: id, severity and the exact source span.
static string Key(Diagnostic diagnostic) =>
    $"{diagnostic.Id}|{diagnostic.Severity}|{diagnostic.Location.SourceSpan.Start}|{diagnostic.Location.SourceSpan.End}";

static (Dictionary<string, Diagnostic> parseErrors, Dictionary<string, Diagnostic> allErrors, Diagnostic[] warnings)
    RunPipeline(string text, string filePath, LanguageVersion version, MetadataReference[] metadataReferences)
{
    var parseOptions = new CSharpParseOptions(version, DocumentationMode.Parse, SourceCodeKind.Regular);
    var syntaxTree = CSharpSyntaxTree.ParseText(SourceText.From(text, Encoding.UTF8), parseOptions, filePath);
    var compilation = CSharpCompilation.Create(
        "CSharpOracle",
        new[] { syntaxTree },
        metadataReferences,
        new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary));

    var parseErrors = new Dictionary<string, Diagnostic>(StringComparer.Ordinal);
    var warnings = new List<Diagnostic>();
    foreach (var diagnostic in syntaxTree.GetDiagnostics())
    {
        if (diagnostic.Severity == DiagnosticSeverity.Error)
        {
            parseErrors[Key(diagnostic)] = diagnostic;
        }
        else
        {
            warnings.Add(diagnostic);
        }
    }

    var allErrors = new Dictionary<string, Diagnostic>(StringComparer.Ordinal);
    foreach (var diagnostic in compilation.GetDiagnostics())
    {
        if (diagnostic.Severity == DiagnosticSeverity.Error)
        {
            allErrors[Key(diagnostic)] = diagnostic;
        }
    }

    warnings.Sort((left, right) => Start(left).CompareTo(Start(right)));
    return (parseErrors, allErrors, warnings.ToArray());
}
