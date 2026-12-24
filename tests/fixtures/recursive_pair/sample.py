def a(n):
    if n <= 0:
        return 0
    return b(n - 1)


def b(n):
    if n <= 0:
        return 1
    return a(n - 1)
