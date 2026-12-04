"""Find freely licensed Wikimedia Commons photos: find_photos.py <outdir> <query>... (saves candidates + cand.json)."""
import json, sys, time, re
from pathlib import Path
import requests
OK = re.compile(r"^(CC0|CC BY(-SA)? [0-9.]+|Public domain|PD.*)$", re.I)
S = requests.Session(); S.headers["User-Agent"] = "FairScopeVideoBot/1.0 (educational video credits)"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
found = json.loads((out / "cand.json").read_text(encoding="utf-8")) if (out / "cand.json").exists() else []
for q in sys.argv[2:]:
    r = S.get("https://commons.wikimedia.org/w/api.php", params=dict(action="query", format="json", generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6, gsrlimit=4,
              prop="imageinfo", iiprop="url|extmetadata|size", iiurlwidth=1400)).json()
    for p in sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        ii = p["imageinfo"][0]; m = ii["extmetadata"]; lic = m.get("LicenseShortName", {}).get("value", "")
        if not OK.match(lic) or ii["width"] < 1200: continue
        artist = re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "unknown")).strip()
        name = f"c{len(found):02d}.jpg"
        time.sleep(1.5)
        img = S.get(ii["thumburl"]); 
        if img.status_code != 200: continue
        (out / name).write_bytes(img.content)
        found.append(dict(file=name, query=q, title=p["title"][5:], artist=artist, license=lic, url=ii["descriptionurl"]))
        print(name, q, "|", p["title"][5:], "|", lic)
    (out / "cand.json").write_text(json.dumps(found, indent=1, ensure_ascii=False), encoding="utf-8")
