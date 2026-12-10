// Instance constructor with a base initializer, a this initializer, a static constructor and a
// destructor.
class Base
{
    protected int seed;

    public Base(int seed)
    {
        this.seed = seed;
    }
}

class Derived : Base
{
    public Derived(int seed)
        : base(seed)
    {
    }

    public Derived()
        : this(0)
    {
    }

    static Derived()
    {
    }

    ~Derived()
    {
    }
}
