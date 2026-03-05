import json

import pytest

from cache import _load_seen, _save_seen, filter_new_posts, mark_as_seen
from models import Post


@pytest.fixture(autouse=True)
def use_tmp_cache(tmp_path, monkeypatch):
    import cache
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(cache, "CACHE_FILE", tmp_path / "seen_posts.json")


def _make_post(id: str) -> Post:
    return Post(id=id, platform="reddit", author="u", text="t", url="http://x")


class TestLoadSeen:
    def test_empty_when_no_file(self):
        assert _load_seen() == set()

    def test_loads_existing(self, tmp_path):
        (tmp_path / "seen_posts.json").write_text(json.dumps(["a", "b", "c"]))
        assert _load_seen() == {"a", "b", "c"}

    def test_handles_corrupted_file(self, tmp_path):
        (tmp_path / "seen_posts.json").write_text("not json{{{")
        assert _load_seen() == set()


class TestSaveSeen:
    def test_saves_sorted(self, tmp_path):
        _save_seen({"c", "a", "b"})
        data = json.loads((tmp_path / "seen_posts.json").read_text())
        assert data == ["a", "b", "c"]


class TestFilterNewPosts:
    def test_all_new(self):
        posts = [_make_post("1"), _make_post("2")]
        new, seen = filter_new_posts(posts)
        assert len(new) == 2
        assert seen == set()

    def test_filters_seen(self, tmp_path):
        (tmp_path / "seen_posts.json").write_text(json.dumps(["1"]))
        posts = [_make_post("1"), _make_post("2")]
        new, seen = filter_new_posts(posts)
        assert len(new) == 1
        assert new[0].id == "2"


class TestMarkAsSeen:
    def test_marks_and_persists(self, tmp_path):
        posts = [_make_post("x"), _make_post("y")]
        mark_as_seen(posts, set())
        data = json.loads((tmp_path / "seen_posts.json").read_text())
        assert set(data) == {"x", "y"}

    def test_merges_with_existing(self, tmp_path):
        mark_as_seen([_make_post("a")], {"existing"})
        data = json.loads((tmp_path / "seen_posts.json").read_text())
        assert set(data) == {"existing", "a"}
