from __future__ import annotations

import logging
import sys

from analyzer import analyze_posts
from cache import filter_new_posts, mark_as_seen
from config import load_config
from models import Post
from reporter import generate_report
from scrapers import SCRAPER_REGISTRY

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    logger.info("Loading config...")
    config = load_config()

    platform_configs = {"reddit": config.reddit, "twitter": config.twitter}

    # Scrape from all enabled platforms
    all_posts: list[Post] = []
    platforms_scanned: list[str] = []

    for name, scraper_cls in SCRAPER_REGISTRY.items():
        pc = platform_configs.get(name)
        if not pc or not pc.enabled:
            logger.info(f"Skipping {name} (disabled in config)")
            continue

        logger.info(f"Scraping {name}...")
        try:
            scraper = scraper_cls()
            posts = scraper.scrape(config)
            all_posts.extend(posts)
            platforms_scanned.append(name)
            logger.info(f"{name}: {len(posts)} posts collected")
        except Exception:
            logger.exception(f"Error running {name} scraper, continuing with other platforms")

    if not all_posts:
        logger.warning("No posts collected from any platform. Check your API keys and config.")
        sys.exit(1)

    # Filter out already-seen posts
    new_posts, seen = filter_new_posts(all_posts)
    if not new_posts:
        logger.info("All posts have been seen before. No new leads to analyze.")
        sys.exit(0)

    # Count unique authors
    unique_authors = {p.platform_author_key for p in new_posts}
    logger.info(f"Analyzing {len(new_posts)} new posts from {len(unique_authors)} authors...")

    # Analyze with Claude
    results = analyze_posts(new_posts, config)

    # Mark posts as seen
    mark_as_seen(new_posts, seen)

    # Generate report
    report_path = generate_report(
        results=results,
        platforms_scanned=platforms_scanned,
        total_posts=len(new_posts),
        total_authors=len(unique_authors),
    )

    matched = [r for r in results if r.is_match]
    logger.info(f"Done! {len(matched)} leads found. Report: {report_path}")


if __name__ == "__main__":
    main()
