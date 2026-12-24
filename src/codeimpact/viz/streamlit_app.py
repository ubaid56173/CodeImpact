"""Local visual explorer for the reusable CodeImpact analysis pipeline.

The UI accepts a project folder directly, so it is useful for arbitrary
AI-generated Python code rather than only the bundled classroom fixtures.
"""

from __future__ import annotations

import json
from pathlib import Path
from codeimpact.reporting.html_report import render_html_report


def load_report(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main() -> None:
    try:
        import streamlit as st
    except ImportError as exc:  # pragma: no cover - stretch dependency
        raise SystemExit(
            "Streamlit is optional. Install with: pip install 'codeimpact[ui]'"
        ) from exc

    from codeimpact.pipeline import run_analysis

    st.set_page_config(page_title="CodeImpact", page_icon="🔎", layout="wide")
    st.title("CodeImpact")
    st.caption("Static review for Python projects: dependencies, compatibility, impact, and risk signals.")
    with st.sidebar:
        st.header("Analyze a project")
        target = st.text_input("Target folder", value="")
        baseline = st.text_input("Baseline folder (optional)", value="")
        run = st.button("Run analysis", type="primary", use_container_width=True)
        st.divider()
        st.caption("Target code is parsed with Python AST and never executed.")
    if run:
        if not target or not Path(target).is_dir():
            st.error("Enter an existing project folder.")
        else:
            with st.spinner("Building the static model..."):
                result = run_analysis(target, baseline or None)
                st.session_state["report"] = result.to_report_dict()
    report = st.session_state.get("report")
    if not report:
        st.info("Choose a target folder in the sidebar, then run the analysis.")
        return
    findings = report.get("findings", [])
    errors = sum(f.get("severity") == "error" for f in findings)
    warnings = sum(f.get("severity") == "warning" for f in findings)
    raw_summary = report.get("summary") or {}
    # Reports created before the summary field was introduced remain usable.
    excluded = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules", ".tox", "dist", "build", ".mypy_cache"}
    live_file_count = 0
    if target and Path(target).is_dir():
        live_file_count = sum(
            1 for path in Path(target).rglob("*.py")
            if not any(part in excluded for part in path.parts)
        )
    summary = {
        "files_scanned": raw_summary.get("files_scanned") or len(report.get("files", [])) or live_file_count,
        "functions_found": raw_summary.get("functions_found", len(report.get("functions", []))),
        "call_edges": raw_summary.get("call_edges", len(report.get("call_graph", {}).get("edges", []))),
        "resolved_calls": raw_summary.get("resolved_calls", 0),
        "parse_errors": raw_summary.get("parse_errors", len(report.get("parse_errors", []))),
    }
    cols = st.columns(6)
    for col, label, key in zip(cols, ["Files", "Functions", "Edges", "Resolved", "Errors", "Warnings"], ["files_scanned", "functions_found", "call_edges", "resolved_calls", None, None]):
        col.metric(label, summary.get(key, errors if label == "Errors" else warnings if label == "Warnings" else 0))
    st.info("Static analysis only: target code is parsed, never imported or executed.")
    overview, findings_tab, graph_tab, changes_tab, limits_tab = st.tabs(["Overview", "Findings", "Impact graph", "Changed code", "Limitations"])
    with overview:
        st.subheader("Project overview")
        st.write(f"Scanned **{summary.get('files_scanned', 0)}** Python files and found **{summary.get('functions_found', 0)}** functions.")
        st.download_button("Download JSON report", json.dumps(report, indent=2), "codeimpact-report.json", "application/json")
        st.download_button("Download HTML report", render_html_report(report), "codeimpact-report.html", "text/html")
    with findings_tab:
        st.subheader(f"Findings ({len(findings)})")
        for f in findings:
            icon = "🔴" if f.get("severity") == "error" else "🟡" if f.get("severity") == "warning" else "🔵"
            with st.expander(f"{icon} {f.get('rule_id', 'finding')} · {f.get('severity', 'info').upper()}"):
                message = f.get("message", "")
                detected, separator, suggestion = message.partition(";")
                st.markdown(f"**Detected:** {detected.strip()}")
                if separator and suggestion.strip():
                    st.info(f"**Suggestion:** {suggestion.strip().capitalize()}")
                st.write(f"**Location:** `{f.get('file', 'unknown')}:{f.get('line', '')}`")
                st.write(f"**Function:** `{f.get('function') or 'module-level'}` · confidence `{f.get('confidence', 0):.2f}`")
                if f.get("evidence"):
                    st.json(f["evidence"])
                if f.get("source_excerpt"):
                    st.code(f["source_excerpt"], language="python")
        if not findings:
            st.success("No findings were produced by the enabled static rules.")
    with graph_tab:
        st.subheader("Dependency graph")
        edges = report.get("call_graph", {}).get("edges", [])
        dot = "digraph codeimpact {\n"
        dot += "  rankdir=LR;\n  graph [pad=0.5, nodesep=0.9, ranksep=1.4, size=\"16,10\", ratio=compress];\n"
        dot += "  node [shape=box, style=rounded, margin=\"0.18,0.10\", fontsize=12, fontname=\"Segoe UI\"];\n"
        dot += "  edge [color=\"#64748b\", arrowsize=0.7];\n"
        dot += "\n".join(f'  "{e["from"]}" -> "{e["to"]}";' for e in edges)
        dot += "\n}"
        try:
            st.graphviz_chart(dot, use_container_width=True)
        except Exception:
            st.code(dot, language="dot")
        st.dataframe(edges, use_container_width=True, hide_index=True)
    with changes_tab:
        st.subheader("Changed functions and impact paths")
        changed_rows = [
            {"function_name" if key == "qualname" else key: value for key, value in row.items()}
            for row in report.get("changes", [])
        ]
        st.dataframe(changed_rows, use_container_width=True, hide_index=True)
        st.dataframe(report.get("impact", []), use_container_width=True, hide_index=True)
    with limits_tab:
        st.subheader("Static-analysis boundaries")
        st.write("Dynamic dispatch, reflection, monkey-patching, generated modules, and ambiguous aliases may remain unresolved.")
        if report.get("unresolved_calls"):
            st.warning("Unresolved calls were found. A clean result is not proof of runtime correctness.")
            st.dataframe(report["unresolved_calls"], use_container_width=True, hide_index=True)
        if report.get("parse_errors"):
            st.error("Some files could not be parsed.")
            st.dataframe(report["parse_errors"], use_container_width=True, hide_index=True)


if __name__ == "__main__":  # pragma: no cover
    main()
