// All four accessor bodies this description admits, plus an expression-bodied property.
class Temperature
{
    private int celsius;

    public int Celsius
    {
        get { return celsius; }
        set { celsius = value; }
    }

    public int ReadOnly
    {
        get { return celsius; }
    }

    public int Auto { get; set; }

    public int Initialized { get; set; } = 5;

    public int Doubled
    {
        get { return celsius * 2; }
    }

    public int ExpressionBodied => celsius + 1;
}
