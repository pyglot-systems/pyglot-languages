// Block-bodied statement forms. Single-statement bodies are a declared gap, so every body here is
// a block.
class Runner
{
    public int Run(int n)
    {
        int total = 0;
        while (n > 0)
        {
            if (n == 3)
            {
                n = n - 1;
                continue;
            }
            if (n > 100)
            {
                break;
            }
            else
            {
                total = total + n;
            }
            n = n - 1;
        }
        for (int i = 0; i < 4; i = i + 1)
        {
            total = total + i;
        }
        return total;
    }

    public void Guard(object key)
    {
        lock (key)
        {
            Console.WriteLine(key);
        }
    }

    public int Probe(int n)
    {
        try
        {
            if (n < 0)
            {
                throw new Exception();
            }
            return n;
        }
        catch (Exception error)
        {
            return 0;
        }
        finally
        {
            Console.WriteLine("done");
        }
    }

    public void Each(int[] items)
    {
        foreach (int item in items)
        {
            Console.WriteLine(item);
        }
    }
}
