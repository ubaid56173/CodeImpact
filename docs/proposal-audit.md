# Proposal alignment and scope decision

## Implemented

- Python `ast` extraction of functions, parameters, calls, returns, annotations, and source locations.
- Scoped symbol table plus straightforward local/import resolution.
- NetworkX directed call graph, cycles, unresolved-call evidence, and impact paths.
- Baseline-versus-target change detection with signature and return/type compatibility rules.
- AST review rules for dead code, loop optimization opportunities, and risky patterns.
- Reusable pipeline consumed by CLI, JSON, HTML, Streamlit, and Graphviz helpers.
- Severity and confidence on findings, benchmark data, pytest regression suite, and limitations documentation.
- Direct analysis of arbitrary Python folders; fixtures remain examples and tests only.

## Deliberate boundaries

The analyzer does not execute target code and does not claim to resolve dynamic dispatch, reflection, monkey-patching, generated modules, or arbitrary aliasing. These cases remain visible as unresolved calls. This is the safe interpretation of the proposal's static-analysis scope.

## Recommended future additions

The next worthwhile extension is support for more import forms and optional source excerpts in reports. Runtime tracing, automatic code rewriting, and direct LLM API integration should remain out of scope for this course project: users can generate code with any GPT, place it in a folder, and CodeImpact independently reviews the resulting Python statically.
