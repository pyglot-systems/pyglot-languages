// Valid C#: a compound statement body need not be a block. This description admits blocks only.
class Guard
{
    public int Probe(int n)
    {
        if (n > 0) return n;
        while (n > 0) n = n - 1;
        return n;
    }
}
