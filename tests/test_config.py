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
