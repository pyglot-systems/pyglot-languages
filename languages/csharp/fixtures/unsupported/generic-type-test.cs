// Valid C#: `is` and `as` take a full type. The operand is restricted to a non-generic name here,
// because `x is Foo < T > y` is decidable only by re-entering the type grammar under lookahead the
// generated plan does not have.
using System.Collections.Generic;

class Probe
{
    public bool IsRows(object box)
    {
        if (box is List<int>)
        {
            return true;
        }
        return false;
    }
}
