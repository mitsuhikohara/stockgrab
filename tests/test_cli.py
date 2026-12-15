from conftest import FakeHttp, FakeResponse
from stockgrab.cli import main
from stockgrab.config import Settings


def _pixabay_http():
    return FakeHttp({
        "https://pixabay.com/api/": FakeResponse(json_data={"hits": [
            {"webformatURL": "https://cdn.pixabay.com/a.jpg", "pageURL": "https://pixabay.com/p/a",
             "user": "dave", "user_id": 1},
        ]}),
        "https://cdn.pixabay.com/a.jpg": FakeResponse(content=b"a"),
    })


def test_collect_then_list_and_summary(tmp_path, capsys):
    out = tmp_path / "out"
    settings = Settings(pixabay_api_key="KEY")

    assert main(["cat", "-o", str(out)], settings=settings, http=_pixabay_http()) == 0
    assert len(list((out / "images" / "cat").glob("pixabay_image_*.jpg"))) == 1

    capsys.readouterr()
    assert main(["cat", "-o", str(out), "--list"], settings=settings) == 0
    listing = capsys.readouterr().out
    assert "pixabay by dave" in listing and "https://pixabay.com/p/a" in listing

    assert main(["cat", "-o", str(out), "--summary"], settings=settings) == 0
    summary = capsys.readouterr().out
    assert "images: 1 (pixabay: 1)" in summary and "videos: 0" in summary


def test_collect_without_keys_fails_with_hint(tmp_path, capsys):
    assert main(["cat", "-o", str(tmp_path)], settings=Settings()) == 1
    assert "PEXELS_API_KEY" in capsys.readouterr().err


def test_list_works_without_keys(tmp_path, capsys):
    assert main(["cat", "-o", str(tmp_path), "--list"], settings=Settings()) == 0
    assert "images (0)" in capsys.readouterr().out
