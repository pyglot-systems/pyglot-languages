// The reserved-word modifier set. `partial`, `async` and `yield` stay identifiers, so a member
// marked with one of those words is a declared gap.
public sealed class Registry
{
    public const int Limit = 8;
    protected internal static readonly int[] Empty;
    private volatile int counter;

    internal virtual int Read()
    {
        return counter;
    }

    protected override string ToString()
    {
        return "registry";
    }
}
