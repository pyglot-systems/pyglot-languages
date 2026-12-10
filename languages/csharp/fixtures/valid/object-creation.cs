// Object creation with an argument list, a braced initializer with and without an argument list,
// and an empty initializer. The `new T[rank]` and `new T[] { ... }` forms are declared gaps, so
// arrays appear here only as parameter types, and a generic name as a *local* declaration head is
// also a declared gap, so the initialized list is assigned to a field rather than declared locally.
using System.Collections.Generic;

class Point
{
    public int X;
    public int Y;
}

class Builder
{
    public List<int> Rows;
    public List<int> Empty;

    public Point Make(int x)
    {
        Point p = new Point();
        Rows = new List<int> { 1, 2, 3 };
        Empty = new List<int> { };
        return p;
    }

    public List<int> Copy(int[] source)
    {
        return new List<int>();
    }
}
