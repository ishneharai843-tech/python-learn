"""Render findings and the full replay matrix into reports."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .models import Finding, ReplayResult


def to_json(findings: list[Finding], matrix: dict[str, dict[str, ReplayResult]]) -> str:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": _summary(findings),
        "findings": [f.to_dict() for f in findings],
        "matrix": {
            label: {ident: res.to_dict() for ident, res in per.items()}
            for label, per in matrix.items()
        },
    }
    return json.dumps(payload, indent=2)


def to_markdown(findings: list[Finding], matrix: dict[str, dict[str, ReplayResult]]) -> str:
    summary = _summary(findings)
    lines: list[str] = []
    lines.append("# IDOR / BAC Authorization Test Report")
    lines.append("")
    lines.append(f"_Generated: {datetime.now(timezone.utc).isoformat()}_")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Requests tested: **{len(matrix)}**")
    lines.append(f"- Findings: **{summary['total']}** "
                 f"(high: {summary['high']}, medium: {summary['medium']}, "
                 f"low: {summary['low']}, info: {summary['info']})")
    lines.append("")

    if findings:
        lines.append("## Findings")
        lines.append("")
        lines.append("| Severity | Kind | Method | URL | Owner | Replay identity | Owner status | Replay status |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for f in findings:
            lines.append(
                f"| {f.severity} | {f.kind} | {f.method} | `{f.url}` | "
                f"{f.owner or '-'} | {f.replay_identity} | "
                f"{f.owner_status if f.owner_status is not None else '-'} | "
                f"{f.replay_status if f.replay_status is not None else '-'} |"
            )
        lines.append("")
        lines.append("### Details")
        lines.append("")
        for i, f in enumerate(findings, 1):
            lines.append(f"#### {i}. [{f.severity.upper()}] {f.method} {f.url}")
            lines.append("")
            lines.append(f"- **Kind:** {f.kind}")
            lines.append(f"- **Owner (expected access):** {f.owner or '-'}")
            lines.append(f"- **Replayed as:** {f.replay_identity}")
            lines.append(f"- **Reason:** {f.reason}")
            snippet = f.evidence.get("replay_body_snippet", "")
            if snippet:
                lines.append("- **Response snippet:**")
                lines.append("")
                lines.append("```")
                lines.append(snippet)
                lines.append("```")
            lines.append("")
    else:
        lines.append("No suspected IDOR/BAC issues found by the heuristics. "
                     "This is not proof of absence — review the matrix below.")
        lines.append("")

    lines.append("## Replay matrix")
    lines.append("")
    for label, per in matrix.items():
        lines.append(f"### `{label}`")
        lines.append("")
        lines.append("| Identity | Status | Body len | Elapsed (ms) | Error |")
        lines.append("|---|---|---|---|---|")
        for ident, res in per.items():
            lines.append(
                f"| {ident} | {res.status_code} | {res.body_len} | "
                f"{res.elapsed_ms:.0f} | {res.error or ''} |"
            )
        lines.append("")

    return "\n".join(lines)


def _summary(findings: list[Finding]) -> dict:
    counts = {"total": len(findings), "high": 0, "medium": 0, "low": 0, "info": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts
