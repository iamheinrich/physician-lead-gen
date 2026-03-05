from datetime import datetime, timezone

from models import AnalysisResult, Post


class TestPost:
    def test_platform_author_key(self):
        post = Post(id="1", platform="reddit", author="drsmith", text="hello", url="http://example.com")
        assert post.platform_author_key == "reddit:drsmith"

    def test_platform_author_key_twitter(self):
        post = Post(id="1", platform="twitter", author="drjones", text="hello", url="http://example.com")
        assert post.platform_author_key == "twitter:drjones"

    def test_optional_fields_default(self):
        post = Post(id="1", platform="reddit", author="u", text="t", url="http://x")
        assert post.created_at is None
        assert post.subreddit is None
        assert post.is_comment is False

    def test_all_fields(self):
        now = datetime.now(tz=timezone.utc)
        post = Post(
            id="reddit:abc",
            platform="reddit",
            author="drsmith",
            text="EHR is frustrating",
            url="https://reddit.com/r/medicine/abc",
            created_at=now,
            subreddit="medicine",
            is_comment=True,
        )
        assert post.created_at == now
        assert post.subreddit == "medicine"
        assert post.is_comment is True


class TestAnalysisResult:
    def test_profile_url_reddit(self):
        result = AnalysisResult(
            handle="drsmith",
            platform="reddit",
            match_score=8,
            is_match=True,
            reasoning="Strong match",
            role_evidence="Self-identified as physician",
        )
        assert result.profile_url == "https://reddit.com/u/drsmith"

    def test_profile_url_twitter(self):
        result = AnalysisResult(
            handle="drjones",
            platform="twitter",
            match_score=9,
            is_match=True,
            reasoning="Perfect match",
            role_evidence="MD in bio",
        )
        assert result.profile_url == "https://x.com/drjones"

    def test_profile_url_unknown_platform(self):
        result = AnalysisResult(
            handle="someone",
            platform="mastodon",
            match_score=5,
            is_match=False,
            reasoning="Unclear",
            role_evidence="None",
        )
        assert result.profile_url == ""

    def test_key_posts_default_empty(self):
        result = AnalysisResult(
            handle="x", platform="reddit", match_score=1,
            is_match=False, reasoning="r", role_evidence="e",
        )
        assert result.key_posts == []
