def lookup(key):
    return key


def process(items):
    out = []
    for item in items:
        out.append(lookup(item))
    return out
