# Why CodeImpact has no hand-written lexer

In a textbook compiler you usually write:

1. **Lexer** — characters → tokens (`def`, `NAME`, `(`, …)
2. **Parser** — tokens → AST

Python already ships both inside the interpreter. Calling `ast.parse(source)`
runs CPython’s tokenizer + parser and returns an `ast.Module` tree.

For this Compiler Construction project we **reuse that front end** on purpose:

- The course link moves to **semantic analysis**: symbol tables, call graphs,
  CFGs, type hints, and analysis passes (our `rules/`).
- Re-implementing Python’s full grammar would consume the whole semester.

If a professor asks “where is your lexer?”, answer:

> We use CPython’s lexer/parser via `ast.parse`, the same way many real tools
> (linters, type checkers) do, then build our own symbol table and analyses.
