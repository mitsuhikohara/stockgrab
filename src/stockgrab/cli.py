"""Command line interface: `stockgrab KEYWORD... [--list | --summary]`."""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional, Sequence

import requests

from stockgrab import __version__
from stockgrab.collectors import Collector, build_collectors
from stockgrab.config import Settings, load_settings
from stockgrab.storage import MediaStore, media_dir

MEDIA_TYPES = ("image", "video")


def build_parser(settings: Settings) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stockgrab",
        description="Collect free stock images and videos from Pexels, Pixabay and Unsplash.",
    )
    parser.add_argument("keywords", nargs="+", help="search keywords (one folder per keyword)")
    parser.add_argument(
        "--num-images", type=int, default=settings.num_images,
        help=f"images per keyword and service (default: {settings.num_images})",
    )
    parser.add_argument(
        "--num-videos", type=int, default=settings.num_videos,
        help=f"videos per keyword and service (default: {settings.num_videos})",
    )
    parser.add_argument(
        "-o", "--output-dir", type=Path, default=Path("media"),
        help="where images/ and videos/ are created (default: ./media)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="list downloaded files with credits")
    mode.add_argument("--summary", action="store_true", help="show counts per source")
    parser.add_argument("--debug", action="store_true", help="show debug logs")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def collect_all(
    keywords: Sequence[str], collectors: Sequence[Collector], output_dir: Path, num_images: int, num_videos: int
) -> int:
    """Download for every keyword with every collector. Returns the number of new files."""
    limits = {"image": num_images, "video": num_videos}
    total = 0
    for keyword in keywords:
        print(f"\n== {keyword}")
        stores = {t: MediaStore(media_dir(output_dir, t, keyword)) for t in MEDIA_TYPES}
        for collector in collectors:
            total += len(collector.collect(keyword, limits[collector.media_type], stores[collector.media_type]))
    print(f"\nDone: {total} new file(s) in {output_dir}")
    return total


def list_media(keywords: Sequence[str], output_dir: Path) -> None:
    for keyword in keywords:
        print(f"\n== {keyword}")
        for media_type in MEDIA_TYPES:
            store = MediaStore(media_dir(output_dir, media_type, keyword))
            print(f"{media_type}s ({len(store.entries)}):")
            for e in store.entries:
                credit = f" by {e['photographer']}" if e.get("photographer") else ""
                print(f"  {e['filename']}  [{e.get('source', '?')}{credit}]  {e.get('page_url', '')}".rstrip())


def show_summary(keywords: Sequence[str], output_dir: Path) -> None:
    for keyword in keywords:
        print(f"\n== {keyword}")
        for media_type in MEDIA_TYPES:
            summary = MediaStore(media_dir(output_dir, media_type, keyword)).summary()
            detail = ", ".join(f"{k}: {v}" for k, v in sorted(summary["by_source"].items()))
            print(f"{media_type}s: {summary['total']}" + (f" ({detail})" if detail else ""))


def main(argv: Optional[Sequence[str]] = None, settings: Optional[Settings] = None,
         http: Optional[requests.Session] = None) -> int:
    try:
        settings = settings or load_settings()
    except ValueError as exc:
        print(f"stockgrab: {exc}", file=sys.stderr)
        return 2
    args = build_parser(settings).parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(message)s")

    if args.list:
        list_media(args.keywords, args.output_dir)
        return 0
    if args.summary:
        show_summary(args.keywords, args.output_dir)
        return 0

    if not settings.has_any_key:
        print(
            "stockgrab: no API key found. Set PEXELS_API_KEY, PIXABAY_API_KEY or UNSPLASH_ACCESS_KEY\n"
            "  (in the environment or in a .env file; see .env.example).",
            file=sys.stderr,
        )
        return 1
    collect_all(args.keywords, build_collectors(settings, http), args.output_dir, args.num_images, args.num_videos)
    return 0


if __name__ == "__main__":
    sys.exit(main())
