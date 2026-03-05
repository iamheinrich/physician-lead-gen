from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Post:
    id: str
    platform: str
    author: str
    text: str
    url: str
    created_at: datetime | None = None
    subreddit: str | None = None  # Reddit-specific
    is_comment: bool = False

    @property
    def platform_author_key(self) -> str:
        return f"{self.platform}:{self.author}"


PROFILE_URL_TEMPLATES: dict[str, str] = {
    "reddit": "https://reddit.com/u/{handle}",
    "twitter": "https://x.com/{handle}",
}


@dataclass
class AnalysisResult:
    handle: str
    platform: str
    match_score: int
    is_match: bool
    reasoning: str
    role_evidence: str
    key_posts: list[str] = field(default_factory=list)

    @property
    def profile_url(self) -> str:
        template = PROFILE_URL_TEMPLATES.get(self.platform)
        return template.format(handle=self.handle) if template else ""
