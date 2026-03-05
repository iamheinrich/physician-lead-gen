from scrapers.base import SCRAPER_REGISTRY, BaseScraper

# Import scrapers to trigger registration
from scrapers import reddit  # noqa: F401
from scrapers import twitter  # noqa: F401

__all__ = ["BaseScraper", "SCRAPER_REGISTRY"]
