// Valid C# 11 and later: a raw string literal whose closing delimiter repeats the opening quote
// count. Remembering that count is exactly the delimiter-pairing state the Lua long-bracket gap
// documents, so it is deferred with the same requirement.
class Text
{
    public string Body = """
        literal
        """;
}
