"""Unsplash photos. API docs: https://unsplash.com/documentation"""

import logging

import requests

from stockgrab.collectors.base import Collector, MediaItem

logger = logging.getLogger(__name__)

UNSPLASH_API_URL = "https://api.unsplash.com"


class UnsplashImageCollector(Collector):
    source = "unsplash"
    media_type = "image"
    max_per_page = 30
    default_base_url = UNSPLASH_API_URL

    def _headers(self) -> dict:
        return {"Authorization": f"Client-ID {self.api_key}", "Accept-Version": "v1"}

    def search(self, keyword: str, limit: int) -> list[MediaItem]:
        response = self.http.get(
            f"{self.base_url}/search/photos",
            headers=self._headers(),
            params={"query": keyword, "per_page": self._page_size(limit)},
            timeout=self.timeout,
        )
        response.raise_for_status()
        items = []
        for result in response.json().get("results", [])[:limit]:
            user = result.get("user") or {}
            links = result.get("links") or {}
            items.append(
                MediaItem(
                    url=result["urls"]["regular"],
                    page_url=links.get("html", ""),
                    photographer=user.get("name", ""),
                    photographer_url=(user.get("links") or {}).get("html", ""),
                    download_location=links.get("download_location", ""),
                )
            )
        return items

    def on_download(self, item: MediaItem) -> None:
        # Unsplash API guidelines require triggering this endpoint whenever a photo is downloaded.
        if not item.download_location:
            return
        try:
            self.http.get(item.download_location, headers=self._headers(), timeout=self.timeout)
        except requests.RequestException as exc:
            logger.warning("Failed to report Unsplash download: %s", exc)
