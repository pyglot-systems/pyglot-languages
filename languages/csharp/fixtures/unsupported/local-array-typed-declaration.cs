// Valid C#: a local declaration whose type carries an array suffix. A local type is restricted to
// a head that cannot also begin an expression statement, so `int[] row;` as a statement is a gap
// (as a member it parses).
class Rows
{
    public int[] Field;

    public int Probe(int n)
    {
        int[] row = new int[n];
        return 0;
    }
}
