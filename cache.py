from __future__ import annotations

import json
import logging
from pathlib import Path

from models import Post

logger = logging.getLogger(__name__)

CACHE_DIR = Path("cache")
CACHE_FILE = CACHE_DIR / "seen_posts.json"


def _load_seen() -> set[str]:
    if not CACHE_FILE.exists():
        return set()
    try:
        with open(CACHE_FILE) as f:
            return set(json.load(f))
    except (json.JSONDecodeError, TypeError):
        logger.warning("Corrupted cache file, starting fresh")
        return set()


def _save_seen(seen: set[str]) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    with open(CACHE_FILE, "w") as f:
        json.dump(sorted(seen), f, indent=2)


def filter_new_posts(posts: list[Post]) -> tuple[list[Post], set[str]]:
    seen = _load_seen()
    new_posts = [p for p in posts if p.id not in seen]
    logger.info(f"Cache: {len(posts)} total, {len(new_posts)} new, {len(posts) - len(new_posts)} cached")
    return new_posts, seen


def mark_as_seen(posts: list[Post], seen: set[str]) -> None:
    seen.update(p.id for p in posts)
    _save_seen(seen)
    logger.info(f"Cache updated: {len(seen)} total entries")
