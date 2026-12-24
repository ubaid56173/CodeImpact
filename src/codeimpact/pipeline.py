"""End-to-end analysis pipeline (compiler stages glued together).

Students should be able to narrate this function in a viva as the “compiler driver”.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import networkx as nx

from codeimpact.front_end.ast_extract import extract_module
from codeimpact.front_end.imports import apply_imports_to_symbols, collect_imports
from codeimpact.front_end.symbols import SymbolTable
from codeimpact.ingest.change_detect import FunctionChange, compare_projects
from codeimpact.ingest.project_loader import read_sources
from codeimpact.middle_end.call_graph import build_call_graph, graph_to_dict
from codeimpact.middle_end.cycles import find_cycles, format_cycle
from codeimpact.middle_end.impact import format_path, impact_callers, impact_paths_bfs
from codeimpact.middle_end.types_infer import enrich_project_types
from codeimpact.reporting.models import Finding, ProjectModel
from codeimpact.rules.base import RuleContext, default_registry


@dataclass
class AnalysisResult:
    project: ProjectModel
    graph: nx.DiGraph
    symbol_table: SymbolTable
    findings: list[Finding] = field(default_factory=list)
    changes: list[FunctionChange] = field(default_factory=list)
    baseline: ProjectModel | None = None
    cycles: list[list[str]] = field(default_factory=list)

    def to_report_dict(self) -> dict[str, Any]:
        impact_summary = []
        for ch in self.changes:
            callers = impact_callers(self.graph, ch.qualname)
            paths = impact_paths_bfs(self.graph, ch.qualname, max_paths=8)
            impact_summary.append(
                {
                    "function": ch.qualname,
                    "change_type": ch.change_type,
                    "reasons": ch.reasons or [],
                    "impacted_callers": callers,
                    "paths": [format_path(p) for p in paths],
                }
            )
        findings = []
        for finding in self.findings:
            item = finding.to_dict()
            if finding.file and finding.line:
                try:
                    lines = Path(finding.file).read_text(encoding="utf-8").splitlines()
                    start = max(0, finding.line - 3)
                    end = min(len(lines), finding.line + 2)
                    item["source_excerpt"] = "\n".join(
                        f"{index + 1:>4} | {lines[index]}" for index in range(start, end)
                    )
                except (OSError, UnicodeError):
                    item["source_excerpt"] = None
            findings.append(item)
        return {
            "project_root": self.project.root,
            "baseline_root": self.baseline.root if self.baseline else None,
            "functions": list(self.project.functions),
            "call_graph": graph_to_dict(self.graph),
            "cycles": [format_cycle(c) for c in self.cycles],
            "unresolved_calls": self.project.unresolved_calls,
            "changes": [
                {
                    "qualname": c.qualname,
                    "change_type": c.change_type,
                    "reasons": c.reasons or [],
                }
                for c in self.changes
            ],
            "impact": impact_summary,
            "findings": findings,
            "summary": {
                "files_scanned": len(self.project.modules),
                "functions_found": len(self.project.functions),
                "call_edges": self.graph.number_of_edges(),
                "resolved_calls": sum(1 for f in self.project.functions.values() for c in f.calls if c.is_resolved),
                "unresolved_calls": len(self.project.unresolved_calls),
                "findings": len(findings),
                "parse_errors": len(self.project.parse_errors),
            },
            "files": sorted(self.project.modules.values()),
            "parse_errors": self.project.parse_errors,
        }


def analyze_path(root: str | Path) -> tuple[ProjectModel, SymbolTable, nx.DiGraph]:
    """Stages 1–3: load, extract AST/symbols/imports, build call graph."""
    root_path = Path(root).resolve()
    sources = read_sources(root_path)
    project = ProjectModel(root=str(root_path))
    table = SymbolTable()

    # Pass 1: extract functions + build symbol scopes.
    # Sort so outer functions are registered before nested ones.
    pending: list[tuple[str, object]] = []
    for module, (path, source) in sources.items():
        project.modules[module] = str(path)
        try:
            functions = extract_module(module, path, source)
        except SyntaxError as exc:
            project.parse_errors.append({"file": str(path), "line": exc.lineno, "message": exc.msg})
            continue
        project.functions.update(functions)
        for qn, fn in functions.items():
            pending.append((qn, fn))

    pending.sort(key=lambda item: item[0].count("."))
    for qn, fn in pending:
        maybe_parent = qn.rsplit(".", 1)[0]
        # Parent is another function if that qualname exists; else module scope.
        parent = maybe_parent if maybe_parent in project.functions else None
        table.add_function_scope(
            module=fn.module,
            func_name=fn.name,
            qualname=qn,
            file=fn.file,
            lineno=fn.lineno,
            param_names=[p.name for p in fn.params],
            parent_qualname=parent,
        )

    # Pass 2: imports into symbol table
    for module, (path, source) in sources.items():
        records = collect_imports(module, source)
        apply_imports_to_symbols(table, records)

    # Pass 3: type enrichment + call graph
    enrich_project_types(project)
    graph = build_call_graph(project, table)
    return project, table, graph


def run_analysis(
    target: str | Path,
    baseline: str | Path | None = None,
) -> AnalysisResult:
    """Full pipeline including optional baseline diff and all rules."""
    project, table, graph = analyze_path(target)
    baseline_model = None
    changes: list[FunctionChange] = []
    if baseline is not None:
        baseline_model, _, _ = analyze_path(baseline)
        changes = compare_projects(baseline_model, project)

    ctx = RuleContext(
        project=project,
        graph=graph,
        baseline=baseline_model,
        changes=changes,
    )
    findings = default_registry().run_all(ctx)
    cycles = find_cycles(graph)
    return AnalysisResult(
        project=project,
        graph=graph,
        symbol_table=table,
        findings=findings,
        changes=changes,
        baseline=baseline_model,
        cycles=cycles,
    )
