# stockgrab

[日本語](README.ja.md)

Collect free stock images and videos from **Pexels**, **Pixabay** and **Unsplash** with one command.

```console
$ stockgrab "mountain lake" cat
== mountain lake
pexels: saved 10 new image(s) for 'mountain lake'
pexels: saved 5 new video(s) for 'mountain lake'
pixabay: saved 10 new image(s) for 'mountain lake'
unsplash: saved 10 new image(s) for 'mountain lake'
...
```

- Searches every service you have an API key for; services without a key are skipped.
- Skips files you already have, both by URL and by content hash (SHA-256), so you can re-run safely.
- Records the photographer, their profile and the original page for every file in `metadata.json`, so you can credit them.
- Works on Windows, macOS and Linux, Python 3.10+.

## Install

With [uv](https://docs.astral.sh/uv/):

```console
uv tool install git+https://github.com/mitsuhikohara/stockgrab
```

Or from a clone:

```console
git clone https://github.com/mitsuhikohara/stockgrab
cd stockgrab
uv sync
uv run stockgrab --help
```

## API keys

Get free keys from the services you want to use:

| Service  | Where to get a key | Variable |
|----------|--------------------|----------|
| Pexels   | https://www.pexels.com/api/ | `PEXELS_API_KEY` |
| Pixabay  | https://pixabay.com/api/docs/ | `PIXABAY_API_KEY` |
| Unsplash | https://unsplash.com/developers (Access Key) | `UNSPLASH_ACCESS_KEY` |

Set them as environment variables, or copy [.env.example](.env.example) to `.env` in the folder where you run `stockgrab`.
Never commit your `.env`.

## Try it without an account (mock API)

stockgrab comes with a local mock of the three APIs that serves made-up data, so you can try it,
or work on it, without accounts, API keys or network access.

```console
uv run stockgrab-mock-api
```

It prints the settings to use (dummy keys and `STOCKGRAB_*_API_URL` pointing at the mock).
Set them in another terminal and run `stockgrab` as usual. In bash:

```console
export PEXELS_API_KEY=mock PIXABAY_API_KEY=mock UNSPLASH_ACCESS_KEY=mock
export STOCKGRAB_PEXELS_API_URL=http://127.0.0.1:8765/pexels
export STOCKGRAB_PIXABAY_API_URL=http://127.0.0.1:8765/pixabay
export STOCKGRAB_UNSPLASH_API_URL=http://127.0.0.1:8765/unsplash
stockgrab "mountain lake"
```

- Credits name made-up creators ("Sample Creator 01", ...) and pages on the mock server.
- Each keyword returns the same results every time, so a second run shows the duplicate skipping.
- Images are generated PNGs. Videos are small placeholder files, not playable videos.
- `--port` changes the port (default 8765). Stop it with Ctrl+C.

Environment variables you set in the terminal take priority over a `.env` file.

## Usage

```console
stockgrab KEYWORD [KEYWORD ...] [options]
```

| Option | Description |
|--------|-------------|
| `--num-images N` | images per keyword and service (default 10, or `STOCKGRAB_NUM_IMAGES`) |
| `--num-videos N` | videos per keyword and service (default 5, or `STOCKGRAB_NUM_VIDEOS`). Videos come from Pexels only. |
| `-o, --output-dir DIR` | where to save (default `./media`) |
| `--list` | list downloaded files with their credits |
| `--summary` | show how many files you have per service |
| `--debug` | show debug logs |

| Environment variable | Description |
|----------------------|-------------|
| `STOCKGRAB_PEXELS_API_URL`, `STOCKGRAB_PIXABAY_API_URL`, `STOCKGRAB_UNSPLASH_API_URL` | use another API address instead of the real service, such as the [mock API](#try-it-without-an-account-mock-api) |

Files are saved like this:

```
media/
  images/<keyword>/pexels_image_20261215_101500_1.jpeg
  images/<keyword>/metadata.json
  videos/<keyword>/pexels_video_20261215_101502_1.mp4
  videos/<keyword>/metadata.json
```

Each `metadata.json` entry looks like:

```json
{
  "filename": "unsplash_image_20261215_101503_1.jpg",
  "url": "https://images.unsplash.com/photo-...",
  "source": "unsplash",
  "media_type": "image",
  "keyword": "cat",
  "page_url": "https://unsplash.com/photos/...",
  "photographer": "Jane Doe",
  "photographer_url": "https://unsplash.com/@janedoe",
  "hash": "…sha256…",
  "downloaded_at": "2026-12-15T10:15:03"
}
```

## Licenses and credits

The files you download are covered by each service's own license and API terms, not by this project's license.
Read them before you publish anything:
[Pexels](https://www.pexels.com/license/) ·
[Pixabay](https://pixabay.com/service/license-summary/) ·
[Unsplash](https://unsplash.com/license) and the [Unsplash API guidelines](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines).

stockgrab helps by saving the photographer and source page for every file, and by reporting each Unsplash download to Unsplash as its API guidelines require.

## Development

```console
uv sync
uv run pytest
```

Tests never call the real APIs; HTTP is replaced with a fake (`FakeHttp`), or with the mock API called in-process (`MockApiHttp`).
Code is under `src/stockgrab/`: `cli.py` (command line), `config.py` (environment variables),
`storage.py` (folders, `metadata.json`, duplicate checks), `collectors/` (one module per service)
and `mock_api.py` (the mock API).
To add a service, subclass `collectors.base.Collector`, set `default_base_url`, implement `search()`,
register it in `collectors/__init__.py`, and add its endpoints to `mock_api.py`.

Issues and pull requests are welcome.

## License

[MIT](LICENSE)
