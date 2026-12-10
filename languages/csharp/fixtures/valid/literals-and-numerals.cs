// Numeral and string lexemes the scanner admits: decimal, hex, binary, digit separators, suffixes,
// exponents, leading-dot form, dot-followed-by-suffix and dot-followed-by-exponent forms, char,
// string and verbatim string.
class Literals
{
    public int Decimal = 1000000;
    public int Separator = 1_000_000;
    public int Long = 1_000_000L;
    public int Unsigned = 7u;
    public int Hex = 0x1F;
    public int Binary = 0b1010_0001;
    public double Exponent = 1.5e-3;
    public double Leading = .5;
    public float Float = 2.5f;
    public decimal Money = 1.5m;
    public char Letter = 'a';
    public char Tab = '\t';
    public string Text = "plain";
    public string Path = @"C:\templates\readme.md";
    public bool True = true;
    public bool False = false;
    public object Nothing = null;
}
