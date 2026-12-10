// Valid C#: a type parameter constraint uses the contextual keyword `where` in type-parameter-list
// position, which is a different admission than the LINQ `where` clause; neither is authored.
class Box<T> where T : class
{
    public T Value;
}
