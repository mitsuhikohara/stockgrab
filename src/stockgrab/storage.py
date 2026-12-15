"""Where downloaded files and their metadata.json live, and duplicate detection."""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_dirname(keyword: str) -> str:
    """Turn a search keyword into a folder name that is valid on Windows, macOS and Linux."""
    name = _UNSAFE.sub("_", keyword).strip().rstrip(". ")
    return name or "_"


def media_dir(output_dir: Path, media_type: str, keyword: str) -> Path:
    """`<output_dir>/images/<keyword>` or `<output_dir>/videos/<keyword>`."""
    return Path(output_dir) / f"{media_type}s" / safe_dirname(keyword)


class MediaStore:
    """One folder of downloads plus its metadata.json.

    A file is skipped when its URL was downloaded before, or when its content
    (SHA-256) matches a file already in the folder.
    """

    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.metadata_path = self.directory / "metadata.json"
        self.entries: list[dict] = self._load()
        self._hashes = {e["hash"] for e in self.entries if "hash" in e}
        self._urls = {e["url"] for e in self.entries if "url" in e}

    def _load(self) -> list[dict]:
        if not self.metadata_path.exists():
            return []
        with open(self.metadata_path, encoding="utf-8") as f:
            return json.load(f)

    def has_url(self, url: str) -> bool:
        return url in self._urls

    def save(self, content: bytes, filename: str, entry: dict) -> Optional[dict]:
        """Write the file and record it. Returns None (and writes nothing) for a duplicate."""
        digest = hashlib.sha256(content).hexdigest()
        if digest in self._hashes:
            return None
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / filename).write_bytes(content)
        record = {
            "filename": filename,
            **entry,
            "hash": digest,
            "downloaded_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.entries.append(record)
        self._hashes.add(digest)
        if "url" in record:
            self._urls.add(record["url"])
        self._write()
        return record

    def _write(self) -> None:
        tmp = self.metadata_path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, indent=2, ensure_ascii=False)
        tmp.replace(self.metadata_path)

    def summary(self) -> dict:
        by_source: dict[str, int] = {}
        for entry in self.entries:
            source = entry.get("source", "unknown")
            by_source[source] = by_source.get(source, 0) + 1
        return {"total": len(self.entries), "by_source": by_source}
