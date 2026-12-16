"""The mock API (stockgrab.mock_api), called in-process: no sockets, no network."""

import struct

import pytest

from conftest import MockApiHttp
from stockgrab.cli import main
from stockgrab.collectors import build_collectors
from stockgrab.config import Settings
from stockgrab.mock_api import TOTAL_RESULTS, make_png, redact, respond, respond_to_url, setup_instructions
from stockgrab.storage import MediaStore

BASE = "http://mock.test"


def mock_settings(**overrides):
    values = dict(
        pexels_api_key="mock", pixabay_api_key="mock", unsplash_access_key="mock",
        pexels_api_url=f"{BASE}/pexels", pixabay_api_url=f"{BASE}/pixabay", unsplash_api_url=f"{BASE}/unsplash",
    )
    values.update(overrides)
    return Settings(**values)


def get(path, headers=None, **params):
    return respond_to_url(BASE + path, headers, params)


def png_size(data: bytes) -> tuple[int, int]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


# --- the API responses ---


def test_pexels_photos_have_the_real_shape():
    r = get("/pexels/v1/search", {"Authorization": "x"}, query="cat", per_page=3)
    assert r.status == 200
    photos = r.json()["photos"]
    assert len(photos) == 3
    assert set(photos[0]) >= {"url", "photographer", "photographer_url", "src"}
    assert photos[0]["src"]["original"].startswith(f"{BASE}/files/pexels/")


def test_results_are_stable_per_keyword_and_differ_between_keywords():
    def ids(keyword):
        r = get("/pexels/v1/search", {"Authorization": "x"}, query=keyword, per_page=5)
        return [p["id"] for p in r.json()["photos"]]

    assert ids("cat") == ids("cat") == ids("CAT")
    assert ids("cat") != ids("dog")


def test_pages_continue_and_end_at_total_results():
    def page(n):
        return get("/pexels/v1/search", {"Authorization": "x"}, query="cat", per_page=20, page=n).json()["photos"]

    assert page(1)[-1]["id"] + 1 == page(2)[0]["id"]
    assert len(page(3)) == TOTAL_RESULTS - 40
    assert page(4) == []


@pytest.mark.parametrize("path, headers, params, status", [
    ("/pexels/v1/search", {}, {"query": "cat"}, 401),
    ("/pexels/videos/search", {"Authorization": " "}, {"query": "cat"}, 401),
    ("/pexels/v1/search", {"Authorization": "x"}, {"query": ""}, 400),
    ("/pexels/v1/search", {"Authorization": "x"}, {"query": "cat", "per_page": 81}, 400),
    ("/pixabay/", {}, {"q": "cat"}, 400),
    ("/pixabay/", {}, {"key": "x", "q": "cat", "per_page": 2}, 400),
    ("/unsplash/search/photos", {"Authorization": "Bearer x"}, {"query": "cat"}, 401),
    ("/unsplash/photos/1/download", {}, {}, 401),
    ("/nowhere", {}, {}, 404),
    ("/files/pexels/1-99999.png", {}, {}, 404),
])
def test_bad_requests_are_rejected_like_the_real_apis(path, headers, params, status):
    assert get(path, headers, **params).status == status


def test_pixabay_errors_are_plain_text():
    r = get("/pixabay/", {}, q="cat")
    assert r.content_type == "text/plain" and r.body.startswith(b"[ERROR 400]")


def test_unsplash_caps_per_page_at_30():
    r = get("/unsplash/search/photos", {"Authorization": "Client-ID x"}, query="cat", per_page=50)
    assert len(r.json()["results"]) == 30


def test_pexels_videos_offer_several_widths():
    r = get("/pexels/videos/search", {"Authorization": "x"}, query="sea", per_page=1)
    widths = [f["width"] for f in r.json()["videos"][0]["video_files"]]
    assert widths == [426, 640, 1280]


def test_files_are_valid_pngs_with_the_requested_width_and_unique_content():
    a = get("/files/pixabay/123-640.png")
    b = get("/files/pixabay/124-640.png")
    assert a.status == 200 and a.content_type == "image/png"
    assert png_size(a.body) == (640, 427)
    assert a.body != b.body


def test_make_png_header():
    assert png_size(make_png(3, 2, 0x123456)) == (3, 2)


def test_redact_hides_keys_in_logged_urls():
    line = '"GET /pixabay/?key=SECRET&q=cat HTTP/1.1" 200 -'
    assert redact(line) == '"GET /pixabay/?key=***&q=cat HTTP/1.1" 200 -'


def test_setup_instructions_cover_every_setting():
    text = setup_instructions("http://127.0.0.1:8765")
    for name in ("PEXELS_API_KEY", "PIXABAY_API_KEY", "UNSPLASH_ACCESS_KEY"):
        assert f"export {name}=mock" in text and f'$env:{name} = "mock"' in text
    assert "STOCKGRAB_PIXABAY_API_URL=http://127.0.0.1:8765/pixabay" in text


def test_respond_without_state_still_answers_downloads():
    r = respond("/unsplash/photos/9/download", {}, {"authorization": "Client-ID x"}, BASE)
    assert r.status == 200 and r.json()["url"].endswith("/9-1920.png")


# --- stockgrab against the mock API ---


def test_every_collector_works_against_the_mock(tmp_path):
    http = MockApiHttp()
    for collector in build_collectors(mock_settings(), http):
        saved = collector.collect("cat", 4, MediaStore(tmp_path / collector.source / collector.media_type))
        assert len(saved) == 4, collector
        assert all("ample" in e["photographer"] and e["photographer_url"] for e in saved)  # made-up creators

    # Unsplash downloads were reported, and nothing left the mock host.
    assert len(http.state.unsplash_downloads) == 4
    assert all(url.startswith(BASE) for url in http.urls())


def test_pexels_videos_pick_the_640_file(tmp_path):
    http = MockApiHttp()
    video_collector = [c for c in build_collectors(mock_settings(), http) if c.media_type == "video"][0]
    saved = video_collector.collect("sea", 1, MediaStore(tmp_path))
    assert saved[0]["url"].endswith("-640.mp4")


def test_cli_end_to_end_with_rerun(tmp_path, capsys):
    out = tmp_path / "media"
    settings = mock_settings()
    args = ["mountain lake", "-o", str(out), "--num-images", "3", "--num-videos", "2"]

    assert main(args, settings=settings, http=MockApiHttp()) == 0
    assert "Done: 11 new file(s)" in capsys.readouterr().out  # 3 images x 3 services + 2 videos
    assert len(list((out / "images" / "mountain lake").glob("*.png"))) == 9

    assert main(args, settings=settings, http=MockApiHttp()) == 0
    assert "Done: 0 new file(s)" in capsys.readouterr().out  # same results: all skipped

    assert main(["mountain lake", "-o", str(out), "--summary"], settings=settings) == 0
    assert "images: 9 (pexels: 3, pixabay: 3, unsplash: 3)" in capsys.readouterr().out
