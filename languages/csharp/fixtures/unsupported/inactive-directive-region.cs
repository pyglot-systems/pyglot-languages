// Valid C#: an inactive conditional region does not have to contain lexically valid C#. The prose
// inside the `#if false` region below is never tokened by a directive-aware preprocessor, and this
// description has no directive support at all.
#if false
This is not valid C# code!
#endif

class Real
{
    public int Value;
}
