// The authored precedence chain from assignment down to postfix, including the composed shift and
// the type tests restricted to non-generic names.
class Weights
{
    public int Score;

    public int Blend(Weights other, bool flag, object box)
    {
        int a = 1 + 2 * 3 - 4 / 2 % 3;
        int b = (a + 1) * 2;
        int c = a > b ? a : b;
        int d = a < b ? a << 1 : a >> 1;
        bool e = a == b && flag || !flag;
        bool f = a != b | flag & true;
        bool g = box is string;
        string h = box as string;
        int j = -a + +b;
        int k = a % b + c * d;
        int l = Score & 255 | 1 << 2 ^ 3;
        a += 1;
        a -= 1;
        a *= 2;
        a /= 2;
        a %= 2;
        a &= 3;
        a |= 4;
        a ^= 5;
        a <<= 2;
        a >>= 2;
        other ??= null;
        return a;
    }
}
