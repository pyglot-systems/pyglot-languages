// Valid C#: an attribute on a type and on a member. No attribute production is authored at all.
class Marker
{
}

[Marker]
class Tagged
{
    public int Value;
}
