"""Scoped symbol table — classic compiler semantic-analysis structure.

Must-have improvement (a): nested scopes so shadowing is explainable in a viva.

Lookup order: current scope → parent scopes → (imports handled separately).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterator


class SymbolKind(str, Enum):
    FUNCTION = "function"
    PARAMETER = "parameter"
    LOCAL = "local"
    MODULE = "module"
    IMPORT = "import"


@dataclass
class Symbol:
    name: str
    kind: SymbolKind
    # Fully-qualified function name, module path, or import target
    qualname: str | None = None
    file: str | None = None
    lineno: int | None = None


@dataclass
class Scope:
    """One scope frame (module or function)."""

    name: str
    kind: str  # module | function
    parent: Scope | None = None
    symbols: dict[str, Symbol] = field(default_factory=dict)
    children: list[Scope] = field(default_factory=list)

    def define(self, symbol: Symbol) -> None:
        self.symbols[symbol.name] = symbol

    def lookup(self, name: str) -> Symbol | None:
        """Lexical lookup: walk outward until a binding is found."""
        scope: Scope | None = self
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None

    def walk(self) -> Iterator[Scope]:
        yield self
        for child in self.children:
            yield from child.walk()


class SymbolTable:
    """Forest of module scopes for a whole project."""

    def __init__(self) -> None:
        self.modules: dict[str, Scope] = {}

    def ensure_module(self, module: str) -> Scope:
        if module not in self.modules:
            self.modules[module] = Scope(name=module, kind="module")
        return self.modules[module]

    def add_function_scope(
        self,
        module: str,
        func_name: str,
        qualname: str,
        file: str,
        lineno: int,
        param_names: list[str],
        parent_qualname: str | None = None,
    ) -> Scope:
        """Register a function in its enclosing scope and open a child scope."""
        module_scope = self.ensure_module(module)

        # Nested function: parent is another function scope, not the module.
        parent = module_scope
        if parent_qualname is not None:
            for scope in module_scope.walk():
                if scope.name == parent_qualname and scope.kind == "function":
                    parent = scope
                    break

        parent.define(
            Symbol(
                name=func_name,
                kind=SymbolKind.FUNCTION,
                qualname=qualname,
                file=file,
                lineno=lineno,
            )
        )
        fn_scope = Scope(name=qualname, kind="function", parent=parent)
        for pname in param_names:
            fn_scope.define(
                Symbol(name=pname, kind=SymbolKind.PARAMETER, qualname=f"{qualname}.{pname}")
            )
        parent.children.append(fn_scope)
        return fn_scope

    def add_import(
        self,
        module: str,
        local_name: str,
        target_qualname: str,
        lineno: int | None = None,
    ) -> None:
        scope = self.ensure_module(module)
        scope.define(
            Symbol(
                name=local_name,
                kind=SymbolKind.IMPORT,
                qualname=target_qualname,
                lineno=lineno,
            )
        )

    def resolve_name(self, module: str, name: str, from_function: str | None = None) -> Symbol | None:
        """Resolve ``name`` starting from a function scope if provided."""
        module_scope = self.modules.get(module)
        if module_scope is None:
            return None
        start = module_scope
        if from_function:
            for scope in module_scope.walk():
                if scope.name == from_function:
                    start = scope
                    break
        # Attribute-style call: billing.calculate_total → look up "billing"
        head = name.split(".", 1)[0]
        return start.lookup(head)
