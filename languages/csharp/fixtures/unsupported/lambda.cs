// Valid C#: an anonymous function. The lambda arrow is scanned (`=>`) but no expression production
// admits it, and the parameter-list-before-arrow shape needs the same lookahead as the
// parenthesized-expression versus cast decision.
using System;

class Steps
{
    public Func<int, int> Double = x => x + 1;
}
