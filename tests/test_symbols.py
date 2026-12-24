from codeimpact.front_end.symbols import SymbolKind, SymbolTable


def test_nested_scope_shadowing() -> None:
    table = SymbolTable()
    table.add_function_scope(
        module="demo",
        func_name="outer",
        qualname="demo.outer",
        file="demo.py",
        lineno=1,
        param_names=["x"],
    )
    table.add_function_scope(
        module="demo",
        func_name="inner",
        qualname="demo.outer.inner",
        file="demo.py",
        lineno=2,
        param_names=["x"],
        parent_qualname="demo.outer",
    )

    outer = table.resolve_name("demo", "x", from_function="demo.outer")
    inner = table.resolve_name("demo", "x", from_function="demo.outer.inner")
    assert outer is not None and outer.kind == SymbolKind.PARAMETER
    assert inner is not None and inner.kind == SymbolKind.PARAMETER
    assert outer.qualname != inner.qualname

    fn = table.resolve_name("demo", "outer")
    assert fn is not None and fn.kind == SymbolKind.FUNCTION
    assert fn.qualname == "demo.outer"
