// Milestone B, type side: two closing angle brackets are two independent GREATER tokens, so a
// nested type argument list closes without any scanner decision.
using System.Collections.Generic;

class Table
{
    public List<List<int>> rows;
    public Dictionary<string, List<int>> columns;

    public List<List<int>> Read()
    {
        return rows;
    }
}

class Box<T>
{
    public T Value;

    public T Unwrap(T fallback)
    {
        if (Value == null)
        {
            return fallback;
        }
        return Value;
    }
}
