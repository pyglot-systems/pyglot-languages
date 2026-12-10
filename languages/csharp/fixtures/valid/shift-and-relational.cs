// Milestone B, expression side: right shift is composed from two GREATER tokens, so `>>` is a
// grammar-level pair while `>>=` stays one token.
class Counters
{
    public int Shift(int x)
    {
        int result = x >> 2;
        int other = x << 3;
        if (x > 2)
        {
            result = x >> 1;
        }
        if (x >= 2 && other <= 9)
        {
            result = other >> other;
        }
        return result;
    }
}
