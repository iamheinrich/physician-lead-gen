from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv


@dataclass
class ICPSignals:
    topics: list[str] = field(default_factory=list)
    competitor_accounts: list[str] = field(default_factory=list)
    role_indicators: list[str] = field(default_factory=list)
    negative_signals: list[str] = field(default_factory=list)


@dataclass
class ICPProfile:
    name: str
    description: str
    signals: ICPSignals
    match_threshold: int = 7


@dataclass
class RedditConfig:
    enabled: bool = True
    subreddits: list[str] = field(default_factory=list)
    search_queries: list[str] = field(default_factory=list)
    post_limit: int = 50
    time_filter: str = "week"
    include_comments: bool = True


@dataclass
class TwitterConfig:
    enabled: bool = False
    search_queries: list[str] = field(default_factory=list)
    max_results: int = 100


@dataclass
class AnalysisConfig:
    model: str = "sonnet"


@dataclass
class ICPConfig:
    icp: ICPProfile
    reddit: RedditConfig
    twitter: TwitterConfig
    analysis: AnalysisConfig


def load_config(config_path: str = "icp_config.yaml") -> ICPConfig:
    load_dotenv()

    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(path) as f:
        raw = yaml.safe_load(f)

    icp_raw = raw["icp"]
    signals = ICPSignals(**icp_raw.get("signals", {}))
    icp = ICPProfile(
        name=icp_raw["name"],
        description=icp_raw.get("description", ""),
        signals=signals,
        match_threshold=icp_raw.get("match_threshold", 7),
    )

    reddit_raw = raw.get("platforms", {}).get("reddit", {})
    reddit = RedditConfig(**reddit_raw) if reddit_raw else RedditConfig()

    twitter_raw = raw.get("platforms", {}).get("twitter", {})
    twitter = TwitterConfig(**twitter_raw) if twitter_raw else TwitterConfig()

    analysis_raw = raw.get("analysis", {})
    analysis = AnalysisConfig(**analysis_raw) if analysis_raw else AnalysisConfig()

    return ICPConfig(icp=icp, reddit=reddit, twitter=twitter, analysis=analysis)


def get_reddit_credentials() -> dict[str, str] | None:
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None
    return {
        "client_id": client_id,
        "client_secret": client_secret,
        "user_agent": os.getenv("REDDIT_USER_AGENT", "lead-gen-bot/0.1"),
    }


def get_twitter_bearer_token() -> str | None:
    return os.getenv("TWITTER_BEARER_TOKEN") or None
