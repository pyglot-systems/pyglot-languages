// The C# escape for a reserved word used as a name: `@get` is an ordinary identifier.
class Box
{
    int @get;
    int @record;

    int Read()
    {
        return @get;
    }
}
