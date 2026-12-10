// Every numeral below carries digit separators. The reference parser accepts any number of
// separators between digits and rejects a separator run at the end of a digit run.
class Counters
{
    int Many = 1__2___3;
    double Ratio = 1__0.5__5;
    double Lead = .5__5;
    float Scale = 1__0e1__0f;
    long Wide = 1_2__3L;
    int Hex = 0x1__F;
    int Bits = 0b1__0;
    decimal Money = 1__0.5__5m;
    double SuffixOnly = 1__0.f;
    double Exponent = 1__0.e1__0;
}
