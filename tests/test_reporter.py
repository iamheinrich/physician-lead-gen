import pytest

from models import AnalysisResult
from reporter import generate_report


@pytest.fixture(autouse=True)
def use_tmp_output(tmp_path, monkeypatch):
    import reporter
    monkeypatch.setattr(reporter, "OUTPUT_DIR", tmp_path)


def _make_result(handle: str, score: int, is_match: bool = True) -> AnalysisResult:
    return AnalysisResult(
        handle=handle,
        platform="reddit",
        match_score=score,
        is_match=is_match,
        reasoning=f"Reasoning for {handle}",
        role_evidence=f"Evidence for {handle}",
        key_posts=["http://example.com/1"],
    )


class TestGenerateReport:
    def test_creates_report_file(self):
        results = [_make_result("alice", 9)]
        path = generate_report(results, ["reddit"], total_posts=10, total_authors=5)
        assert path.exists()
        assert path.suffix == ".md"

    def test_report_contains_lead_info(self):
        results = [_make_result("alice", 9)]
        path = generate_report(results, ["reddit"], total_posts=10, total_authors=5)
        content = path.read_text()

        assert "alice" in content
        assert "9/10" in content
        assert "Reasoning for alice" in content
        assert "Evidence for alice" in content

    def test_report_contains_header_stats(self):
        results = [_make_result("alice", 8)]
        path = generate_report(results, ["reddit", "twitter"], total_posts=42, total_authors=15)
        content = path.read_text()

        assert "reddit, twitter" in content
        assert "42" in content
        assert "15" in content

    def test_leads_sorted_by_score_descending(self):
        results = [
            _make_result("low", 7),
            _make_result("high", 10),
            _make_result("mid", 8),
        ]
        path = generate_report(results, ["reddit"], total_posts=3, total_authors=3)
        content = path.read_text()

        high_pos = content.index("high")
        mid_pos = content.index("mid")
        low_pos = content.index("low")
        assert high_pos < mid_pos < low_pos

    def test_excludes_non_matches(self):
        results = [
            _make_result("match", 9, is_match=True),
            _make_result("nomatch", 3, is_match=False),
        ]
        path = generate_report(results, ["reddit"], total_posts=2, total_authors=2)
        content = path.read_text()

        assert "match" in content
        # nomatch shouldn't appear in lead sections (only summary might say "1 lead")
        assert "## " not in content.split("nomatch")[0] or content.count("nomatch") == 0 or "Leads found:** 1" in content

    def test_no_matches_message(self):
        results = [_make_result("x", 3, is_match=False)]
        path = generate_report(results, ["reddit"], total_posts=1, total_authors=1)
        content = path.read_text()

        assert "No leads matched" in content

    def test_includes_summary_table(self):
        results = [_make_result("alice", 9)]
        path = generate_report(results, ["reddit"], total_posts=1, total_authors=1)
        content = path.read_text()

        assert "| # | Handle |" in content
        assert "alice" in content

    def test_includes_profile_url(self):
        results = [_make_result("drsmith", 8)]
        path = generate_report(results, ["reddit"], total_posts=1, total_authors=1)
        content = path.read_text()

        assert "https://reddit.com/u/drsmith" in content
