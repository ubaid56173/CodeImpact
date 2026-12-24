# CodeImpact architecture

CodeImpact is organized like a small compiler driver:

| Stage | Folder | Job |
| --- | --- | --- |
| Input | `ingest/` | Load `.py` files; diff baseline vs modified |
| Front end | `front_end/` | `ast.parse`, extract defs/calls/returns, symbol table, imports |
| Middle end | `middle_end/` | Call graph, impact BFS/ancestors, cycles, CFG, types |
| Passes | `rules/` | Plugin checks → `Finding` (severity + confidence) |
| Output | `reporting/` + `cli.py` | JSON + HTML; Streamlit under `viz/` is stretch |

The single entry that wires stages together is `codeimpact.pipeline.run_analysis`.

## Why this shape?

Your professor should see **semantic analysis** (symbols, graphs, CFG, types) and **analysis passes**, not a UI with logic inside buttons. The CLI consumes the same APIs the HTML report uses.
