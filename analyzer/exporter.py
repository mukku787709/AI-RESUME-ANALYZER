"""Markdown report exporter for resume analysis results."""

from __future__ import annotations

from typing import Any


def analysis_to_markdown(report: dict[str, Any]) -> str:
    """Format an analysis payload into a clean downloadable Markdown report."""
    lines: list[str] = []
    target = report.get("target_role") or "General Evaluation"
    lines.append(f"# AI Resume Analysis Report — {target}")
    lines.append("")
    lines.append(
        f"**Overall Score:** {report.get('overall_score', 0)}/100 ({report.get('grade', '-')})  "
    )
    lines.append(f"**Analysis Mode:** {report.get('mode', 'local').upper()}")
    if report.get("ai_provider"):
        lines.append(f" ({report['ai_provider']} / {report.get('ai_model', '')})")
    lines.append("")
    lines.append(f"> {report.get('verdict', '')}")
    lines.append("")

    lines.append("## Score Breakdown")
    lines.append("")
    lines.append("| Category | Score | Summary |")
    lines.append("| --- | :---: | --- |")
    for sub in report.get("subscores", {}).values():
        lines.append(f"| {sub['label']} | {sub['score']}/100 | {sub['summary']} |")
    lines.append("")

    ai = report.get("ai_insights")
    if ai:
        lines.append("## AI Executive Review")
        lines.append("")
        if ai.get("executive_summary"):
            lines.append(ai["executive_summary"])
            lines.append("")
        role_fit = ai.get("role_fit") or {}
        if role_fit:
            lines.append(f"**Role Fit:** {role_fit.get('fit_level', 'N/A')} — {role_fit.get('reasoning', '')}")
            lines.append("")
        if ai.get("tailored_summary"):
            lines.append("### Suggested Professional Summary")
            lines.append(f"> {ai['tailored_summary']}")
            lines.append("")

    kw = report.get("keywords", {})
    if kw.get("has_job_description"):
        lines.append(f"## Job Keyword Match ({kw.get('match_percentage', 0)}%)")
        lines.append("")
        matched = [m["skill"] for m in kw.get("matched_skills", [])]
        missing = [m["skill"] for m in kw.get("missing_skills", [])]
        lines.append(f"- **Matched Skills:** {', '.join(matched) if matched else 'None'}")
        lines.append(f"- **Missing Skills:** {', '.join(missing) if missing else 'None'}")
        lines.append("")

    recs = report.get("recommendations", [])
    if recs:
        lines.append("## Prioritized Recommendations")
        lines.append("")
        for rec in recs:
            lines.append(
                f"- **[{rec['priority'].upper()}] {rec['title']}** ({rec['potential_gain']}): {rec['detail']}"
            )
        lines.append("")

    bullets = [b for b in report.get("bullet_analysis", []) if b.get("issues")]
    if bullets:
        lines.append("## Bullet Improvements")
        lines.append("")
        for b in bullets[:10]:
            lines.append(f"### Bullet #{b['index']} (Score: {b['score']}/100)")
            lines.append(f"- **Original:** {b['original']}")
            lines.append(f"- **Suggested:** {b['suggested_rewrite']}")
            lines.append(f"- **Notes:** {'; '.join(b['issues'])}")
            lines.append("")

    return "\n".join(lines).strip() + "\n"
