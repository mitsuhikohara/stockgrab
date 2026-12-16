"""Pixabay images. API docs: https://pixabay.com/api/docs/"""

from stockgrab.collectors.base import Collector, MediaItem

PIXABAY_API_URL = "https://pixabay.com/api"


class PixabayImageCollector(Collector):
    source = "pixabay"
    media_type = "image"
    max_per_page = 200
    min_per_page = 3  # the API rejects per_page < 3
    default_base_url = PIXABAY_API_URL

    def search(self, keyword: str, limit: int) -> list[MediaItem]:
        response = self.http.get(
            f"{self.base_url}/",
            params={
                "key": self.api_key,
                "q": keyword,
                "image_type": "photo",
                "per_page": self._page_size(limit, minimum=self.min_per_page),
                "safesearch": "true",
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        items = []
        for hit in response.json().get("hits", [])[:limit]:
            user, user_id = hit.get("user", ""), hit.get("user_id")
            items.append(
                MediaItem(
                    url=hit["webformatURL"],
                    page_url=hit.get("pageURL", ""),
                    photographer=user,
                    photographer_url=f"https://pixabay.com/users/{user}-{user_id}/" if user and user_id else "",
                )
            )
        return items
