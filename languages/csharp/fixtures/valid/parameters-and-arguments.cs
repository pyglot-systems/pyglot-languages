// Parameter list with ref/out/in, params and default values; a call's argument list does not take
// a trailing comma.
class Calculator
{
    public int Add(int a, int b = 2, params int[] rest)
    {
        return a + b;
    }

    public void Try(out int value, in int seed, ref int total)
    {
        value = seed;
    }

    public int Probe()
    {
        int total = 0;
        int found;
        Add(1, 2);
        Try(out found, 3, ref total);
        return Add(1);
    }
}
