import json

import pytest

from analyzer import _build_prompt, _group_posts_by_author
from config import AnalysisConfig, ICPConfig, ICPProfile, ICPSignals, RedditConfig, TwitterConfig
from models import Post


def _make_post(author: str, platform: str = "reddit", text: str = "hello") -> Post:
    return Post(id=f"{platform}:1", platform=platform, author=author, text=text, url="http://x")


@pytest.fixture
def sample_config() -> ICPConfig:
    return ICPConfig(
        icp=ICPProfile(
            name="Test ICP",
            description="A test profile",
            signals=ICPSignals(
                topics=["digital health", "AI"],
                role_indicators=["physician", "MD"],
                negative_signals=["spam"],
            ),
            match_threshold=7,
        ),
        reddit=RedditConfig(),
        twitter=TwitterConfig(),
        analysis=AnalysisConfig(),
    )


class TestGroupPostsByAuthor:
    def test_groups_by_platform_author(self):
        posts = [
            _make_post("alice", "reddit"),
            _make_post("alice", "reddit"),
            _make_post("bob", "twitter"),
        ]
        groups = _group_posts_by_author(posts)
        assert len(groups["reddit:alice"]) == 2
        assert len(groups["twitter:bob"]) == 1

    def test_skips_deleted_authors(self):
        posts = [_make_post("[deleted]"), _make_post("real_user")]
        groups = _group_posts_by_author(posts)
        assert "[deleted]" not in str(groups.keys())
        assert "reddit:real_user" in groups

    def test_empty_input(self):
        assert _group_posts_by_author([]) == {}


class TestBuildPrompt:
    def test_includes_icp_info(self, sample_config):
        batch = {"reddit:alice": [_make_post("alice")]}
        prompt = _build_prompt(batch, sample_config)

        assert "Test ICP" in prompt
        assert "digital health" in prompt
        assert "physician" in prompt
        assert "spam" in prompt

    def test_includes_author_posts(self, sample_config):
        post = _make_post("alice", text="EHR is terrible")
        batch = {"reddit:alice": [post]}
        prompt = _build_prompt(batch, sample_config)

        assert "alice" in prompt
        assert "EHR is terrible" in prompt
        assert "reddit" in prompt

    def test_truncates_long_posts(self, sample_config):
        long_text = "x" * 1000
        post = _make_post("alice", text=long_text)
        batch = {"reddit:alice": [post]}
        prompt = _build_prompt(batch, sample_config)

        # Post text should be truncated to MAX_POST_CHARS (500)
        assert "x" * 500 in prompt
        assert "x" * 501 not in prompt

    def test_limits_posts_per_author(self, sample_config):
        posts = [
            Post(id=f"reddit:{i}", platform="reddit", author="alice", text=f"post {i}", url="http://x")
            for i in range(20)
        ]
        batch = {"reddit:alice": posts}
        prompt = _build_prompt(batch, sample_config)

        # Should only include MAX_POSTS_PER_AUTHOR (10)
        assert "post 9" in prompt
        assert "post 10" not in prompt

    def test_includes_match_threshold(self, sample_config):
        batch = {"reddit:alice": [_make_post("alice")]}
        prompt = _build_prompt(batch, sample_config)
        assert "7" in prompt
