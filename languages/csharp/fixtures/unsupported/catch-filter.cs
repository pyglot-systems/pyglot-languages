// Valid C#: an exception filter uses the contextual word `when`, which no global lexical plan can
// admit in that position alone.
using System;

class Guard
{
    public int Probe(int n)
    {
        try
        {
            return n;
        }
        catch (Exception e) when (n > 0)
        {
            return 0;
        }
    }
}
