// `a > >= 2` is not a shift: `>>=` is one token and `>` followed by `>=` has no right operand.
class Bounds
{
    public int Probe(int a)
    {
        return a > >= 2;
    }
}
