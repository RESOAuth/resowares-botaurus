"""KiCad board element accessors."""


def kids(a, k):
    return [q for q in a if isinstance(q, list) and q and str(q[0]) == k]


def g(a, k):
    return next(iter(kids(a, k)), [None, None])


def v(a, k):
    return g(a, k)[1]


def ref(f):
    return g(f, "property")[2]
