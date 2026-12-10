// Type declarations nested in a type body, including a generic nested class.
class Outer
{
    public class Inner
    {
        public int Depth;
    }

    public struct Pair
    {
        public int Left;
        public int Right;
    }

    public enum Mode
    {
        Fast,
        Slow
    }

    public class Cell<T>
    {
        public T Payload;
    }
}
