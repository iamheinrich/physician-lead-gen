from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from config import ICPConfig
    from models import Post

SCRAPER_REGISTRY: dict[str, type[BaseScraper]] = {}


def register_scraper(name: str):
    def decorator(cls: type[BaseScraper]):
        SCRAPER_REGISTRY[name] = cls
        return cls
    return decorator


class BaseScraper(ABC):
    @abstractmethod
    def scrape(self, config: ICPConfig) -> list[Post]:
        ...
