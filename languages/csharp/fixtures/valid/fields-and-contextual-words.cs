// Milestone A discriminator: `get` is a field name and an accessor head in the same class, and
// the words C# calls contextual never need `@` here because the lexer never reserves them.
class Holder
{
    int get;
    int set;
    int value;
    int where;
    int record;
    int async;

    int Value
    {
        get { return get; }
    }
}
