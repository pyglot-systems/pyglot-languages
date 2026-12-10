// Valid C#: array creation with an explicit rank. Rejected here because `new Foo[n]` is also
// readable as a created object followed by the postfix indexer, a genuine LR(1) shift/reduce
// conflict; the indexer is kept and the rank form is dropped.
class Grid
{
    public int[] Make(int n)
    {
        return new int[n];
    }
}
