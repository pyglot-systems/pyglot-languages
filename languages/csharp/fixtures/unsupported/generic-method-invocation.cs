// Valid C#: a method invocation with explicit type arguments. Milestone C: the `<` after a call
// name needs either factoring beyond the expression grammar or extended lookahead, and the plan
// refuses it, so generic *invocation* is deferred while generic *types* are covered.
class Ops
{
    public T Pick<T>(T a, T b)
    {
        return a;
    }

    public int Probe(int a, int b)
    {
        return Pick<int>(a, b);
    }
}
