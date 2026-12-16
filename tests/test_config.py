import pytest

from stockgrab.config import DEFAULT_NUM_IMAGES, DEFAULT_NUM_VIDEOS, settings_from_env


def test_defaults_when_nothing_is_set():
    s = settings_from_env({})
    assert (s.num_images, s.num_videos) == (DEFAULT_NUM_IMAGES, DEFAULT_NUM_VIDEOS)
    assert not s.has_any_key


def test_reads_keys_and_counts():
    s = settings_from_env({
        "PEXELS_API_KEY": "p", "PIXABAY_API_KEY": " ", "UNSPLASH_ACCESS_KEY": "u",
        "STOCKGRAB_NUM_IMAGES": "3", "STOCKGRAB_NUM_VIDEOS": "1",
    })
    assert s.pexels_api_key == "p"
    assert s.pixabay_api_key is None  # blank means unset
    assert s.unsplash_access_key == "u"
    assert (s.num_images, s.num_videos) == (3, 1)
    assert s.has_any_key


def test_bad_count_names_the_variable():
    with pytest.raises(ValueError, match="STOCKGRAB_NUM_IMAGES"):
        settings_from_env({"STOCKGRAB_NUM_IMAGES": "many"})


def test_api_urls_default_to_the_real_services():
    s = settings_from_env({})
    assert (s.pexels_api_url, s.pixabay_api_url, s.unsplash_api_url) == (None, None, None)


def test_reads_api_urls():
    s = settings_from_env({
        "STOCKGRAB_PEXELS_API_URL": "http://127.0.0.1:8765/pexels",
        "STOCKGRAB_PIXABAY_API_URL": " ",
        "STOCKGRAB_UNSPLASH_API_URL": "https://proxy.example/unsplash",
    })
    assert s.pexels_api_url == "http://127.0.0.1:8765/pexels"
    assert s.pixabay_api_url is None  # blank means the real service
    assert s.unsplash_api_url == "https://proxy.example/unsplash"


def test_bad_api_url_names_the_variable():
    with pytest.raises(ValueError, match="STOCKGRAB_PIXABAY_API_URL"):
        settings_from_env({"STOCKGRAB_PIXABAY_API_URL": "localhost:8765"})
