"""Simple static import resolution.

Supported (must-have):
- ``import billing``
- ``from billing import calculate_total``
- ``from billing import calculate_total as ct``

Explicitly unsupported (tagged unresolved elsewhere):
- ``from billing import *``
- dynamic imports, relative imports beyond basic ``.``
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

from codeimpact.front_end.symbols import SymbolTable


@dataclass
class ImportRecord:
    module: str  # module where the import appears
    local_name: str  # name bound in that module
    target: str  # resolved target string, e.g. billing.calculate_total
    lineno: int
    kind: str  # import | from_import


def collect_imports(module: str, source: str) -> list[ImportRecord]:
    """Parse import statements in one module (no execution)."""
    tree = ast.parse(source)
    records: list[ImportRecord] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                # ``import billing.utils as u`` → local u targets billing.utils
                target = alias.name
                records.append(
                    ImportRecord(
                        module=module,
                        local_name=local,
                        target=target,
                        lineno=node.lineno,
                        kind="import",
                    )
                )
        elif isinstance(node, ast.ImportFrom):
            if node.module is None:
                continue
            if any(alias.name == "*" for alias in node.names):
                # Star imports are a known limitation — skip binding.
                continue
            for alias in node.names:
                local = alias.asname or alias.name
                target = f"{node.module}.{alias.name}"
                records.append(
                    ImportRecord(
                        module=module,
                        local_name=local,
                        target=target,
                        lineno=node.lineno,
                        kind="from_import",
                    )
                )
    return records


def apply_imports_to_symbols(table: SymbolTable, records: list[ImportRecord]) -> None:
    """Register import bindings in the symbol table."""
    for rec in records:
        table.add_import(rec.module, rec.local_name, rec.target, rec.lineno)


def resolve_callee(
    table: SymbolTable,
    caller_module: str,
    caller_qualname: str,
    callee_name: str,
    known_functions: set[str],
) -> str | None:
    """Map a call-site name to a function qualname when possible.

    Examples:
    - same-module ``calculate_total`` → ``billing.calculate_total``
    - imported ``calculate_total`` → ``billing.calculate_total``
    - ``billing.calculate_total`` after ``import billing`` → ``billing.calculate_total``
    """
    # Direct hit already fully qualified
    if callee_name in known_functions:
        return callee_name

    # Same-module short name
    same = f"{caller_module}.{callee_name}" if caller_module else callee_name
    if same in known_functions:
        return same

    # Nested: caller is module.outer, callee short name may be sibling/nested
    parent = caller_qualname.rsplit(".", 1)[0] if "." in caller_qualname else caller_module
    nested_candidate = f"{parent}.{callee_name}"
    if nested_candidate in known_functions:
        return nested_candidate

    sym = table.resolve_name(caller_module, callee_name, from_function=caller_qualname)
    if sym is None:
        return None

    if sym.kind.value == "function" and sym.qualname in known_functions:
        return sym.qualname

    if sym.kind.value == "import" and sym.qualname:
        # ``import billing`` + call ``billing.calculate_total``
        if "." in callee_name:
            head, _, rest = callee_name.partition(".")
            if head == sym.name:
                candidate = f"{sym.qualname}.{rest}" if not rest.startswith(sym.qualname) else rest
                # sym.qualname for ``import billing`` is ``billing``
                candidate = f"{sym.qualname}.{rest}"
                if candidate in known_functions:
                    return candidate
        # ``from billing import calculate_total``
        if sym.qualname in known_functions:
            return sym.qualname
        # Import of a module — cannot resolve attribute without rest
        return None

    return None
