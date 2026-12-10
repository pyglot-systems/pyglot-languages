// Interface members are declarations without bodies; a struct carries fields and methods.
interface IDrawable
{
    int Width { get; set; }

    string Name();

    void Draw(int scale);
}

struct Size
{
    public int Width;
    public int Height;

    public int Area()
    {
        return Width * Height;
    }
}
