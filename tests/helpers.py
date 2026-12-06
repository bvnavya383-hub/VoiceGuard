
from vsafe.models import Call, Event


def A(text): return Event(0.0, "agent", text)
def U(text): return Event(0.0, "user", text)
def T(tool, **args): return Event(0.0, "tool", "", tool, args)


def mk(*events, labels=()):
    evs = list(events)
    for i, e in enumerate(evs):
        e.t = float(i + 1)
    return Call("t-1", evs, frozenset(labels))
