from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from models import AnalysisResult

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path("output")
MAX_LEADS = 20


def generate_report(
    results: list[AnalysisResult],
    platforms_scanned: list[str],
    total_posts: int,
    total_authors: int,
) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    now = datetime.now()
    filename = f"report_{now.strftime('%Y-%m-%d_%H%M%S')}.md"
    filepath = OUTPUT_DIR / filename

    matched = [r for r in results if r.is_match]
    matched.sort(key=lambda r: r.match_score, reverse=True)
    leads = matched[:MAX_LEADS]

    lines: list[str] = []

    # Header
    lines.append(f"# ICP Lead Report — {now.strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append(f"**Platforms scanned:** {', '.join(platforms_scanned)}")
    lines.append(f"**Total posts analyzed:** {total_posts}")
    lines.append(f"**Unique authors evaluated:** {total_authors}")
    lines.append(f"**Leads found:** {len(leads)}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Per-lead sections
    for i, lead in enumerate(leads, 1):
        lines.append(f"## {i}. {lead.handle} — Score: {lead.match_score}/10")
        lines.append("")
        lines.append(f"**Platform:** {lead.platform}")
        if lead.profile_url:
            lines.append(f"**Profile:** {lead.profile_url}")
        lines.append(f"**Role evidence:** {lead.role_evidence}")
        lines.append(f"**Reasoning:** {lead.reasoning}")
        lines.append("")
        if lead.key_posts:
            lines.append("**Key posts:**")
            for url in lead.key_posts:
                lines.append(f"- {url}")
            lines.append("")
        lines.append("---")
        lines.append("")

    # Summary table
    if leads:
        lines.append("## Summary")
        lines.append("")
        lines.append("| # | Handle | Platform | Score | Role Evidence |")
        lines.append("|---|--------|----------|-------|---------------|")
        for i, lead in enumerate(leads, 1):
            evidence = lead.role_evidence[:60] + "..." if len(lead.role_evidence) > 60 else lead.role_evidence
            lines.append(f"| {i} | {lead.handle} | {lead.platform} | {lead.match_score}/10 | {evidence} |")
        lines.append("")
    else:
        lines.append("*No leads matched the ICP threshold.*")
        lines.append("")

    filepath.write_text("\n".join(lines))
    logger.info(f"Report written to {filepath}")
    return filepath
