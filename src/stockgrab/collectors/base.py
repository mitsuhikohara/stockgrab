"""Common download logic. Each service only implements `search()`."""

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import requests

from stockgrab.storage import MediaStore

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30
_DEFAULT_EXT = {"image": ".jpg", "video": ".mp4"}


@dataclass
class MediaItem:
    """One search result: what to download and who to credit."""

    url: str
    page_url: str = ""
    photographer: str = ""
    photographer_url: str = ""
    download_location: str = ""  # Unsplash only: must be pinged when the photo is downloaded


class Collector(ABC):
    source: str = ""
    media_type: str = "image"  # "image" or "video"
    max_per_page: int = 80
    default_base_url: str = ""  # the service's real API; `base_url` overrides it (e.g. the mock API)

    def __init__(
        self,
        api_key: str,
        http: Optional[requests.Session] = None,
        timeout: float = DEFAULT_TIMEOUT,
        base_url: Optional[str] = None,
    ):
        self.api_key = api_key
        self.http = http or requests.Session()
        self.timeout = timeout
        self.base_url = (base_url or self.default_base_url).rstrip("/")

    @abstractmethod
    def search(self, keyword: str, limit: int) -> list[MediaItem]:
        """Return up to `limit` results. May raise requests.RequestException."""

    def on_download(self, item: MediaItem) -> None:
        """Hook called after a file is saved (Unsplash uses it to report the download)."""

    def collect(self, keyword: str, limit: int, store: MediaStore) -> list[dict]:
        """Search, download new files into `store`, and return the saved metadata entries."""
        if limit <= 0:
            return []
        try:
            items = self.search(keyword, limit)
        except requests.RequestException as exc:
            logger.warning("%s %s search failed for %r: %s", self.source, self.media_type, keyword, exc)
            return []
        if not items:
            logger.info("%s: no %ss found for %r", self.source, self.media_type, keyword)
            return []

        saved = []
        for index, item in enumerate(items, start=1):
            entry = self._download(item, index, keyword, store)
            if entry:
                saved.append(entry)
        logger.info("%s: saved %d new %s(s) for %r", self.source, len(saved), self.media_type, keyword)
        return saved

    def _download(self, item: MediaItem, index: int, keyword: str, store: MediaStore) -> Optional[dict]:
        if store.has_url(item.url):
            logger.debug("Already downloaded, skipping: %s", item.url)
            return None
        try:
            response = self.http.get(item.url, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("Failed to download %s: %s", item.url, exc)
            return None

        _, ext = os.path.splitext(item.url.split("?")[0])
        if not ext or len(ext) > 5:
            ext = _DEFAULT_EXT[self.media_type]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.source}_{self.media_type}_{timestamp}_{index}{ext}"

        entry = store.save(
            response.content,
            filename,
            {
                "url": item.url,
                "source": self.source,
                "media_type": self.media_type,
                "keyword": keyword,
                "page_url": item.page_url,
                "photographer": item.photographer,
                "photographer_url": item.photographer_url,
            },
        )
        if entry is None:
            logger.debug("Duplicate content, skipping: %s", item.url)
            return None
        self.on_download(item)
        logger.info("Downloaded: %s", filename)
        return entry

    def _page_size(self, limit: int, minimum: int = 1) -> int:
        return max(minimum, min(limit, self.max_per_page))
