import pytest
import requests

from conftest import FakeHttp, FakeResponse
from stockgrab.collectors import (
    PexelsImageCollector,
    PexelsVideoCollector,
    PixabayImageCollector,
    UnsplashImageCollector,
    build_collectors,
)
from stockgrab.collectors.pexels import pick_video_file
from stockgrab.config import Settings
from stockgrab.storage import MediaStore

PEXELS_PHOTOS = {
    "photos": [
        {
            "url": "https://www.pexels.com/photo/1/",
            "photographer": "Alice",
            "photographer_url": "https://www.pexels.com/@alice",
            "src": {"original": "https://images.pexels.com/photos/1/a.jpeg"},
        },
        {
            "url": "https://www.pexels.com/photo/2/",
            "photographer": "Bob",
            "photographer_url": "https://www.pexels.com/@bob",
            "src": {"original": "https://images.pexels.com/photos/2/b.png?auto=compress"},
        },
    ]
}


def test_pexels_images_download_with_credits(tmp_path):
    http = FakeHttp({
        "https://api.pexels.com/v1/search": FakeResponse(json_data=PEXELS_PHOTOS),
        "https://images.pexels.com/photos/1/": FakeResponse(content=b"one"),
        "https://images.pexels.com/photos/2/": FakeResponse(content=b"two"),
    })
    store = MediaStore(tmp_path)
    saved = PexelsImageCollector("KEY", http).collect("cat", 2, store)

    assert [e["photographer"] for e in saved] == ["Alice", "Bob"]
    assert saved[0]["filename"].startswith("pexels_image_") and saved[0]["filename"].endswith(".jpeg")
    assert saved[1]["filename"].endswith(".png")  # query string is ignored for the extension
    assert saved[0]["page_url"] == "https://www.pexels.com/photo/1/"
    search_kwargs = http.calls[0][1]
    assert search_kwargs["headers"] == {"Authorization": "KEY"}
    assert search_kwargs["params"] == {"query": "cat", "per_page": 2}
    assert "timeout" in search_kwargs


def test_second_run_skips_known_urls_without_downloading(tmp_path):
    routes = {
        "https://api.pexels.com/v1/search": FakeResponse(json_data=PEXELS_PHOTOS),
        "https://images.pexels.com/": FakeResponse(content=b"x"),
    }
    PexelsImageCollector("KEY", FakeHttp(routes)).collect("cat", 1, MediaStore(tmp_path))

    http = FakeHttp(routes)
    saved = PexelsImageCollector("KEY", http).collect("cat", 1, MediaStore(tmp_path))
    assert saved == []
    assert http.urls() == ["https://api.pexels.com/v1/search"]


def test_same_content_from_different_urls_is_saved_once(tmp_path):
    http = FakeHttp({
        "https://api.pexels.com/v1/search": FakeResponse(json_data=PEXELS_PHOTOS),
        "https://images.pexels.com/": FakeResponse(content=b"same"),
    })
    saved = PexelsImageCollector("KEY", http).collect("cat", 2, MediaStore(tmp_path))
    assert len(saved) == 1


def test_search_error_returns_empty_list(tmp_path):
    http = FakeHttp({"https://api.pexels.com/v1/search": FakeResponse(401)})
    assert PexelsImageCollector("BAD", http).collect("cat", 3, MediaStore(tmp_path)) == []

    http = FakeHttp({"https://api.pexels.com/v1/search": requests.ConnectionError("offline")})
    assert PexelsImageCollector("KEY", http).collect("cat", 3, MediaStore(tmp_path)) == []


def test_failed_download_is_skipped(tmp_path):
    http = FakeHttp({
        "https://api.pexels.com/v1/search": FakeResponse(json_data=PEXELS_PHOTOS),
        "https://images.pexels.com/photos/1/": FakeResponse(500),
        "https://images.pexels.com/photos/2/": FakeResponse(content=b"two"),
    })
    saved = PexelsImageCollector("KEY", http).collect("cat", 2, MediaStore(tmp_path))
    assert [e["photographer"] for e in saved] == ["Bob"]


def test_zero_limit_makes_no_request(tmp_path):
    http = FakeHttp()
    assert PexelsImageCollector("KEY", http).collect("cat", 0, MediaStore(tmp_path)) == []
    assert http.calls == []


def test_pick_video_file_prefers_640_then_smallest_wider_then_widest():
    files = [{"width": 1920, "link": "hd"}, {"width": 640, "link": "sd"}, {"width": 960, "link": "md"}]
    assert pick_video_file(files)["link"] == "sd"
    assert pick_video_file([{"width": 1920, "link": "hd"}, {"width": 960, "link": "md"}])["link"] == "md"
    assert pick_video_file([{"width": 320, "link": "a"}, {"width": 426, "link": "b"}])["link"] == "b"
    assert pick_video_file([{"width": 640}]) is None
    assert pick_video_file([]) is None


def test_pexels_videos(tmp_path):
    http = FakeHttp({
        "https://api.pexels.com/videos/search": FakeResponse(json_data={"videos": [{
            "url": "https://www.pexels.com/video/9/",
            "user": {"name": "Carol", "url": "https://www.pexels.com/@carol"},
            "video_files": [{"width": 1280, "link": "https://videos.pexels.com/9/hd.mp4"},
                            {"width": 640, "link": "https://videos.pexels.com/9/sd.mp4"}],
        }]}),
        "https://videos.pexels.com/9/sd.mp4": FakeResponse(content=b"video"),
    })
    saved = PexelsVideoCollector("KEY", http).collect("sea", 1, MediaStore(tmp_path))
    assert saved[0]["url"].endswith("sd.mp4")
    assert saved[0]["media_type"] == "video"
    assert saved[0]["photographer"] == "Carol"


def test_pixabay_asks_for_at_least_three_but_keeps_limit(tmp_path):
    hits = [{"webformatURL": f"https://cdn.pixabay.com/{i}.jpg", "pageURL": f"https://pixabay.com/p/{i}",
             "user": "dave", "user_id": 42} for i in range(3)]
    http = FakeHttp({
        "https://pixabay.com/api/": FakeResponse(json_data={"hits": hits}),
        "https://cdn.pixabay.com/0.jpg": FakeResponse(content=b"0"),
    })
    saved = PixabayImageCollector("KEY", http).collect("dog", 1, MediaStore(tmp_path))

    assert http.calls[0][1]["params"]["per_page"] == 3
    assert len(saved) == 1
    assert saved[0]["photographer_url"] == "https://pixabay.com/users/dave-42/"


def test_unsplash_reports_download_and_uses_client_id_header(tmp_path):
    http = FakeHttp({
        "https://api.unsplash.com/search/photos": FakeResponse(json_data={"results": [{
            "urls": {"regular": "https://images.unsplash.com/photo-1?ixid=abc&w=1080"},
            "links": {"html": "https://unsplash.com/photos/1",
                      "download_location": "https://api.unsplash.com/photos/1/download?ixid=abc"},
            "user": {"name": "Erin", "links": {"html": "https://unsplash.com/@erin"}},
        }]}),
        "https://images.unsplash.com/": FakeResponse(content=b"img"),
        "https://api.unsplash.com/photos/1/download": FakeResponse(json_data={}),
    })
    saved = UnsplashImageCollector("KEY", http).collect("tree", 40, MediaStore(tmp_path))

    assert saved[0]["filename"].endswith(".jpg")  # no extension in the URL
    assert saved[0]["photographer"] == "Erin"
    assert http.calls[0][1]["params"]["per_page"] == 30  # API maximum
    assert http.calls[0][1]["headers"]["Authorization"] == "Client-ID KEY"
    assert "https://api.unsplash.com/photos/1/download?ixid=abc" in http.urls()


def test_build_collectors_uses_only_services_with_keys():
    assert build_collectors(Settings()) == []
    sources = [(c.source, c.media_type) for c in build_collectors(Settings(pexels_api_key="p", unsplash_access_key="u"))]
    assert sources == [("pexels", "image"), ("pexels", "video"), ("unsplash", "image")]


def test_collectors_use_the_real_apis_by_default():
    settings = Settings(pexels_api_key="p", pixabay_api_key="x", unsplash_access_key="u")
    http = FakeHttp()  # answers 404, so search() raises after recording the URL
    for collector in build_collectors(settings, http):
        with pytest.raises(requests.HTTPError):
            collector.search("cat", 3)
    assert http.urls() == [
        "https://api.pexels.com/v1/search",
        "https://api.pexels.com/videos/search",
        "https://pixabay.com/api/",
        "https://api.unsplash.com/search/photos",
    ]


def test_base_urls_from_settings_replace_the_real_apis():
    settings = Settings(
        pexels_api_key="p", pixabay_api_key="x", unsplash_access_key="u",
        pexels_api_url="http://localhost:1/pexels/",  # trailing slash is fine
        pixabay_api_url="http://localhost:1/pixabay",
        unsplash_api_url="http://localhost:1/unsplash",
    )
    http = FakeHttp()  # answers 404, so search() raises after recording the URL
    for collector in build_collectors(settings, http):
        with pytest.raises(requests.HTTPError):
            collector.search("cat", 3)
    assert http.urls() == [
        "http://localhost:1/pexels/v1/search",
        "http://localhost:1/pexels/videos/search",
        "http://localhost:1/pixabay/",
        "http://localhost:1/unsplash/search/photos",
    ]
