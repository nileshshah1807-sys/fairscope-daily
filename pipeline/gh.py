"""Glue for the GitHub workflow.

    python pipeline/gh.py plan                 -> tasks=<json> for $GITHUB_OUTPUT (env: EVENT, COMMENT, BODY, ISSUE, MARKET, SYMBOL)
    python pipeline/gh.py body <id> <url>      -> review issue text for drafts/<id>/content.json
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IST = timezone(timedelta(hours=5, minutes=30))
MARKER = re.compile(r"<!-- draft: (\S+) market: (\S+)(?: lang: (\S+))? -->")
LANG_NAMES = {"gu": "ગુજરાતી", "hi": "हिंदी", "en": "English", "long": "English (long video)"}


def plan() -> list[dict]:
    env = os.environ.get
    if env("EVENT") != "issue_comment":
        today = datetime.now(IST).strftime("%Y-%m-%d")
        markets = ["india", "us"] if env("MARKET", "both") in ("", "both") else [env("MARKET")]
        stamp = "" if env("EVENT") == "schedule" else datetime.now(IST).strftime("-%H%M")  # manual runs don't clash with the daily one
        if env("EVENT") == "schedule":  # GitHub's late timed run: skip a market already made by hand today
            markets = [m for m in markets if not any((ROOT / "drafts").glob(f"{today}-{m}*"))]
        # lang "" = every language in config.json; each language becomes draft <id>-<lang>
        return [{"action": "new", "id": f"{today}-{m}{stamp}", "lang": "", "market": m, "symbol": env("SYMBOL", "") or "", "issue": ""} for m in markets]
    m = MARKER.search(env("BODY", ""))
    if not m:
        return []
    action = subprocess.run([sys.executable, str(ROOT / "pipeline" / "command.py"), "parse"], capture_output=True, text=True, check=True).stdout.strip()
    if action == "ok" and "scheduled" in env("LABELS", ""):  # already uploaded: never upload twice
        return []
    symbol = ""
    if action == "stock":
        action, symbol = "new", env("COMMENT", "").strip().split()[1].upper()
    draft, lang = m.group(1), m.group(3) or ""
    base = draft[: -len(lang) - 1] if lang else draft  # shortcut: drafts made before 4 Dec 2026 have no lang in the marker
    return [{"action": action, "id": base, "lang": lang, "market": m.group(2), "symbol": symbol, "issue": env("ISSUE", "")}]


def body(draft_id: str, url: str) -> str:
    c = json.loads((ROOT / "drafts" / draft_id / "content.json").read_text(encoding="utf-8"))
    n = c["numbers"]
    lang = "long" if c.get("format") == "long" else c["lang"]
    money = {r[0]: r[1] for r in c["scenes"]["verdict"]["rows"]}
    narration = "\n".join(f"{i + 1}. {line}" for i, line in enumerate(c["narration"]))
    flag = "" if n["confidence"] >= 55 else "\n> ⚠️ Low confidence valuation — check the numbers carefully.\n"
    return f"""## 🎬 {c['company']} ({c['symbol']}) — {'India' if c['market'] == 'india' else 'US'} video in {LANG_NAMES[lang]} for {c['date']}

**⬇️ [Download the video]({url})** (opens on GitHub; you need to be signed in)
{flag}
| | |
|---|---|
""" + "\n".join(f"| {k} | **{v}** |" for k, v in money.items()) + f"""

**YouTube title:** {c['youtube']['title']}

<details><summary>Narration (what the voice says)</summary>

{narration}
</details>

<details><summary>YouTube description and hashtags</summary>

```
{c['youtube']['description']}
```
</details>

### What to do — reply to this issue with one of these
| Reply | What happens |
|---|---|
| `ok` | Uploads to YouTube, goes public at the next 11:00 AM |
| `new` | Makes this video again with a different random stock (this language only) |
| `stock TCS` | Makes this video again for that stock (this language only) |
| `change OLD => NEW` | Replaces text everywhere (screen, voice, YouTube text). One per line, several lines allowed |
| `title New title here` | Changes the YouTube title |
| `theme sunny` | Changes the colours (sky, vibrant, sunny, money, liberty) |

A new version takes about 10–15 minutes; you'll get a reply here with the new download link.

<!-- draft: {draft_id} market: {c['market']} lang: {lang} -->
"""


if __name__ == "__main__":
    if sys.argv[1] == "test":
        os.environ.update(EVENT="issue_comment", COMMENT="ok", LABELS="video", ISSUE="3", BODY="x <!-- draft: 2026-12-05-india-hi market: india lang: hi -->")
        assert plan() == [{"action": "ok", "id": "2026-12-05-india", "lang": "hi", "market": "india", "symbol": "", "issue": "3"}]
        os.environ["BODY"] = "<!-- draft: 2026-12-04-us-1241 market: us -->"
        assert plan()[0]["id"] == "2026-12-04-us-1241" and plan()[0]["lang"] == ""
        print("ok")
    elif sys.argv[1] == "plan":
        print("tasks=" + json.dumps(plan()))
    else:
        print(body(sys.argv[2], sys.argv[3]))
