"""Read a review comment (env COMMENT) and, for edits, apply it to a draft's content.json.

    python pipeline/command.py parse            -> prints the action: ok | new | stock | edit | help
    python pipeline/command.py apply <content>  -> applies change/title/theme lines, prints what changed

Comment words (first word of a line, any case):
    ok                     schedule this video on YouTube at the next 11:00 AM
    new                    make the video again with a different random stock
    stock SYMBOL           make the video again for this stock
    change OLD => NEW      replace text everywhere (on screen, narration, YouTube text)
    title NEW TITLE        change the YouTube title
    theme NAME             change the colours (sky, vibrant, sunny, money, liberty)
"""
import json
import os
import sys
from pathlib import Path

THEMES = {"sky", "vibrant", "sunny", "money", "liberty"}


def lines() -> list[tuple[str, str]]:
    out = []
    for raw in os.environ.get("COMMENT", "").splitlines():
        word, _, rest = raw.strip().partition(" ")
        if word:
            out.append((word.lower().strip(":"), rest.strip()))
    return out


def parse() -> str:
    cmds = lines()
    if not cmds:
        return "help"
    word, rest = cmds[0]
    if word in ("ok", "okay", "approve", "approved", "yes"):
        return "ok"
    if word == "new":
        return "new"
    if word == "stock" and rest:
        return "stock"
    if any(w in ("change", "title", "theme") for w, _ in cmds):
        return "edit"
    return "help"


def replace_all(node, old: str, new: str):
    """Returns (node with old->new in every string, number of replacements)."""
    if isinstance(node, str):
        return node.replace(old, new), node.count(old)
    if isinstance(node, list):
        pairs = [replace_all(x, old, new) for x in node]
        return [p[0] for p in pairs], sum(p[1] for p in pairs)
    if isinstance(node, dict):
        out, n = {}, 0
        for k, v in node.items():
            if k in ("voice", "market", "lang", "digits", "locale", "theme"):  # settings, not text
                out[k] = v
                continue
            out[k], c = replace_all(v, old, new)
            n += c
        return out, n
    return node, 0


def apply(path: str) -> str:
    p = Path(path)
    content = json.loads(p.read_text(encoding="utf-8"))
    report = []
    for word, rest in lines():
        if word == "change" and "=>" in rest:
            old, new = (s.strip() for s in rest.split("=>", 1))
            content, n = replace_all(content, old, new)
            report.append(f"changed “{old}” → “{new}” ({n} places)" if n else f"could not find “{old}” — nothing changed")
        elif word == "title" and rest:
            content["youtube"]["title"] = rest[:100]
            report.append(f"YouTube title → “{rest[:100]}”")
        elif word == "theme":
            if rest.lower() in THEMES:
                content["theme"] = rest.lower()
                report.append(f"colours → {rest.lower()}")
            else:
                report.append(f"unknown theme “{rest}” (use one of: {', '.join(sorted(THEMES))})")
    p.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    return "\n".join(f"- {r}" for r in report) or "- nothing to change"


if __name__ == "__main__":
    if sys.argv[1] == "test":
        c, n = replace_all({"a": "₹293 x", "voice": "₹293", "b": ["₹293"]}, "₹293", "₹300")
        assert n == 2 and c["voice"] == "₹293" and c["b"] == ["₹300"]
        os.environ["COMMENT"] = "Change: foo => bar\ntitle X"
        assert parse() == "edit"
        os.environ["COMMENT"] = "OK"
        assert parse() == "ok"
        print("ok")
    elif sys.argv[1] == "parse":
        print(parse())
    else:
        print(apply(sys.argv[2]))
