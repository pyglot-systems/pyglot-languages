// C# admits a trailing comma in an enum member list and in a braced initializer, not in a parameter
// list: the reference parser reports CS1031 here at C# 12 and at its newest version.
class Optional
{
    public int Pick(int first, int second,)
    {
        return first + second;
    }
}
