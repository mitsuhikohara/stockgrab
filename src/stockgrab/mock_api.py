"""A local stand-in for the Pexels, Pixabay and Unsplash APIs, with made-up data.

Run it with `stockgrab-mock-api` and point stockgrab at it (the command prints the settings),
to try or develop stockgrab without accounts, API keys or network access.

- Responses have the same shape as the real APIs (only the fields stockgrab uses, plus a few more).
- Every keyword returns the same results each time, so re-runs show the duplicate skipping.
- Images are generated PNGs; videos are small placeholder files, not playable videos.
- Any non-empty key is accepted. Requests without one are rejected like the real APIs do.

`respond()` holds all the logic and needs no sockets, so tests can call it directly.
"""

import argparse
import hashlib
import json
import re
import struct
import sys
import zlib
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Mapping, Optional, Sequence
from urllib.parse import parse_qs, urlsplit

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
TOTAL_RESULTS = 50  # results available per keyword and service
VIDEO_WIDTHS = (426, 640, 1280)
_SECRET_PARAMS = re.compile(r"(?i)\b(key|client_id)=[^&\s]*")


@dataclass
class MockResponse:
    status: int
    body: bytes
    content_type: str = "application/json"

    def json(self):
        return json.loads(self.body)


@dataclass
class MockState:
    """What the server has seen. Tests and the console log use it."""

    unsplash_downloads: list[str] = field(default_factory=list)


def _json(data, status: int = 200) -> MockResponse:
    return MockResponse(status, json.dumps(data, ensure_ascii=False).encode("utf-8"))


def _error(status: int, message: str) -> MockResponse:
    return _json({"error": message}, status)


def _seed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:8], 16)


def _int_param(query: Mapping[str, str], name: str, default: int) -> Optional[int]:
    try:
        return int(query.get(name, default))
    except ValueError:
        return None


def _page_ids(service: str, keyword: str, page: int, per_page: int) -> list[int]:
    """Stable ids for one page of results for this keyword."""
    start = (page - 1) * per_page
    count = max(0, min(per_page, TOTAL_RESULTS - start))
    base = _seed(service, keyword.lower()) % 900_000 + 100_000
    return [base + start + i for i in range(count)]


def _creator(photo_id: int) -> tuple[str, str]:
    """A made-up creator: (display name, username)."""
    n = photo_id % 20 + 1
    return f"Sample Creator {n:02d}", f"sample_creator_{n:02d}"


def make_png(width: int, height: int, seed: int) -> bytes:
    """A two-tone PNG whose colours depend on `seed` (so every file has different content)."""
    r, g, b = (seed >> 16) & 0xFF, (seed >> 8) & 0xFF, seed & 0xFF
    light = bytes((r, g, b))
    dark = bytes((r // 2, g // 2, b // 2))
    band_top, band_bottom = height // 3, 2 * height // 3
    rows = b"".join(
        b"\x00" + (dark if band_top <= y < band_bottom else light) * width for y in range(height)
    )

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def _image_size(width: int, ratio: float = 2 / 3) -> tuple[int, int]:
    return width, max(1, round(width * ratio))


# --- Pexels ---------------------------------------------------------------------------------------


def _pexels_auth(headers: Mapping[str, str]) -> Optional[MockResponse]:
    if not headers.get("authorization", "").strip():
        return _error(401, "Unauthorized: set the Authorization header to your API key")
    return None


def _pexels_page(query: Mapping[str, str]):
    keyword = query.get("query", "").strip()
    per_page, page = _int_param(query, "per_page", 15), _int_param(query, "page", 1)
    if not keyword:
        return None, _error(400, "query is required")
    if per_page is None or page is None or not 1 <= per_page <= 80 or page < 1:
        return None, _error(400, "per_page must be 1-80 and page must be 1 or more")
    return (keyword, page, per_page), None


def _pexels_photos(base: str, query: Mapping[str, str], headers: Mapping[str, str]) -> MockResponse:
    denied = _pexels_auth(headers)
    if denied:
        return denied
    parsed, bad = _pexels_page(query)
    if bad:
        return bad
    keyword, page, per_page = parsed
    photos = []
    for photo_id in _page_ids("pexels", keyword, page, per_page):
        name, username = _creator(photo_id)
        files = f"{base}/files/pexels/{photo_id}"
        photos.append({
            "id": photo_id,
            "width": 1280,
            "height": 853,
            "url": f"{base}/pexels/photo/{photo_id}/",
            "photographer": name,
            "photographer_url": f"{base}/pexels/@{username}",
            "alt": f"{keyword} (sample {photo_id})",
            "src": {
                "original": f"{files}-1280.png",
                "large2x": f"{files}-940.png",
                "large": f"{files}-640.png",
                "medium": f"{files}-350.png",
            },
        })
    return _json({"page": page, "per_page": per_page, "total_results": TOTAL_RESULTS, "photos": photos})


def _pexels_videos(base: str, query: Mapping[str, str], headers: Mapping[str, str]) -> MockResponse:
    denied = _pexels_auth(headers)
    if denied:
        return denied
    parsed, bad = _pexels_page(query)
    if bad:
        return bad
    keyword, page, per_page = parsed
    videos = []
    for video_id in _page_ids("pexels-video", keyword, page, per_page):
        name, username = _creator(video_id)
        videos.append({
            "id": video_id,
            "url": f"{base}/pexels/video/{video_id}/",
            "duration": 10,
            "user": {"name": name, "url": f"{base}/pexels/@{username}"},
            "video_files": [
                {
                    "id": video_id * 10 + i,
                    "quality": "hd" if width >= 1280 else "sd",
                    "file_type": "video/mp4",
                    "width": width,
                    "height": round(width * 9 / 16),
                    "link": f"{base}/files/pexels-video/{video_id}-{width}.mp4",
                }
                for i, width in enumerate(VIDEO_WIDTHS)
            ],
        })
    return _json({"page": page, "per_page": per_page, "total_results": TOTAL_RESULTS, "videos": videos})


# --- Pixabay --------------------------------------------------------------------------------------


def _pixabay(base: str, query: Mapping[str, str]) -> MockResponse:
    # The real API answers errors with plain text.
    def text_error(message: str) -> MockResponse:
        return MockResponse(400, f"[ERROR 400] {message}".encode("utf-8"), "text/plain")

    if not query.get("key", "").strip():
        return text_error("Invalid or missing API key")
    per_page, page = _int_param(query, "per_page", 20), _int_param(query, "page", 1)
    if per_page is None or page is None or not 3 <= per_page <= 200 or page < 1:
        return text_error('"per_page" is out of valid range (3-200).')
    keyword = query.get("q", "").strip()
    hits = []
    for hit_id in _page_ids("pixabay", keyword, page, per_page):
        name, username = _creator(hit_id)
        files = f"{base}/files/pixabay/{hit_id}"
        hits.append({
            "id": hit_id,
            "pageURL": f"{base}/pixabay/photos/{hit_id}/",
            "type": "photo",
            "tags": keyword,
            "previewURL": f"{files}-150.png",
            "webformatURL": f"{files}-640.png",
            "largeImageURL": f"{files}-1280.png",
            "user": username,
            "user_id": hit_id % 20 + 1,
            "userImageURL": "",
        })
    return _json({"total": TOTAL_RESULTS, "totalHits": TOTAL_RESULTS, "hits": hits})


# --- Unsplash -------------------------------------------------------------------------------------


def _unsplash_auth(headers: Mapping[str, str]) -> Optional[MockResponse]:
    value = headers.get("authorization", "")
    if not value.startswith("Client-ID ") or not value[len("Client-ID "):].strip():
        return _json({"errors": ["OAuth error: The access token is invalid"]}, 401)
    return None


def _unsplash_search(base: str, query: Mapping[str, str], headers: Mapping[str, str]) -> MockResponse:
    denied = _unsplash_auth(headers)
    if denied:
        return denied
    keyword = query.get("query", "").strip()
    per_page, page = _int_param(query, "per_page", 10), _int_param(query, "page", 1)
    if not keyword:
        return _json({"errors": ["query is missing"]}, 400)
    if per_page is None or page is None or page < 1:
        return _json({"errors": ["per_page and page must be numbers"]}, 400)
    per_page = max(1, min(per_page, 30))  # the real API caps it silently
    results = []
    for photo_id in _page_ids("unsplash", keyword, page, per_page):
        name, username = _creator(photo_id)
        files = f"{base}/files/unsplash/{photo_id}"
        page_url = f"{base}/unsplash/photos/{photo_id}"
        results.append({
            "id": str(photo_id),
            "width": 1080,
            "height": 720,
            "alt_description": f"{keyword} (sample {photo_id})",
            "urls": {
                "raw": f"{files}-2400.png",
                "full": f"{files}-1920.png",
                "regular": f"{files}-1080.png",
                "small": f"{files}-400.png",
                "thumb": f"{files}-200.png",
            },
            "links": {
                "self": f"{base}/unsplash/photos/{photo_id}",
                "html": page_url,
                "download": f"{page_url}/download",
                "download_location": f"{base}/unsplash/photos/{photo_id}/download",
            },
            "user": {"name": name, "username": username, "links": {"html": f"{base}/unsplash/@{username}"}},
        })
    total_pages = -(-TOTAL_RESULTS // per_page)
    return _json({"total": TOTAL_RESULTS, "total_pages": total_pages, "results": results})


def _unsplash_download(base: str, photo_id: str, headers: Mapping[str, str], state: MockState) -> MockResponse:
    denied = _unsplash_auth(headers)
    if denied:
        return denied
    state.unsplash_downloads.append(photo_id)
    return _json({"url": f"{base}/files/unsplash/{photo_id}-1920.png"})


# --- Files and routing ----------------------------------------------------------------------------

_FILE = re.compile(r"^/files/(?P<kind>[a-z-]+)/(?P<id>\d+)-(?P<width>\d+)\.(?P<ext>png|mp4)$")
_UNSPLASH_DOWNLOAD = re.compile(r"^/unsplash/photos/(?P<id>[^/]+)/download$")


def _file(match: re.Match) -> MockResponse:
    width = int(match["width"])
    if not 1 <= width <= 4000:
        return _error(404, "Not found")
    if match["ext"] == "mp4":
        # Not a real video: just unique bytes so stockgrab has something to save.
        body = f"stockgrab mock video {match['kind']} {match['id']} {width}px\n".encode("ascii")
        return MockResponse(200, body, "video/mp4")
    seed = _seed(match["kind"], match["id"], width)
    return MockResponse(200, make_png(*_image_size(width), seed), "image/png")


def respond(
    path: str,
    query: Mapping[str, str],
    headers: Mapping[str, str],
    base_url: str,
    state: Optional[MockState] = None,
) -> MockResponse:
    """Answer one GET request. `headers` keys must be lower case; `base_url` is where this server is reachable."""
    state = state if state is not None else MockState()
    base = base_url.rstrip("/")
    if path == "/pexels/v1/search":
        return _pexels_photos(base, query, headers)
    if path == "/pexels/videos/search":
        return _pexels_videos(base, query, headers)
    if path in ("/pixabay", "/pixabay/"):
        return _pixabay(base, query)
    if path == "/unsplash/search/photos":
        return _unsplash_search(base, query, headers)
    match = _UNSPLASH_DOWNLOAD.match(path)
    if match:
        return _unsplash_download(base, match["id"], headers, state)
    match = _FILE.match(path)
    if match:
        return _file(match)
    return _error(404, "Not found")


def respond_to_url(url: str, headers: Optional[Mapping[str, str]] = None, params=None,
                   state: Optional[MockState] = None) -> MockResponse:
    """`respond()` for a full URL (plus optional extra query parameters), as an HTTP client would send it."""
    parts = urlsplit(url)
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    query.update({k: str(v) for k, v in (params or {}).items()})
    lower_headers = {k.lower(): v for k, v in (headers or {}).items()}
    return respond(parts.path, query, lower_headers, f"{parts.scheme}://{parts.netloc}", state)


def redact(text: str) -> str:
    """Hide API keys sent in query strings before they reach the log."""
    return _SECRET_PARAMS.sub(lambda m: f"{m.group(1)}=***", text)


# --- Server ---------------------------------------------------------------------------------------


class _Handler(BaseHTTPRequestHandler):
    server_version = "stockgrab-mock-api"
    state = MockState()

    def do_GET(self):  # noqa: N802 (name required by BaseHTTPRequestHandler)
        host = self.headers.get("Host") or "%s:%d" % self.server.server_address[:2]
        response = respond_to_url(f"http://{host}{self.path}", dict(self.headers.items()), state=self.state)
        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(response.body)))
        self.end_headers()
        self.wfile.write(response.body)

    def log_message(self, format, *args):  # noqa: A002 (signature from BaseHTTPRequestHandler)
        sys.stderr.write(redact(f"{self.address_string()} - {format % args}") + "\n")


def setup_instructions(base_url: str) -> str:
    """The settings that point stockgrab at a mock API running at `base_url`."""
    pairs = [
        ("PEXELS_API_KEY", "mock"),
        ("PIXABAY_API_KEY", "mock"),
        ("UNSPLASH_ACCESS_KEY", "mock"),
        ("STOCKGRAB_PEXELS_API_URL", f"{base_url}/pexels"),
        ("STOCKGRAB_PIXABAY_API_URL", f"{base_url}/pixabay"),
        ("STOCKGRAB_UNSPLASH_API_URL", f"{base_url}/unsplash"),
    ]
    bash = "\n".join(f"  export {k}={v}" for k, v in pairs)
    powershell = "\n".join(f'  $env:{k} = "{v}"' for k, v in pairs)
    return (
        f"Mock API running at {base_url} (made-up data, no keys or network needed).\n"
        f"In another terminal, set these, then run stockgrab as usual:\n\n"
        f"bash / zsh:\n{bash}\n\nPowerShell:\n{powershell}\n\nPress Ctrl+C to stop."
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stockgrab-mock-api",
        description="Serve a local mock of the Pexels, Pixabay and Unsplash APIs with made-up data.",
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"address to listen on (default: {DEFAULT_HOST})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"port (default: {DEFAULT_PORT}; 0 = any)")
    args = parser.parse_args(argv)

    with ThreadingHTTPServer((args.host, args.port), _Handler) as server:
        host, port = server.server_address[:2]
        print(setup_instructions(f"http://{host}:{port}"), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
