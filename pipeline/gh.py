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
MARKER = re.compile(r"<!-- draft: (\S+) market: (\S+) -->")


def plan() -> list[dict]:
    env = os.environ.get
    if env("EVENT") != "issue_comment":
        today = datetime.now(IST).strftime("%Y-%m-%d")
        markets = ["india", "us"] if env("MARKET", "both") in ("", "both") else [env("MARKET")]
        stamp = "" if env("EVENT") == "schedule" else datetime.now(IST).strftime("-%H%M")  # manual runs don't clash with the daily one
        return [{"action": "new", "id": f"{today}-{m}{stamp}", "market": m, "symbol": env("SYMBOL", "") or "", "issue": ""} for m in markets]
    m = MARKER.search(env("BODY", ""))
    if not m:
        return []
    action = subprocess.run([sys.executable, str(ROOT / "pipeline" / "command.py"), "parse"], capture_output=True, text=True, check=True).stdout.strip()
    if action == "ok" and "scheduled" in env("LABELS", ""):  # already uploaded: never upload twice
        return []
    symbol = ""
    if action == "stock":
        action, symbol = "new", env("COMMENT", "").strip().split()[1].upper()
    return [{"action": action, "id": m.group(1), "market": m.group(2), "symbol": symbol, "issue": env("ISSUE", "")}]


def body(draft_id: str, url: str) -> str:
    c = json.loads((ROOT / "drafts" / draft_id / "content.json").read_text(encoding="utf-8"))
    n = c["numbers"]
    money = {r[0]: r[1] for r in c["scenes"]["verdict"]["rows"]}
    narration = "\n".join(f"{i + 1}. {line}" for i, line in enumerate(c["narration"]))
    flag = "" if n["confidence"] >= 55 else "\n> ⚠️ Low confidence valuation — check the numbers carefully.\n"
    return f"""## 🎬 {c['company']} ({c['symbol']}) — {'India' if c['market'] == 'india' else 'US'} video for {c['date']}

**⬇️ [Download the video]({url})** (opens on GitHub; you need to be signed in)
{flag}
| | |
|---|---|
""" + "\n".join(f"| {k} | **{v}** |" for k, v in money.items()) + f"""

**YouTube title:** {c['youtube']['title']}

<details><summary>Narration (what the voice says)</summary>

{narration}
</details>

### What to do — reply to this issue with one of these
| Reply | What happens |
|---|---|
| `ok` | Uploads to YouTube, goes public at the next 11:00 AM |
| `new` | Makes this video again with a different random stock |
| `stock TCS` | Makes this video again for that stock |
| `change OLD => NEW` | Replaces text everywhere (screen, voice, YouTube text). One per line, several lines allowed |
| `title New title here` | Changes the YouTube title |
| `theme sunny` | Changes the colours (vibrant, sunny, money, liberty) |

A new version takes about 10–15 minutes; you'll get a reply here with the new download link.

<!-- draft: {draft_id} market: {c['market']} -->
"""


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        print("tasks=" + json.dumps(plan()))
    else:
        print(body(sys.argv[2], sys.argv[3]))
