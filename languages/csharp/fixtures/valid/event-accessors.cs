// add/remove accessor heads are identifiers, so the event declaration needs no keyword admission.
class Handler
{
}

class Notifier
{
    public event Handler Changed;

    public event Handler Raised
    {
        add { }
        remove { }
    }
}
