# CodeImpact - project explanation

## What the project does

CodeImpact is a Python static-analysis utility for reviewing ordinary and AI-generated Python code. It scans a project folder recursively, without importing or executing the target code, and reports structural problems, dependency relationships, and possible change impact.

The project is not limited to the bundled examples. A user can provide any folder containing Python files. A baseline folder can also be supplied to compare an older version with a modified version.

## Compiler Construction connection

CodeImpact follows a small compiler-inspired pipeline:

1. **Input ingestion:** discover Python source files and read them as text.
2. **Front end / parsing:** Python's `ast` module converts source text into an Abstract Syntax Tree. The extractor collects functions, parameters, annotations, calls, returns, imports, and source locations.
3. **Semantic information:** the scoped symbol table records definitions and the import resolver connects straightforward cross-file names.
4. **Middle end:** NetworkX models function calls as a directed graph. The analyzer finds cycles, callers, callees, and direct/indirect impact paths.
5. **Analysis passes:** rules check signatures, return compatibility, dead code, calls inside loops, deep nesting, risky patterns, and unresolved dynamic calls.
6. **Back end / reporting:** the result is exported as JSON, interactive HTML, and a Streamlit dashboard. Graphviz-compatible graph output is also available.

## What a finding means

Each finding has a rule name, severity, confidence, file, line, function, and evidence. An error means a high-confidence structural incompatibility, a warning means a possible problem, and info means an observation or improvement suggestion. Confidence describes certainty; it is different from severity.

## What is new in the project

The project combines contract checking with whole-project dependency analysis. It does not only ask whether a function has the right parameters. It also shows which callers depend on that function, how a change propagates across files, and which AI-style structural risks deserve review.

## Safety and limitations

Target code is never executed. This makes the tool safer for reviewing untrusted or incomplete AI-generated code. Static analysis cannot fully resolve reflection, `eval`, dynamic imports, monkey-patching, runtime-generated modules, or external service behavior. These cases are surfaced as unresolved or limited analysis rather than silently treated as safe.

## Recommended demonstration

Use the three folders under `presentation_cases`: first demonstrate a baseline-versus-target compatibility break, then a single-project optimization/risk scan, and finally unresolved dynamic behavior. This demonstrates both the strengths and the honest boundaries of the analyzer.
