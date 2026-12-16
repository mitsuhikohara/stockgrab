"""Pexels images and videos. API docs: https://www.pexels.com/api/documentation/"""

from typing import Optional

from stockgrab.collectors.base import Collector, MediaItem

PREFERRED_VIDEO_WIDTH = 640
PEXELS_API_URL = "https://api.pexels.com"


class PexelsImageCollector(Collector):
    source = "pexels"
    media_type = "image"
    max_per_page = 80
    default_base_url = PEXELS_API_URL

    def search(self, keyword: str, limit: int) -> list[MediaItem]:
        response = self.http.get(
            f"{self.base_url}/v1/search",
            headers={"Authorization": self.api_key},
            params={"query": keyword, "per_page": self._page_size(limit)},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return [
            MediaItem(
                url=photo["src"]["original"],
                page_url=photo.get("url", ""),
                photographer=photo.get("photographer", ""),
                photographer_url=photo.get("photographer_url", ""),
            )
            for photo in response.json().get("photos", [])[:limit]
        ]


def pick_video_file(files: list[dict], preferred_width: int = PREFERRED_VIDEO_WIDTH) -> Optional[dict]:
    """Pick the file closest to `preferred_width`: exact match, else the smallest wider one, else the widest."""
    files = [f for f in files if f.get("link")]
    if not files:
        return None

    def width(f: dict) -> int:
        return f.get("width") or 0

    wider = sorted((f for f in files if width(f) >= preferred_width), key=width)
    return wider[0] if wider else max(files, key=width)


class PexelsVideoCollector(Collector):
    source = "pexels"
    media_type = "video"
    max_per_page = 80
    default_base_url = PEXELS_API_URL

    def search(self, keyword: str, limit: int) -> list[MediaItem]:
        response = self.http.get(
            f"{self.base_url}/videos/search",
            headers={"Authorization": self.api_key},
            params={"query": keyword, "per_page": self._page_size(limit)},
            timeout=self.timeout,
        )
        response.raise_for_status()
        items = []
        for video in response.json().get("videos", [])[:limit]:
            chosen = pick_video_file(video.get("video_files", []))
            if chosen is None:
                continue
            user = video.get("user") or {}
            items.append(
                MediaItem(
                    url=chosen["link"],
                    page_url=video.get("url", ""),
                    photographer=user.get("name", ""),
                    photographer_url=user.get("url", ""),
                )
            )
        return items
