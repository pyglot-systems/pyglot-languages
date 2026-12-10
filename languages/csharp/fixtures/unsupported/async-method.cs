// Valid C#: `async` is a contextual modifier and `await` an expression prefix. Both are scanned as
// identifiers and no production reads them, so the declaration below is rejected.
using System.Threading.Tasks;

class Load
{
    public async Task<int> Run()
    {
        return 1;
    }
}
