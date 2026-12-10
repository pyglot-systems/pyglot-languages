// Valid C#: the null-conditional operator. Rejected here because the `?.` postfix alternative
// collides with the ternary and cast continuations in the generated ELR(1) plan.
class Reader
{
    public int Probe(Node node)
    {
        return node?.Value;
    }
}
