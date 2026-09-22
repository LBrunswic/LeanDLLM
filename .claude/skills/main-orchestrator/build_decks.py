#!/usr/bin/env python3
"""Build the orchestrator's two HTML documents from their markdown sources.

    python .claude/skills/main-orchestrator/build_decks.py

  doc/orchestrator-deck.md      -> doc/orchestrator-deck.html      (the week-ahead Gantt is inlined
                                    where the markdown says <!--GANTT-->)
  doc/experiments-overview.md   -> doc/experiments-overview.html   (one card per `## ` section)

Both are single self-contained files — no external assets — in the dark theme of `doc/p17-deck.html`.
Every `## ` section becomes a slide card. On a slide, a paragraph that opens with a bold label
(`**Question.**`, `**Result.**` …) renders as a labelled row, so the experiment template reads as a
table of parts rather than a wall of prose. Needs `pandoc` (present on node1).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
LABELS = ("Question", "What is varied", "Pre-registered metric", "Result", "What it adds", "Status")

CSS = """<style>
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:#0d1117;color:#e6edf3;
 font:15px/1.55 system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
#deck{max-width:1280px;margin:0 auto;padding:16px}
header.top{padding:8px 4px 2px}
h1{font-size:28px;line-height:1.25;margin:4px 0 10px;color:#fff;letter-spacing:-.3px}
section.level2{background:#161b22;border:1px solid #30363d;border-radius:10px;margin:0 0 18px;padding:26px 34px 24px}
h2{font-size:21px;line-height:1.3;margin:0 0 14px;color:#fff;border-bottom:2px solid #30363d;padding-bottom:8px}
h3{font-size:16px;margin:18px 0 8px;color:#7ee787}
p{margin:0 0 10px} ul,ol{margin:0 0 12px;padding-left:22px} li{margin:0 0 5px}
code{background:#21262d;border:1px solid #30363d;border-radius:4px;padding:.05em .32em;
 font:12.5px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:#ffa657}
strong{color:#fff;font-weight:650} em{color:#c9d1d9} a{color:#58a6ff}
blockquote{margin:12px 0;padding:10px 16px;background:#1c2128;border-left:4px solid #d29922;border-radius:0 7px 7px 0;color:#c9d1d9}
blockquote p{margin:0}
table{border-collapse:collapse;width:100%;margin:10px 0 14px;font-size:13.2px}
th,td{border:1px solid #30363d;padding:6px 10px;text-align:left;vertical-align:top}
th{background:#21262d;color:#fff;font-weight:650} tbody tr:nth-child(even){background:#1b2129}
td code{white-space:normal}
hr{display:none}
p.part{display:grid;grid-template-columns:190px 1fr;gap:14px;margin:0;padding:8px 0;border-top:1px solid #262c36}
p.part:first-of-type{border-top:none}
p.part > .k{color:#8b949e;font-size:12px;font-weight:650;text-transform:uppercase;letter-spacing:.06em;padding-top:2px}
p.part.result{background:#0f2417;margin:4px -12px;padding:10px 12px;border-radius:7px;border-top:none}
p.part.result > .k{color:#7ee787}
p.part.status > span:last-child{color:#d2a8ff;font-weight:600}
nav.toc{columns:3;font-size:13px;margin:8px 0 0} nav.toc a{color:#9ecbff;text-decoration:none}
.gantt-wrap{margin:6px -10px 4px}
</style>"""


def _pandoc(md: str) -> str:
    out = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--section-divs", "--wrap=none"],
                         input=md, capture_output=True, text=True, check=True)
    return out.stdout


def _label_rows(html: str) -> str:
    """`<p><strong>Question.</strong> text</p>` -> a labelled grid row."""
    def row(m: re.Match) -> str:
        label, body = m.group(1), m.group(2)
        cls = "part" + (" result" if label == "Result" else "") + (" status" if label == "Status" else "")
        return f'<p class="{cls}"><span class="k">{label}</span><span>{body.strip()}</span></p>'
    pat = r"<p><strong>(" + "|".join(re.escape(x) for x in LABELS) + r")\.</strong>(.*?)</p>"
    return re.sub(pat, row, html, flags=re.S)


def _split_labels(md: str) -> str:
    """Give every `**Label.**` line its own paragraph so pandoc does not merge the parts."""
    pat = r"\n(\*\*(?:" + "|".join(re.escape(x) for x in LABELS) + r")\.\*\*)"
    return re.sub(pat, r"\n\n\1", md)


def build(src: Path, dst: Path, title: str, *, gantt: str = "", toc: bool = False) -> None:
    md = src.read_text("utf-8")
    body = _label_rows(_pandoc(_split_labels(md)))
    if gantt:
        body = body.replace("<!--GANTT-->", f'<div class="gantt-wrap">{gantt}</div>')
    if toc:
        items = re.findall(r'<section id="([^"]+)"\s+class="level2">\s*<h2>(.*?)</h2>', body)
        nav = '<nav class="toc">' + "".join(f'<div><a href="#{i}">{re.sub("<[^>]+>", "", h)}</a></div>'
                                            for i, h in items) + "</nav>"
        body = body.replace("</h1>", "</h1>" + nav, 1)
    page = (f'<!doctype html><html lang="en" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{title}</title>{CSS}</head>'
            f'<body><div id="deck">{body}</div></body></html>')
    dst.write_text(page, "utf-8")
    print(f"wrote {dst.relative_to(REPO)} ({len(page) // 1024} KB)")


def main() -> int:
    frag = REPO / "doc" / ".fleet-schedule.fragment.html"
    subprocess.run([sys.executable, str(HERE / "gantt.py"), "--fragment", str(frag)], check=True)
    build(REPO / "doc" / "orchestrator-deck.md", REPO / "doc" / "orchestrator-deck.html",
          "SCMD orchestrator deck", gantt=frag.read_text("utf-8"))
    build(REPO / "doc" / "experiments-overview.md", REPO / "doc" / "experiments-overview.html",
          "SCMD — every experiment to date", toc=True)
    frag.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
