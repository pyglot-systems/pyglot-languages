// The C# 12 trailing comma belongs to parameter lists, not argument lists.
class Call
{
    public int Pick(int a, int b)
    {
        return a + b;
    }

    public int Probe()
    {
        return Pick(1, 2,);
    }
}
