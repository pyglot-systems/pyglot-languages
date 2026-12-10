// Valid C#: the switch statement. The section structure (labels followed by a statement list
// inside one brace pair) is what the pinned generator refuses together with the block-bodied
// statement set, so it is a declared gap.
class Grade
{
    public string Name(int score)
    {
        switch (score)
        {
            case 0:
                return "zero";
            default:
                return "other";
        }
    }
}
