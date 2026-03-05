import pytest

from config import ICPConfig, load_config


@pytest.fixture
def config_yaml(tmp_path):
    content = """\
icp:
  name: "Test ICP"
  description: "A test ICP"
  signals:
    topics: ["topic1", "topic2"]
    role_indicators: ["doctor"]
    negative_signals: ["spam"]
  match_threshold: 6

platforms:
  reddit:
    enabled: true
    subreddits: ["medicine"]
    search_queries: ["test query"]
    post_limit: 10
    time_filter: "day"
    include_comments: false
  twitter:
    enabled: false
    search_queries: ["tw query"]
    max_results: 50

analysis:
  model: "haiku"
"""
    path = tmp_path / "test_config.yaml"
    path.write_text(content)
    return path


@pytest.fixture
def minimal_config_yaml(tmp_path):
    content = """\
icp:
  name: "Minimal"
  description: ""
"""
    path = tmp_path / "minimal.yaml"
    path.write_text(content)
    return path


class TestLoadConfig:
    def test_loads_full_config(self, config_yaml):
        config = load_config(str(config_yaml))

        assert config.icp.name == "Test ICP"
        assert config.icp.match_threshold == 6
        assert config.icp.signals.topics == ["topic1", "topic2"]
        assert config.icp.signals.role_indicators == ["doctor"]
        assert config.icp.signals.negative_signals == ["spam"]

    def test_reddit_config(self, config_yaml):
        config = load_config(str(config_yaml))

        assert config.reddit.enabled is True
        assert config.reddit.subreddits == ["medicine"]
        assert config.reddit.post_limit == 10
        assert config.reddit.time_filter == "day"
        assert config.reddit.include_comments is False

    def test_twitter_config(self, config_yaml):
        config = load_config(str(config_yaml))

        assert config.twitter.enabled is False
        assert config.twitter.search_queries == ["tw query"]
        assert config.twitter.max_results == 50

    def test_analysis_config(self, config_yaml):
        config = load_config(str(config_yaml))
        assert config.analysis.model == "haiku"

    def test_defaults_for_missing_platforms(self, minimal_config_yaml):
        config = load_config(str(minimal_config_yaml))

        assert config.reddit.enabled is True  # default
        assert config.reddit.subreddits == []
        assert config.twitter.enabled is False  # default
        assert config.analysis.model == "sonnet"  # default

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_config(str(tmp_path / "nonexistent.yaml"))
