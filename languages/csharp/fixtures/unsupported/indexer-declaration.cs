// Valid C#: an indexer declaration. Member tails are fields, methods and properties only.
class Items
{
    private int[] values;

    public int this[int index]
    {
        get { return values[index]; }
    }
}
