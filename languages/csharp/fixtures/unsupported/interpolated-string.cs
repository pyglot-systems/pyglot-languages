// Valid C#: an interpolated string with an embedded expression. Scanning fails at the `$` prefix:
// no lexical rule admits the interpolated form, and a rule cannot express the nested-brace balancing
// an embedded expression needs, so this is a declared gap rather than a grammar restriction.
class Label
{
    public string Format(int n)
    {
        return $"count {n}";
    }
}
