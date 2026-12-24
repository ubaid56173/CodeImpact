"""CodeImpact: static analysis for call graphs, change impact, and AI-code review.

This package is intentionally structured like a tiny compiler pipeline:

1. ingest/     — load project files and detect what changed
2. front_end/  — parse Python with ``ast`` and build symbol tables
3. middle_end/ — call graph, impact paths, CFG, simple types
4. rules/      — pluggable analysis passes that emit Findings
5. reporting/  — JSON + interactive HTML output

The CLI (``codeimpact``) is the must-have interface. Streamlit is optional stretch.
"""

__version__ = "0.1.0"
