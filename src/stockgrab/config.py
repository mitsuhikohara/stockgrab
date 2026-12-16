"""Settings read from environment variables (and a .env file in the current directory)."""

import os
from dataclasses import dataclass
from typing import Mapping, Optional

from dotenv import find_dotenv, load_dotenv

DEFAULT_NUM_IMAGES = 10
DEFAULT_NUM_VIDEOS = 5


@dataclass(frozen=True)
class Settings:
    pexels_api_key: Optional[str] = None
    pixabay_api_key: Optional[str] = None
    unsplash_access_key: Optional[str] = None
    num_images: int = DEFAULT_NUM_IMAGES
    num_videos: int = DEFAULT_NUM_VIDEOS
    # API base URLs. None means the service's real API; set them to use the mock API (stockgrab-mock-api).
    pexels_api_url: Optional[str] = None
    pixabay_api_url: Optional[str] = None
    unsplash_api_url: Optional[str] = None

    @property
    def has_any_key(self) -> bool:
        return bool(self.pexels_api_key or self.pixabay_api_key or self.unsplash_access_key)


def _int(env: Mapping[str, str], name: str, default: int) -> int:
    value = env.get(name, "").strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {value!r}") from exc


def _url(env: Mapping[str, str], name: str) -> Optional[str]:
    value = env.get(name, "").strip()
    if not value:
        return None
    if not value.startswith(("http://", "https://")):
        raise ValueError(f"{name} must start with http:// or https://, got {value!r}")
    return value


def settings_from_env(env: Mapping[str, str]) -> Settings:
    def key(name: str) -> Optional[str]:
        return env.get(name, "").strip() or None

    return Settings(
        pexels_api_key=key("PEXELS_API_KEY"),
        pixabay_api_key=key("PIXABAY_API_KEY"),
        unsplash_access_key=key("UNSPLASH_ACCESS_KEY"),
        num_images=_int(env, "STOCKGRAB_NUM_IMAGES", DEFAULT_NUM_IMAGES),
        num_videos=_int(env, "STOCKGRAB_NUM_VIDEOS", DEFAULT_NUM_VIDEOS),
        pexels_api_url=_url(env, "STOCKGRAB_PEXELS_API_URL"),
        pixabay_api_url=_url(env, "STOCKGRAB_PIXABAY_API_URL"),
        unsplash_api_url=_url(env, "STOCKGRAB_UNSPLASH_API_URL"),
    )


def load_settings() -> Settings:
    """Load .env from the current directory (or a parent), then read os.environ.

    Variables already set in the environment win over the .env file.
    """
    load_dotenv(find_dotenv(usecwd=True))
    return settings_from_env(os.environ)
