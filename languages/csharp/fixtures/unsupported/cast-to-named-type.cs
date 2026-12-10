// Valid C#: a cast to a user-declared type. Casts in this description are restricted to the
// predefined type keywords, because after `(` the plan cannot tell a cast type from a parenthesized
// expression whose continuation is an expression statement without resolving the name as a type.
class Base
{
}

class Derived : Base
{
}

class Down
{
    public int Probe(Base value)
    {
        return 0;
    }

    public int Cast(object value)
    {
        Derived d = (Derived) value;
        return Probe(d);
    }
}
