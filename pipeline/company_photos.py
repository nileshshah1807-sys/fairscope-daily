"""Free-licence photos of the company for video backgrounds (Wikimedia Commons, credited in the description).

find(name)  -> [{"file", "url", "credit"}]: photos from the company's Wikipedia article, then a Commons search.
               Never raises: on any problem it returns what it has (the videos fall back to the market photos).
python company_photos.py fetch <content.json>  -> downloads content["photos"] into video/public/, drops failures.
"""
import json
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "FairScopeDaily/1.0 (stock explainer videos)"}
FREE = re.compile(r"^(CC0|CC BY(-SA)? [0-9.]+|Public domain)", re.I)  # licences that allow reuse with a credit
BAD = re.compile(r"logo|map|flag|icon|symbol|chart|graph|signature|diagram|sites|locations|\.svg", re.I)
SUFFIX = re.compile(r"\b(Ltd|Limited|Inc|Corp|Corporation|Co|plc|Platforms|Holdings|Shipbuilders|Company|The)\b\.?", re.I)


def _get(url, tries=2):
    for i in range(tries):
        try:
            time.sleep(1)  # Wikimedia rate-limits fast clients
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(10)


def _api(host, **p):
    p["format"] = "json"
    return json.loads(_get(f"https://{host}/w/api.php?" + urllib.parse.urlencode(p)))


def _free_photos(d):
    out = []
    for pg in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        if "imageinfo" not in pg or BAD.search(pg["title"]):
            continue
        ii = pg["imageinfo"][0]
        m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "")
        if FREE.match(lic) and ii["width"] >= 900 and ii["height"] >= 1000 and ii["width"] >= ii["height"] * 0.9:  # landscape-ish, sharp enough
            artist = re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()[:60] or "unknown"
            out.append({"title": pg["title"], "url": ii["thumburl"],
                        "credit": f"{pg['title'][5:]} - {artist} - {lic} - {ii['descriptionurl']}"})
    return out


def find(name, n=7):
    q = re.sub(r"\s+", " ", SUFFIX.sub("", name)).strip(" .,&")
    out = []
    try:
        for hit in _api("en.wikipedia.org", action="query", list="search", srsearch=f"{name} company", srlimit=3)["query"]["search"]:
            if q.lower() not in hit["title"].lower():  # wrong article (e.g. "PI Industries" -> a Raspberry Pi page)
                continue
            pages = _api("en.wikipedia.org", action="query", prop="images", titles=hit["title"], imlimit=50)["query"]["pages"]
            imgs = [i["title"] for p in pages.values() for i in p.get("images", []) if re.search(r"\.(jpe?g|png)$", i["title"], re.I)][:40]
            if imgs:
                out += _free_photos(_api("commons.wikimedia.org", action="query", titles="|".join(imgs), prop="imageinfo",
                                         iiprop="url|size|extmetadata", iiurlwidth=3840))
            break
        if len(q) >= 6 and len(out) < n:  # short names (Meta, CRH) match unrelated files
            d = _api("commons.wikimedia.org", action="query", generator="search", gsrnamespace=6, gsrlimit=30,
                     gsrsearch=f'"{q}" filetype:bitmap', prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=3840)
            seen = {p["title"] for p in out}
            out += [p for p in _free_photos(d) if (" " in q or q.lower() in p["title"].lower()) and p["title"] not in seen]  # one-word names must be in the file name
    except Exception as e:
        print(f"company photos: {e}", file=sys.stderr)
    out = out[:n]
    for i, p in enumerate(out):
        p["file"] = f"company/p{i + 1}{Path(urllib.parse.urlparse(p['url']).path).suffix.lower()}"
        del p["title"]
    return out


def fetch(content_path):
    path = Path(content_path)
    c = json.loads(path.read_text(encoding="utf-8"))
    folder = ROOT / "video" / "public" / "company"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    kept = []
    for p in c.get("photos", []):
        try:
            (ROOT / "video" / "public" / p["file"]).write_bytes(_get(p["url"], tries=3))
            kept.append(p)
        except Exception as e:
            print(f"photo skipped ({e}): {p['url']}", file=sys.stderr)
    c["photos"] = kept
    path.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"company photos: {len(kept)}")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    else:
        for p in find(" ".join(sys.argv[1:])):
            print(p["file"], "|", p["credit"])
