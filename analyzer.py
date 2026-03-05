from __future__ import annotations

import json
import logging
import subprocess
from itertools import islice

from config import ICPConfig
from models import AnalysisResult, Post

logger = logging.getLogger(__name__)

BATCH_SIZE = 10
MAX_POSTS_PER_AUTHOR = 10
MAX_POST_CHARS = 500
TIMEOUT_SECONDS = 120

JSON_SCHEMA = json.dumps({
    "type": "object",
    "properties": {
        "leads": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "handle": {"type": "string"},
                    "match_score": {"type": "integer", "minimum": 1, "maximum": 10},
                    "is_match": {"type": "boolean"},
                    "reasoning": {"type": "string"},
                    "role_evidence": {"type": "string"},
                    "key_posts": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["handle", "match_score", "is_match", "reasoning", "role_evidence", "key_posts"],
            },
        }
    },
    "required": ["leads"],
})


def _group_posts_by_author(posts: list[Post]) -> dict[str, list[Post]]:
    groups: dict[str, list[Post]] = {}
    for post in posts:
        if post.author == "[deleted]":
            continue
        key = post.platform_author_key
        groups.setdefault(key, []).append(post)
    return groups


def _build_prompt(
    author_batch: dict[str, list[Post]], config: ICPConfig
) -> str:
    icp = config.icp
    signals = icp.signals

    author_sections = []
    for author_key, posts in author_batch.items():
        platform, handle = author_key.split(":", 1)
        truncated = list(islice(posts, MAX_POSTS_PER_AUTHOR))
        posts_text = "\n---\n".join(
            f"[{p.url}]\n{p.text[:MAX_POST_CHARS]}" for p in truncated
        )
        author_sections.append(f"\n## Author: {handle} (platform: {platform})\n{posts_text}\n")
    authors_text = "".join(author_sections)

    return f"""You are an ICP (Ideal Customer Persona) analyst. Evaluate each author below against this ICP profile.

**ICP: {icp.name}**
{icp.description}

**Positive signals (topics):** {', '.join(signals.topics)}
**Role indicators:** {', '.join(signals.role_indicators)}
**Negative signals (disqualify):** {', '.join(signals.negative_signals)}

For each author, provide:
- match_score: 1-10 (10 = perfect match)
- is_match: true if score >= {icp.match_threshold}
- reasoning: 2-3 sentences explaining the score
- role_evidence: specific evidence of their role/profession
- key_posts: list of up to 3 most relevant post URLs

**Authors to evaluate:**
{authors_text}
"""


def _call_claude(prompt: str, model: str, retries: int = 1) -> dict | None:
    cmd = [
        "claude", "-p",
        "--model", model,
        "--output-format", "json",
        "--json-schema", JSON_SCHEMA,
    ]

    for attempt in range(retries + 1):
        try:
            result = subprocess.run(
                cmd,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
            if result.returncode != 0:
                logger.error(f"Claude CLI error (attempt {attempt + 1}): {result.stderr[:500]}")
                continue

            return json.loads(result.stdout)
        except subprocess.TimeoutExpired:
            logger.error(f"Claude CLI timed out (attempt {attempt + 1})")
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON from Claude (attempt {attempt + 1}): {e}")

    return None


def analyze_posts(posts: list[Post], config: ICPConfig) -> list[AnalysisResult]:
    author_groups = _group_posts_by_author(posts)
    logger.info(f"Analyzing {len(author_groups)} unique authors")

    results: list[AnalysisResult] = []
    author_items = list(author_groups.items())

    for i in range(0, len(author_items), BATCH_SIZE):
        batch = dict(author_items[i : i + BATCH_SIZE])
        logger.info(f"Processing batch {i // BATCH_SIZE + 1} ({len(batch)} authors)")

        prompt = _build_prompt(batch, config)
        response = _call_claude(prompt, config.analysis.model)

        if not response:
            logger.error("Failed to get analysis for batch, skipping")
            continue

        handle_to_platform = {
            key.split(":", 1)[1]: key.split(":", 1)[0] for key in batch
        }

        for lead_data in response.get("leads", []):
            handle = lead_data["handle"]
            platform = handle_to_platform.get(handle, "unknown")

            results.append(
                AnalysisResult(
                    handle=handle,
                    platform=platform,
                    match_score=lead_data["match_score"],
                    is_match=lead_data["is_match"],
                    reasoning=lead_data["reasoning"],
                    role_evidence=lead_data["role_evidence"],
                    key_posts=lead_data.get("key_posts", []),
                )
            )

    matched = [r for r in results if r.is_match]
    logger.info(f"Analysis complete: {len(matched)}/{len(results)} authors matched ICP")
    return results
