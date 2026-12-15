"""Collectors for each stock media service."""

from typing import Optional

import requests

from stockgrab.collectors.base import Collector, MediaItem
from stockgrab.collectors.pexels import PexelsImageCollector, PexelsVideoCollector
from stockgrab.collectors.pixabay import PixabayImageCollector
from stockgrab.collectors.unsplash import UnsplashImageCollector
from stockgrab.config import Settings

__all__ = [
    "Collector",
    "MediaItem",
    "PexelsImageCollector",
    "PexelsVideoCollector",
    "PixabayImageCollector",
    "UnsplashImageCollector",
    "build_collectors",
]


def build_collectors(settings: Settings, http: Optional[requests.Session] = None) -> list[Collector]:
    """One collector per service/media type whose API key is set."""
    collectors: list[Collector] = []
    if settings.pexels_api_key:
        collectors.append(PexelsImageCollector(settings.pexels_api_key, http))
        collectors.append(PexelsVideoCollector(settings.pexels_api_key, http))
    if settings.pixabay_api_key:
        collectors.append(PixabayImageCollector(settings.pixabay_api_key, http))
    if settings.unsplash_access_key:
        collectors.append(UnsplashImageCollector(settings.unsplash_access_key, http))
    return collectors
