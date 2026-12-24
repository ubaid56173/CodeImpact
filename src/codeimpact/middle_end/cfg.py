"""Per-function control-flow graph (CFG) with basic reachability.

Must-have improvement (a): enough CFG to show dead code after ``return`` /
``raise``. We model a simplified subset (straight-line, if, return, raise) —
not full exception paths — and document that limit honestly.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field


@dataclass
class BasicBlock:
    id: int
    labels: list[str] = field(default_factory=list)
    lineno: int | None = None
    statements: list[str] = field(default_factory=list)


@dataclass
class CFG:
    function: str
    blocks: dict[int, BasicBlock]
    edges: list[tuple[int, int]]
    entry: int
    exits: list[int]

    def reachable_from_entry(self) -> set[int]:
        seen: set[int] = set()
        stack = [self.entry]
        adj: dict[int, list[int]] = {}
        for u, v in self.edges:
            adj.setdefault(u, []).append(v)
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            stack.extend(adj.get(node, []))
        return seen

    def unreachable_blocks(self) -> list[BasicBlock]:
        reachable = self.reachable_from_entry()
        return [b for bid, b in self.blocks.items() if bid not in reachable]


class _CFGBuilder:
    def __init__(self, function_qualname: str) -> None:
        self.function = function_qualname
        self.blocks: dict[int, BasicBlock] = {}
        self.edges: list[tuple[int, int]] = []
        self._next_id = 0
        self.entry = self._new_block("entry").id
        self.exits: list[int] = []

    def _new_block(self, label: str | None = None, lineno: int | None = None) -> BasicBlock:
        block = BasicBlock(id=self._next_id, lineno=lineno)
        if label:
            block.labels.append(label)
        self.blocks[block.id] = block
        self._next_id += 1
        return block

    def _link(self, src: int | None, dst: int) -> None:
        if src is None:
            return
        self.edges.append((src, dst))

    def build_from_body(self, body: list[ast.stmt]) -> CFG:
        current = self.entry
        current = self._seq(body, current)
        if current is not None:
            exit_block = self._new_block("exit")
            self._link(current, exit_block.id)
            self.exits.append(exit_block.id)
        return CFG(
            function=self.function,
            blocks=self.blocks,
            edges=self.edges,
            entry=self.entry,
            exits=self.exits,
        )

    def _seq(self, stmts: list[ast.stmt], current: int | None) -> int | None:
        """Process a sequence of statements; return current block or None if terminated."""
        for stmt in stmts:
            if current is None:
                # Unreachable statements still get blocks so we can flag them.
                dead = self._new_block("unreachable", getattr(stmt, "lineno", None))
                dead.statements.append(type(stmt).__name__)
                current = dead.id
                # No edge from prior terminated block → remains unreachable.
            current = self._statement(stmt, current)
        return current

    def _statement(self, stmt: ast.stmt, current: int) -> int | None:
        if isinstance(stmt, ast.If):
            return self._if(stmt, current)
        if isinstance(stmt, (ast.Return, ast.Raise)):
            term = self._new_block(type(stmt).__name__.lower(), stmt.lineno)
            term.statements.append(ast.unparse(stmt))
            self._link(current, term.id)
            self.exits.append(term.id)
            return None  # control flow stops
        if isinstance(stmt, (ast.For, ast.While)):
            # Simplified: body then continue; we do not model break/continue finely.
            header = self._new_block(type(stmt).__name__.lower(), stmt.lineno)
            self._link(current, header.id)
            after_body = self._seq(list(stmt.body), header.id)
            self._link(after_body, header.id)
            exit_loop = self._new_block("loop_exit")
            self._link(header.id, exit_loop.id)
            if stmt.orelse:
                return self._seq(list(stmt.orelse), exit_loop.id)
            return exit_loop.id

        # Ordinary statement — append to a fresh block for line evidence
        block = self._new_block("stmt", getattr(stmt, "lineno", None))
        block.statements.append(type(stmt).__name__)
        self._link(current, block.id)
        return block.id

    def _if(self, stmt: ast.If, current: int) -> int | None:
        branch = self._new_block("if", stmt.lineno)
        self._link(current, branch.id)
        then_end = self._seq(list(stmt.body), branch.id)
        else_end = self._seq(list(stmt.orelse), branch.id) if stmt.orelse else branch.id
        # If both sides return, join is unreachable / absent
        if then_end is None and else_end is None:
            return None
        join = self._new_block("if_join")
        self._link(then_end, join.id)
        self._link(else_end, join.id)
        return join.id


def build_cfg_for_source(function_qualname: str, source: str) -> CFG | None:
    """Build a CFG from a function's source snippet."""
    if not source:
        return None
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    if not tree.body or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    fn = tree.body[0]
    return _CFGBuilder(function_qualname).build_from_body(list(fn.body))


def find_unreachable_lines(function_qualname: str, source: str) -> list[dict]:
    """Return unreachable blocks with line numbers for the dead-code rule."""
    cfg = build_cfg_for_source(function_qualname, source)
    if cfg is None:
        return []
    findings = []
    for block in cfg.unreachable_blocks():
        if block.id == cfg.entry:
            continue
        findings.append(
            {
                "block_id": block.id,
                "lineno": block.lineno,
                "labels": block.labels,
                "statements": block.statements,
            }
        )
    return findings
