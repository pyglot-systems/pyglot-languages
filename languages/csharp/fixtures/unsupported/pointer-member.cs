// Valid unsafe C#: pointer types and pointer member access.
class Node
{
    public unsafe int Probe(int* cell)
    {
        return *cell;
    }
}
