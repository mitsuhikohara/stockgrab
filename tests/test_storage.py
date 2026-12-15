import json

from stockgrab.storage import MediaStore, media_dir, safe_dirname


def test_safe_dirname_replaces_characters_invalid_on_windows():
    assert safe_dirname('a/b:c*d?"e') == "a_b_c_d__e"
    assert safe_dirname("猫 写真") == "猫 写真"
    assert safe_dirname("trailing. ") == "trailing"
    assert safe_dirname("...") == "_"


def test_media_dir_layout(tmp_path):
    assert media_dir(tmp_path, "image", "cat") == tmp_path / "images" / "cat"
    assert media_dir(tmp_path, "video", "cat") == tmp_path / "videos" / "cat"


def test_save_writes_file_and_metadata(tmp_path):
    store = MediaStore(tmp_path / "images" / "cat")
    entry = store.save(b"abc", "x.jpg", {"url": "https://e/x.jpg", "source": "pexels"})

    assert (store.directory / "x.jpg").read_bytes() == b"abc"
    saved = json.loads(store.metadata_path.read_text(encoding="utf-8"))
    assert saved == [entry]
    assert entry["source"] == "pexels" and len(entry["hash"]) == 64


def test_duplicate_content_and_url_survive_reload(tmp_path):
    directory = tmp_path / "d"
    MediaStore(directory).save(b"abc", "x.jpg", {"url": "https://e/x.jpg", "source": "s"})

    reloaded = MediaStore(directory)
    assert reloaded.has_url("https://e/x.jpg")
    assert reloaded.save(b"abc", "y.jpg", {"url": "https://e/y.jpg", "source": "s"}) is None
    assert not (directory / "y.jpg").exists()


def test_missing_folder_is_empty_and_not_created(tmp_path):
    store = MediaStore(tmp_path / "none")
    assert store.entries == []
    assert store.summary() == {"total": 0, "by_source": {}}
    assert not store.directory.exists()


def test_summary_counts_by_source(tmp_path):
    store = MediaStore(tmp_path)
    store.save(b"1", "1.jpg", {"url": "u1", "source": "pexels"})
    store.save(b"2", "2.jpg", {"url": "u2", "source": "pexels"})
    store.save(b"3", "3.jpg", {"url": "u3", "source": "unsplash"})
    assert store.summary() == {"total": 3, "by_source": {"pexels": 2, "unsplash": 1}}
