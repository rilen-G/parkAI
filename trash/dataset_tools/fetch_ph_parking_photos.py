"""Download an openly licensed Philippine parking-scene candidate set.

Images come from Wikimedia Commons categories. Category membership is only a
search hint; a human must review each image before annotation and training.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError, URLError
from collections import defaultdict
from pathlib import Path


API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "parkAI-school-dataset/1.0 (educational research; Wikimedia Commons source pages)"

# Each category contributes a candidate tag. Subcategories are followed so the
# collection includes city/province-specific material as Commons evolves.
CATEGORY_POOLS = {
    "no_parking_sign": [
        "Category:No parking signs in the Philippines",
        "Category:Roadside parking in the Philippines",
    ],
    "on_sidewalk": [
        "Category:Sidewalks in the Philippines",
        "Category:Roadside parking in the Philippines",
    ],
    "beside_pedestrian_lane": [
        "Category:Pedestrian crossings in the Philippines",
        "Category:Zebra crossings in the Philippines",
    ],
    "normal_parking_negative": [
        "Category:Parked automobiles in the Philippines",
        "Category:Car parks in the Philippines",
        "Category:Parking in the Philippines",
    ],
}


def api_get(params: dict[str, str | int]) -> dict:
    query = urllib.parse.urlencode({"format": "json", "formatversion": 2, **params})
    request = urllib.request.Request(f"{API}?{query}", headers={"User-Agent": USER_AGENT})
    for attempt in range(6):
        try:
            # Wikimedia asks automated clients to avoid rapid-fire requests.
            time.sleep(0.35)
            with urllib.request.urlopen(request, timeout=45) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code != 429 or attempt == 5:
                raise
            retry_after = exc.headers.get("Retry-After")
            time.sleep(float(retry_after) if retry_after else 2 ** (attempt + 1))
        except URLError:
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("Wikimedia request retry loop exhausted")


def category_files(category: str, depth: int, seen: set[str]) -> set[str]:
    if category in seen:
        return set()
    seen.add(category)
    files: set[str] = set()
    continuation: dict[str, str] = {}
    while True:
        data = api_get(
            {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": category,
                "cmnamespace": "6|14",
                "cmtype": "file|subcat",
                "cmlimit": 500,
                **continuation,
            }
        )
        for member in data.get("query", {}).get("categorymembers", []):
            title = member["title"]
            if member["ns"] == 6:
                files.add(title)
            elif depth > 0:
                files.update(category_files(title, depth - 1, seen))
        if "continue" not in data:
            break
        continuation = {k: v for k, v in data["continue"].items() if k != "continue"}
    return files


def chunks(items: list[str], size: int = 50):
    for index in range(0, len(items), size):
        yield items[index : index + size]


def image_details(titles: list[str]):
    for batch in chunks(titles):
        data = api_get(
            {
                "action": "query",
                "prop": "imageinfo",
                "titles": "|".join(batch),
                "iiprop": "url|size|mime|sha1|extmetadata",
                "iiurlwidth": 1600,
            }
        )
        pages = {page.get("title"): page for page in data.get("query", {}).get("pages", [])}
        # The API may return pages in an arbitrary order. Restore the balanced
        # pool order selected by main().
        for title in batch:
            page = pages.get(title)
            if not page:
                continue
            info = (page.get("imageinfo") or [None])[0]
            if info:
                yield page, info


def metadata_value(info: dict, key: str) -> str:
    value = info.get("extmetadata", {}).get(key, {}).get("value", "")
    return re.sub(r"<[^>]+>", "", value).replace("\n", " ").strip()


def safe_name(title: str, page_id: int, mime: str) -> str:
    stem = title.removeprefix("File:").rsplit(".", 1)[0]
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-.")[:90] or "image"
    extension = ".png" if mime == "image/png" else ".jpg"
    return f"commons-{page_id}-{stem}{extension}"


def download(url: str, destination: Path) -> None:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": "https://commons.wikimedia.org/",
        },
    )
    with urllib.request.urlopen(request, timeout=90) as response, destination.open("wb") as output:
        output.write(response.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("datasets/parking_violations_ph"))
    parser.add_argument("--depth", type=int, default=1, help="Commons subcategory depth")
    parser.add_argument("--max-images", type=int, default=200)
    parser.add_argument("--delay", type=float, default=3.0, help="Delay before each media download")
    args = parser.parse_args()

    images_dir = args.output / "raw" / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    title_tags: dict[str, set[str]] = defaultdict(set)
    title_categories: dict[str, set[str]] = defaultdict(set)

    for tag, categories in CATEGORY_POOLS.items():
        for category in categories:
            print(f"Discovering {category} ...")
            for title in category_files(category, args.depth, set()):
                title_tags[title].add(tag)
                title_categories[title].add(category)

    # Interleave pools so a size-limited download is not dominated by whichever
    # filenames happen to sort first alphabetically.
    selected_titles: list[str] = []
    selected_set: set[str] = set()
    titles_by_tag = {
        tag: sorted(title for title, tags in title_tags.items() if tag in tags)
        for tag in CATEGORY_POOLS
    }
    position = 0
    while len(selected_titles) < len(title_tags):
        added = False
        for tag in CATEGORY_POOLS:
            pool = titles_by_tag[tag]
            if position < len(pool):
                title = pool[position]
                if title not in selected_set:
                    selected_titles.append(title)
                    selected_set.add(title)
                added = True
        if not added:
            break
        position += 1

    rows = []
    accepted = 0
    for page, info in image_details(selected_titles):
        if accepted >= args.max_images:
            break
        mime = info.get("mime", "")
        if mime not in {"image/jpeg", "image/png"}:
            continue
        title = page["title"]
        filename = safe_name(title, page["pageid"], mime)
        destination = images_dir / filename
        download_url = info.get("thumburl") or info["url"]
        status = "existing"
        if not destination.exists():
            try:
                time.sleep(args.delay)
                download(download_url, destination)
                status = "downloaded"
            except Exception as exc:
                print(f"Skipping {title}: {exc}")
                continue
        accepted += 1
        rows.append(
            {
                "local_file": destination.relative_to(args.output).as_posix(),
                "candidate_tags": ";".join(sorted(title_tags[title])),
                "source_categories": ";".join(sorted(title_categories[title])),
                "commons_title": title,
                "creator": metadata_value(info, "Artist"),
                "license": metadata_value(info, "LicenseShortName"),
                "license_url": metadata_value(info, "LicenseUrl"),
                "source_page": info.get("descriptionurl", ""),
                "original_url": info.get("url", ""),
                "width": info.get("width", ""),
                "height": info.get("height", ""),
                "sha1": info.get("sha1", ""),
                "download_status": status,
                "review_status": "unreviewed",
                "review_notes": "",
            }
        )
        print(f"[{accepted}/{args.max_images}] {filename}")

    manifest = args.output / "sources.csv"
    with manifest.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]) if rows else ["local_file"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} images and {manifest}")


if __name__ == "__main__":
    main()
