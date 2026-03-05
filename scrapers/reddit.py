from __future__ import annotations

import logging
from datetime import datetime, timezone

import praw

from config import ICPConfig, get_reddit_credentials
from models import Post
from scrapers.base import BaseScraper, register_scraper

logger = logging.getLogger(__name__)


@register_scraper("reddit")
class RedditScraper(BaseScraper):
    def scrape(self, config: ICPConfig) -> list[Post]:
        creds = get_reddit_credentials()
        if not creds:
            logger.warning("Reddit API credentials not configured, skipping Reddit")
            return []

        reddit = praw.Reddit(**creds)
        rc = config.reddit
        posts: list[Post] = []
        seen_ids: set[str] = set()

        # Search across configured subreddits
        for subreddit_name in rc.subreddits:
            try:
                subreddit = reddit.subreddit(subreddit_name)
                for query in rc.search_queries:
                    for submission in subreddit.search(
                        query, limit=rc.post_limit, time_filter=rc.time_filter
                    ):
                        post_id = f"reddit:{submission.id}"
                        if post_id in seen_ids:
                            continue
                        seen_ids.add(post_id)

                        posts.append(
                            Post(
                                id=post_id,
                                platform="reddit",
                                author=str(submission.author) if submission.author else "[deleted]",
                                text=f"{submission.title}\n\n{submission.selftext}"[:2000],
                                url=f"https://reddit.com{submission.permalink}",
                                created_at=datetime.fromtimestamp(
                                    submission.created_utc, tz=timezone.utc
                                ),
                                subreddit=subreddit_name,
                            )
                        )

                        # Collect comments if enabled
                        if rc.include_comments:
                            submission.comments.replace_more(limit=0)
                            for comment in submission.comments.list()[:10]:
                                comment_id = f"reddit:c_{comment.id}"
                                if comment_id in seen_ids:
                                    continue
                                seen_ids.add(comment_id)

                                if not comment.author or str(comment.author) == "[deleted]":
                                    continue

                                posts.append(
                                    Post(
                                        id=comment_id,
                                        platform="reddit",
                                        author=str(comment.author),
                                        text=comment.body[:2000],
                                        url=f"https://reddit.com{comment.permalink}",
                                        created_at=datetime.fromtimestamp(
                                            comment.created_utc, tz=timezone.utc
                                        ),
                                        subreddit=subreddit_name,
                                        is_comment=True,
                                    )
                                )
            except Exception:
                logger.exception(f"Error scraping r/{subreddit_name}")

        logger.info(f"Reddit: collected {len(posts)} posts/comments")
        return posts
