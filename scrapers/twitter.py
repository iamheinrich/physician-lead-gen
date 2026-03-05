from __future__ import annotations

import logging
from datetime import datetime, timezone

import httpx

from config import ICPConfig, get_twitter_bearer_token
from models import Post
from scrapers.base import BaseScraper, register_scraper

logger = logging.getLogger(__name__)

SEARCH_URL = "https://api.twitter.com/2/tweets/search/recent"


@register_scraper("twitter")
class TwitterScraper(BaseScraper):
    def scrape(self, config: ICPConfig) -> list[Post]:
        bearer = get_twitter_bearer_token()
        if not bearer:
            logger.warning("Twitter bearer token not configured, skipping X")
            return []

        tc = config.twitter
        headers = {"Authorization": f"Bearer {bearer}"}
        posts: list[Post] = []
        seen_ids: set[str] = set()

        for query in tc.search_queries:
            try:
                resp = httpx.get(
                    SEARCH_URL,
                    headers=headers,
                    params={
                        "query": f"{query} -is:retweet lang:en",
                        "max_results": min(tc.max_results, 100),
                        "tweet.fields": "author_id,created_at,text",
                        "expansions": "author_id",
                        "user.fields": "username",
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                data = resp.json()
            except Exception:
                logger.exception(f"Error searching X for: {query}")
                continue

            tweets = data.get("data", [])
            users = {
                u["id"]: u["username"]
                for u in data.get("includes", {}).get("users", [])
            }

            for tweet in tweets:
                tweet_id = f"twitter:{tweet['id']}"
                if tweet_id in seen_ids:
                    continue
                seen_ids.add(tweet_id)

                author_id = tweet.get("author_id", "")
                username = users.get(author_id, author_id)

                created = None
                if "created_at" in tweet:
                    created = datetime.fromisoformat(
                        tweet["created_at"].replace("Z", "+00:00")
                    )

                posts.append(
                    Post(
                        id=tweet_id,
                        platform="twitter",
                        author=username,
                        text=tweet.get("text", "")[:2000],
                        url=f"https://x.com/{username}/status/{tweet['id']}",
                        created_at=created,
                    )
                )

        logger.info(f"Twitter/X: collected {len(posts)} tweets")
        return posts
