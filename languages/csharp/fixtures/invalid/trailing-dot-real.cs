// A real literal needs a digit after the decimal point unless an exponent or a floating-point suffix
// follows: `1.` ends the literal at `1` and leaves a stray `.`, which the reference parser reports as
// CS1001 and this description refuses as an unexpected token.
class Bound
{
    public double Ratio = 1.;
}
