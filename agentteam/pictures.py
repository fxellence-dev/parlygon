"""Photos and a map for a finished report. A model only names the things; code looks them up and checks them.

Everything is stored with the run, so reading a report later contacts nobody.
"""

import html
import json
import math
import re
import statistics
from pathlib import Path

from . import research
from .gateway import SECRET

MAX_PICTURES = 6
NEAR = 1.5  # degrees, about 150 km
COLUMNS, ROWS, TILE = 3, 2, 256  # the size of the map in tiles
PHOTO_HOSTS = re.compile(r"https://(?:upload|thumb)\.wikimedia\.org/")
NO_PHOTO = re.compile(r"map|karte|locat|logo|flag|coat|diagram|basin|river", re.IGNORECASE)
KINDS = {b"\xff\xd8\xff": ".jpg", b"\x89PNG": ".png"}


def mentions(text: str, name: str) -> bool:
    """Whether a line has all words of a name, in any order: 'Tower of Belém' is the Belém Tower."""
    words = [w for w in re.findall(r"\w+", name.lower()) if len(w) > 2]
    return bool(words) and any(all(w in line for w in words) for line in text.lower().splitlines())


def chosen(answer: str, report: str) -> dict[str, str]:
    """Article title -> name in the report. Only what the report mentions, so nothing else leaves this computer."""
    out = {}
    for line in answer.splitlines():
        name, _, title = (part.strip(" *`-[]") for part in line.partition("|"))
        if (mentions(report, name) or any(mentions(report, w) for w in re.findall(r"\w{4,}", title))) and 2 < len(title) <= 80 and not (SECRET.search(title) or research.PERSONAL.search(title)):
            out.setdefault(title, name)
    return dict(list(out.items())[:8])


def look_up(titles: list[str]) -> dict[str, dict]:
    """What Wikipedia has for each title: the name of its photo and where it is."""
    asked = "|".join(titles)
    found = research.wiki("en.wikipedia.org", prop="pageimages|coordinates", piprop="name", pilimit=20, colimit=20, redirects=1, titles=asked)
    renamed = {r["from"]: r["to"] for part in ("normalized", "redirects") for r in found.get(part, [])}
    pages = {p["title"]: p for p in found["pages"].values() if "missing" not in p}
    out = {}
    for title in titles:
        now = title
        for _ in range(2):
            now = renamed.get(now, now)
        if now in pages:
            at = (pages[now].get("coordinates") or [{}])[0]
            out[title] = {"title": now, "file": pages[now].get("pageimage", ""), "lat": at.get("lat"), "lon": at.get("lon")}
    return out


def photos(files: list[str]) -> dict[str, dict]:
    """Only photos on Wikimedia Commons: those are free to use if the author is named."""
    files = [f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png")) and not NO_PHOTO.search(f)]
    if not files:
        return {}
    found = research.wiki("commons.wikimedia.org", prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=960,
                          iiextmetadatafilter="Artist|LicenseShortName", titles="|".join(f"File:{f}" for f in files))  # fmt: skip
    out = {}
    for page in found["pages"].values():
        for info in page.get("imageinfo", [])[:1]:
            about = {k: " ".join(html.unescape(re.sub(r"<[^>]+>", " ", v["value"])).split()) for k, v in info.get("extmetadata", {}).items()}
            if PHOTO_HOSTS.match(info["thumburl"]) and about.get("LicenseShortName"):
                credit = f"{about.get('Artist') or 'Unknown author'}, {about['LicenseShortName']}"[:140]
                out[page["title"].removeprefix("File:")] = {"from": info["thumburl"], "credit": credit, "source": info["descriptionurl"]}
    return out


def same_area(places: list[dict]) -> list[dict]:
    """If most places lie together, one far away is a namesake, such as Belém in Brazil."""
    if len(places) < 3:
        return places
    lat, lon = (statistics.median(p[k] for p in places) for k in ("lat", "lon"))
    near = [p for p in places if abs(p["lat"] - lat) < NEAR and abs(p["lon"] - lon) < NEAR]
    return near if len(near) >= 0.6 * len(places) else places


def layout(places: list[dict]) -> dict | None:
    """Which map tiles to show, and where the pins go, in percent of the map."""

    def tile(p, zoom):
        rad = math.radians(p["lat"])
        return (p["lon"] + 180) / 360 * 2**zoom, (1 - math.asinh(math.tan(rad)) / math.pi) / 2 * 2**zoom

    if len(places) < 2 or any(abs(p["lat"]) > 80 for p in places):
        return None
    for zoom in range(15, 0, -1):
        xs, ys = zip(*(tile(p, zoom) for p in places), strict=True)
        if max(xs) - min(xs) <= COLUMNS * 0.8 and max(ys) - min(ys) <= ROWS * 0.72:
            break
    else:
        return None
    left, top = (max(xs) + min(xs) - COLUMNS) / 2, (max(ys) + min(ys) - ROWS) / 2
    percent = lambda x, y: {"x": round((x - left) / COLUMNS * 100, 2), "y": round((y - top) / ROWS * 100, 2)}
    tiles = [{"zoom": zoom, "column": x % 2**zoom, "row": y, **percent(x, y)} for x in range(math.floor(left), math.ceil(left + COLUMNS))
             for y in range(math.floor(top), math.ceil(top + ROWS)) if 0 <= y < 2**zoom]  # fmt: skip
    return {"tiles": tiles, "pins": [{"name": p["name"], **percent(x, y)} for p, x, y in zip(places, xs, ys, strict=True)]}


def collect(answer: str, report: str, folder: Path) -> dict:
    """Downloads what the model chose. Writes pictures.json last, so half a download is never shown."""
    names = chosen(answer, report)
    if not names:
        return {}
    items = []
    for asked, found in look_up(list(names)).items():
        if name := next((n for n in (names[asked], found["title"]) if mentions(report, n)), ""):
            items.append({"name": name, **found})
    placed = [i for i in items if i["lat"] is not None]
    kept = same_area(placed)
    items = [i for i in items if i not in placed or i in kept]
    known = photos([i["file"] for i in items if i["file"]])
    folder.mkdir(exist_ok=True)
    pictures = []
    for item in items:
        photo = known.get(item["file"].replace("_", " "))
        if photo and len(pictures) < MAX_PICTURES:
            try:
                data = research.fetch(photo["from"], raw=True)
            except (OSError, ValueError):
                continue  # one photo less
            if kind := next((k for start, k in KINDS.items() if data.startswith(start)), ""):
                file = f"photo{len(pictures)}{kind}"
                (folder / file).write_bytes(data)
                pictures.append({"name": item["name"], "title": item["title"], "file": file, "credit": photo["credit"], "source": photo["source"]})
    plan = layout(kept)
    try:
        for n, t in enumerate(plan["tiles"] if plan else []):
            data = research.fetch(f"https://tile.openstreetmap.org/{t['zoom']}/{t['column']}/{t['row']}.png", raw=True)
            t["file"] = f"map{n}.png"
            (folder / t["file"]).write_bytes(data)
    except (OSError, ValueError):
        plan = None  # a map with holes is worse than none
    found = {"pictures": pictures, "map": plan}
    (folder / "pictures.json").write_text(json.dumps(found))
    return found
