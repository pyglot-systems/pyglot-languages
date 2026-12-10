// A field initializer may be a bare array initializer when the field's declared type supplies the
// element type. C# accepts this; this description has no initializer form outside `new`.
class Buffer
{
    int[] Values = { 1, 2, 3 };

    public int Total()
    {
        return Values.Length;
    }
}
