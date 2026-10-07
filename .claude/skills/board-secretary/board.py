#!/usr/bin/env python3
"""Board secretary — the precedent ledger, the docket, and the board deck.

    board.py check   [--strict]            invariants of plan/DECISIONS.md
    board.py precedent <terms> ...         has this already been decided?
    board.py harvest  [--json] [--since D] decision-shaped lines in the tree: open items, and
                                           rulings that are not in the ledger yet
    board.py deck <path/to/deck.md>        render + check a board deck (max 2 slides)
    board.py deck --scaffold BD-0NN        write the deck template for a docket row

Stdlib only. Nothing here decides anything, moves a threshold, or emits a report: it reads the
ledger and the tree and tells you what is already settled, so the maintainer is asked once.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
LEDGER = REPO / "plan" / "DECISIONS.md"
ID_RE = re.compile(r"^BD-(\d{3})$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STATES = ("standing", "narrowed", "superseded by", "withdrawn")
TESTS = ("objective", "spend", "foreclosure", "scope", "rule-change", "claim",
         "precedent-conflict")
SLIDE_PARTS = ("The ask", "Where this came from", "Terminology", "Example", "Options",
               "Recommendation", "Not claimed")

SCAN_DIRS = ("doc", "plan", "config", "configs", "spec", "reports", ".claude/skills")
SCAN_EXT = (".md", ".toml")
SKIP = ("references/pdf", "/.git/", "doc/decks/", "/build/")

RULING_RE = re.compile(
    r"\(maintainer,?\s*(\d{4}-\d{2}-\d{2})\)"
    r"|by the maintainer (?:on )?(\d{4}-\d{2}-\d{2})"
    r"|executive decision"
    r"|maintainer'?s (?:decision|call|choice|reading)"
    r"|\bRULED\b|\bruled\b|risk accepted|standing maintainer", re.I)
OPEN_RE = re.compile(
    r"(?:is|are|stays|remains) the maintainer'?s\b"
    r"|decision is owed|needs? a ruling|awaiting a ruling|\bunruled\b"
    r"|open (?:choice|question|decision)|deliberately does not take"
    r"|\*none yet\*|the maintainer must\b|for the maintainer to\b", re.I)
STOP = set("""the a an and or of to in is are was were be been it its this that these those with
for from on at by as not no than then but if so do does did has have had will would can could
one two also only every each any all both more most less same other another new old now here
there what which when where who whom how why about into over under after before while because
project session work rows row file files line lines number numbers figure figures thing things
decision decisions question questions maintainer board stage stages run runs card cards""".split())


# ───────────────────────────────── ledger ─────────────────────────────────

def read_ledger(path: Path = LEDGER) -> dict:
    """{section_number: {"title":…, "header":[…], "rows":[{"id":…, "cells":[…], "line":n}]}}"""
    if not path.exists():
        sys.exit(f"no ledger at {path} — create it before using this skill (see SKILL.md 1)")
    out, cur = {}, None
    for n, raw in enumerate(path.read_text().splitlines(), 1):
        m = re.match(r"^## (\d+)\.\s+(.*)$", raw)
        if m:
            cur = {"title": m.group(2).strip(), "header": [], "rows": [], "line": n}
            out[int(m.group(1))] = cur
            continue
        if cur is None or not raw.startswith("|"):
            continue
        cells = [c.strip() for c in raw.strip().strip("|").split("|")]
        if not cur["header"]:
            cur["header"] = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        cur["rows"].append({"id": cells[0], "cells": cells, "line": n})
    return out


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[A-Za-z_][\w.@-]{3,}", text.lower())
    return {w for w in words if w not in STOP}


def ledger_rows(led: dict) -> list[dict]:
    rows = []
    for num, sec in sorted(led.items()):
        for r in sec["rows"]:
            if ID_RE.match(r["id"]):
                rows.append({**r, "section": num, "section_title": sec["title"],
                             "header": sec["header"]})
    return rows


def cmd_check(args) -> int:
    led = read_ledger()
    errs, warns = [], []
    seen: dict[str, int] = {}

    for num, sec in sorted(led.items()):
        for r in sec["rows"]:
            rid, cells, ln = r["id"], r["cells"], r["line"]
            if rid == "—":                       # the empty-section placeholder
                continue
            if not ID_RE.match(rid):
                errs.append(f"{ln}: id {rid!r} is not BD-0NN")
                continue
            if rid in seen:
                errs.append(f"{ln}: {rid} already used at line {seen[rid]} — ids are never reused")
            seen[rid] = ln
            if len(cells) != len(sec["header"]):
                errs.append(f"{ln}: {rid} has {len(cells)} cells, section {num} header has "
                            f"{len(sec['header'])}")
                continue
            cell = dict(zip([h.lower() for h in sec["header"]], cells))
            blank = [k for k, v in cell.items() if not v or v in {"-", "—", "?", "tbd", "TBD"}]

            if num == 1:
                for k in ("date", "decision", "scope — what it binds",
                          "what it does not settle", "authority", "state"):
                    if k in blank:
                        errs.append(f"{ln}: {rid} has an empty {k!r} — rule 2/3")
                if not ISO_RE.match(cell.get("date", "")):
                    errs.append(f"{ln}: {rid} date {cell.get('date')!r} is not YYYY-MM-DD")
                if not any(cell.get("state", "").startswith(s) for s in STATES):
                    errs.append(f"{ln}: {rid} state {cell.get('state')!r} not in {STATES}")
                for anchor, why in _anchor_problems(cell.get("authority", "")):
                    (errs if why == "missing file" else warns).append(
                        f"{ln}: {rid} authority {anchor} — {why}")
            elif num == 2:
                if not any(t in cell.get("intent test", "") for t in TESTS):
                    errs.append(f"{ln}: {rid} intent test {cell.get('intent test')!r} names none "
                                f"of {TESTS} — board lane needs one (SKILL.md 2)")
                for k in ("question", "raised by", "options and their cost"):
                    if k in blank:
                        errs.append(f"{ln}: {rid} has an empty {k!r}")
                asked, deck = cell.get("asked on", ""), cell.get("deck", "")
                if asked and not deck:
                    errs.append(f"{ln}: {rid} was asked on {asked} with no deck — rule: a board "
                                f"item is presented, not mentioned")
                if deck:
                    for anchor, why in _anchor_problems(deck):
                        errs.append(f"{ln}: {rid} deck {anchor} — {why}")
            elif num == 3:
                for k in ("how it was settled", "precedent or principle used", "recorded at"):
                    if k in blank:
                        errs.append(f"{ln}: {rid} has an empty {k!r} — rule 5: a worker-settled "
                                    f"question is only settled if the reasoning is written down")
            elif num == 4:
                if "blocked on" in blank:
                    errs.append(f"{ln}: {rid} is on hold with nothing in 'blocked on'")

    ids = sorted(int(ID_RE.match(i).group(1)) for i in seen)
    for a, b in zip(ids, ids[1:]):
        if b != a + 1:
            warns.append(f"id gap: BD-{a:03d} then BD-{b:03d} — a deleted row is a rule-1 breach")

    for rid, ln in _dropped_ids(seen):
        errs.append(f"{rid} is in HEAD's ledger and not in this one — rows are kept, never "
                    f"deleted (rule 1){ln}")

    for e in errs:
        print(f"ERROR {e}")
    for w in warns:
        print(f"WARN  {w}")
    print(f"\n{len(seen)} rows · " + " · ".join(
        f"{led[n]['title'].split('—')[0].strip()} {len([r for r in led[n]['rows'] if ID_RE.match(r['id'])])}"
        for n in sorted(led)))
    return 1 if errs or (args.strict and warns) else 0


def _anchor_problems(cell: str) -> list[tuple[str, str]]:
    """Each anchor in an authority/deck cell, and what is wrong with it."""
    out = []
    if not cell:
        return out
    if cell.lower().startswith("off-repo"):
        if ":" not in cell:
            out.append((cell, "off-repo anchor names no source (rule 3)"))
        return out
    for anchor in re.findall(r"`([^`]+)`", cell):
        path_part = anchor.split(":")[0].split("#")[0].strip()
        if not re.search(r"\.\w{1,5}$", path_part) and not re.match(r"^[0-9a-f]{7,40}$", path_part):
            continue                                        # prose, a gate id, a stage id
        if re.match(r"^[0-9a-f]{7,40}$", path_part):
            continue                                        # a commit; cheap to check, not here
        p = REPO / path_part
        if not p.exists():
            out.append((anchor, "missing file"))
            continue
        m = re.match(r"^[^:]+:(\d+)$", anchor)
        if m and int(m.group(1)) > len(p.read_text(errors="replace").splitlines()):
            out.append((anchor, "line past end of file — the anchor has drifted"))
    return out


def _dropped_ids(seen: dict[str, int]) -> list[tuple[str, str]]:
    try:
        head = subprocess.run(["git", "-C", str(REPO), "show", "HEAD:plan/DECISIONS.md"],
                              capture_output=True, text=True)
    except OSError:
        return []
    if head.returncode:
        return []
    was = set(re.findall(r"^\|\s*(BD-\d{3})\s*\|", head.stdout, re.M))
    return [(rid, "") for rid in sorted(was - set(seen))]


# ──────────────────────────────── precedent ────────────────────────────────

def _scan_files(skip_skills: bool = False) -> list[Path]:
    """Files worth scanning, campaign records first: a doc/ or plan/ line is a candidate, a
    .claude/skills line is almost always this machinery describing itself."""
    out = []
    for d in SCAN_DIRS:
        if skip_skills and d.startswith(".claude"):
            continue
        root = REPO / d
        if not root.exists():
            continue
        for p in root.rglob("*"):
            s = str(p)
            if p.suffix in SCAN_EXT and not any(k in s for k in SKIP):
                out.append(p)
    rank = {d: i for i, d in enumerate(SCAN_DIRS)}
    return sorted(out, key=lambda p: (rank.get(str(p.relative_to(REPO)).split('/')[0],
                                               99), str(p)))


def _grep(files, pattern: re.Pattern, terms: list[str] | None = None):
    hits = []
    for p in files:
        try:
            lines = p.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, 1):
            if not pattern.search(line):
                continue
            if terms and not all(any(t.lower() in line.lower() for t in grp)
                                 for grp in [[t] for t in terms]):
                continue
            hits.append((p.relative_to(REPO), n, line.strip()))
    return hits


def cmd_precedent(args) -> int:
    terms = [t for t in args.terms if t]
    led = read_ledger()
    rows = ledger_rows(led)
    want = {t.lower() for t in terms}

    print(f"── ledger rows matching {terms} " + "─" * 20)
    found = 0
    for r in rows:
        blob = " ".join(r["cells"]).lower()
        if any(t in blob for t in want):
            found += 1
            cell = dict(zip([h.lower() for h in r["header"]], r["cells"]))
            print(f"\n{r['id']}  [{r['section_title']}]  {cell.get('date', '')}")
            print(f"  {cell.get('decision') or cell.get('question', '')[:400]}")
            for k in ("scope — what it binds", "what it does not settle", "how it was settled",
                      "precedent or principle used", "authority", "state", "blocked on"):
                if cell.get(k):
                    print(f"  {k}: {cell[k]}")
    if not found:
        print("  none — this question has no row in the ledger. That is not the same as "
              "undecided; check the tree below, then add a row either way.")

    print(f"\n── ruling-shaped lines in the tree matching {terms} " + "─" * 10)
    hits = _grep(_scan_files(), RULING_RE, terms)
    known = {t for r in rows for t in _tokens(" ".join(r["cells"]))}
    for path, n, line in hits[: args.limit]:
        flag = "" if _tokens(line) & known else "   << not represented in the ledger"
        print(f"{path}:{n}{flag}\n    {line[:300]}")
    print(f"\n{len(hits)} line(s); {min(len(hits), args.limit)} shown. "
          f"A line is a candidate, not a ruling — read it in place before relying on it.")
    return 0


def cmd_harvest(args) -> int:
    files = _scan_files(skip_skills=not args.all)
    led = read_ledger()
    rows = ledger_rows(led)
    known = {r["id"]: _tokens(" ".join(r["cells"])) for r in rows}

    opens = _grep(files, OPEN_RE)
    rulings = _grep(files, RULING_RE)

    def nearest(line: str) -> str:
        t = _tokens(line)
        best = sorted(((len(t & v), k) for k, v in known.items()), reverse=True)
        return f"~{best[0][1]}" if best and best[0][0] >= 3 else ""

    if args.json:
        print(json.dumps({
            "open": [{"file": str(p), "line": n, "text": s, "maybe": nearest(s)}
                     for p, n, s in opens],
            "rulings": [{"file": str(p), "line": n, "text": s, "maybe": nearest(s)}
                        for p, n, s in rulings]}, indent=1))
        return 0

    print(f"── OPEN, decision-shaped ({len(opens)} lines) " + "─" * 20)
    print("Each is a candidate for the docket. Read it in place: most are history, a decision\n"
          "already taken, or a sentence about a decision rather than one owed.\n")
    for p, n, s in opens[: args.limit]:
        print(f"{p}:{n}  {nearest(s)}\n    {s[:280]}")

    print(f"\n── RULINGS in the tree, not obviously in the ledger " + "─" * 10)
    unrepresented = [(p, n, s) for p, n, s in rulings if not nearest(s)]
    for p, n, s in unrepresented[: args.limit]:
        print(f"{p}:{n}\n    {s[:280]}")
    print(f"\n{len(rulings)} ruling-shaped lines, {len(unrepresented)} with no ledger row that "
          f"shares its vocabulary.\nAdding a row costs a minute and saves the maintainer being "
          f"asked twice (SKILL.md 4).")
    return 0


# ───────────────────────────────── the deck ─────────────────────────────────

SCAFFOLD = """# Board — {bd}: {title}

<!-- One question per slide. Two slides maximum. Every part below is required, and
     board.py deck checks that each is present and that every piece of project jargon on the
     slide is defined in Terminology. Write for someone who has read nothing since {since}. -->

## {bd} — {title}

**The ask.** <one sentence, decision-shaped: "Do we (a) … or (b) …?">

**Where this came from.** <3-5 lines. What campaign, what changed, what made the question
appear now. No acronym that is not in Terminology.>

**Terminology.** <every project term used on this slide, one line each:
`term` — what it is, in words someone outside this project would use.>

**Example.** <a real one: an actual row, an actual proof, actual numbers from the artifact, with
the artifact named. Not a schematic.>

**Options.**

| | what it does | cost | what it buys | what it loses | reversible? |
|---|---|---|---|---|---|
| (a) | | | | | |
| (b) | | | | | |

**Recommendation.** <(a) or (b), one sentence of why, and the one finding that would change it.>

**Not claimed.** <what this slide does not establish; which figures are derived; what nobody
has measured.>
"""

CSS = """<style>
*{box-sizing:border-box}
html,body{margin:0;background:#0d1117;color:#e6edf3;
 font:16px/1.6 system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
#deck{max-width:1100px;margin:0 auto;padding:20px}
h1{font-size:26px;margin:6px 0 16px;color:#fff;letter-spacing:-.3px}
section.level2{background:#161b22;border:1px solid #30363d;border-radius:12px;
 margin:0 0 22px;padding:28px 36px}
h2{font-size:23px;margin:0 0 18px;color:#fff;border-bottom:2px solid #30363d;padding-bottom:10px}
p{margin:0 0 12px} ul,ol{margin:0 0 12px;padding-left:22px}
code{background:#21262d;border:1px solid #30363d;border-radius:4px;padding:.05em .32em;
 font:13px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:#ffa657}
strong{color:#fff;font-weight:650} em{color:#c9d1d9} a{color:#58a6ff}
table{border-collapse:collapse;width:100%;margin:10px 0 16px;font-size:13.5px}
th,td{border:1px solid #30363d;padding:7px 10px;text-align:left;vertical-align:top}
th{background:#21262d;color:#fff} tbody tr:nth-child(even){background:#1b2129}
p.part{display:grid;grid-template-columns:200px 1fr;gap:16px;margin:0;padding:11px 0;
 border-top:1px solid #262c36}
p.part:first-of-type{border-top:none}
p.part>.k{color:#8b949e;font-size:12px;font-weight:650;text-transform:uppercase;
 letter-spacing:.06em;padding-top:3px}
p.part.ask{background:#17202b;margin:0 -14px 4px;padding:14px;border-radius:8px;border-top:none}
p.part.ask>.k{color:#79c0ff} p.part.ask>span:last-child{font-size:18px;color:#fff}
p.part.recommendation{background:#0f2417;margin:4px -14px;padding:12px 14px;border-radius:8px;
 border-top:none} p.part.recommendation>.k{color:#7ee787}
p.part.notclaimed>span:last-child{color:#c9d1d9;font-style:italic}
.banner{background:#1c2128;border-left:4px solid #d29922;border-radius:0 8px 8px 0;
 padding:10px 16px;margin:0 0 18px;color:#c9d1d9;font-size:13.5px}
</style>"""

BANNER = ("A decision slide. It states a question, not a result: nothing here moves a "
          "<code>config/gates.toml</code> threshold, edits an <code>[m]</code> figure or emits a "
          "report, and every figure names the artifact it was reduced from.")

JARGON_RE = re.compile(
    r"\bGAP-[A-Z0-9]+-\d+\b|\bWR-\d+\b|\bX-\d{3}\b|\bNEG-\d\b"
    r"|\[S\d+[a-z]?\]|\bcorpus_v\d[a-z]?\b|\bpass@\d+\b|\bms\d+k\b|\b[a-z]+_[a-z_]{3,}\b")


def cmd_deck(args) -> int:
    if args.scaffold:
        led = read_ledger()
        row = next((r for r in ledger_rows(led) if r["id"] == args.scaffold), None)
        if row is None:
            sys.exit(f"{args.scaffold} is not in {LEDGER.relative_to(REPO)} — put the question on "
                     f"the docket (section 2) first, so the deck has something to present")
        cell = dict(zip([h.lower() for h in row["header"]], row["cells"]))
        out = REPO / "doc" / "decks" / f"board-{date.today()}" / "deck.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and not args.force:
            sys.exit(f"{out.relative_to(REPO)} exists — pass --force to overwrite")
        out.write_text(SCAFFOLD.format(bd=args.scaffold, title=cell.get("question", "")[:90],
                                       since=date.today()))
        print(f"wrote {out.relative_to(REPO)}\nFill it, then: board.py deck "
              f"{out.relative_to(REPO)}")
        return 0

    src = Path(args.source)
    if not src.is_absolute():
        src = REPO / src
    md = src.read_text()
    slides = re.split(r"^## ", md, flags=re.M)[1:]
    errs, warns = [], []
    if not slides:
        errs.append("no slide: a board deck is one or two `## ` sections")
    if len(slides) > 2:
        errs.append(f"{len(slides)} slides — two is the maximum. Ask the rest next pass "
                    f"(SKILL.md 7)")

    for s in slides:
        head = s.splitlines()[0].strip()
        for part in SLIDE_PARTS:
            if f"**{part}.**" not in s:
                errs.append(f"slide {head!r} has no **{part}.** part")
        gloss = ""
        m = re.search(r"\*\*Terminology\.\*\*(.*?)(?=\n\*\*[A-Z]|\Z)", s, re.S)
        if m:
            gloss = m.group(1)
        body = re.sub(r"\*\*Terminology\.\*\*.*?(?=\n\*\*[A-Z]|\Z)", "", s, flags=re.S)
        body = "\n".join(body.splitlines()[1:])     # the slide title is not jargon
        undefined = sorted({t for t in JARGON_RE.findall(body) if t not in gloss})
        for t in undefined:
            warns.append(f"slide {head!r}: {t} is used and not in **Terminology.** — "
                         f"the maintainer has not read the docs this term comes from")

    html_body = _pandoc(md)
    html_body = re.sub(r"<p><strong>([^<]+?)\.</strong>\s*",
                       lambda m: f'<p class="part {_cls(m.group(1))}"><span class="k">'
                                 f'{m.group(1)}</span><span>', html_body)
    out = src.with_suffix(".html")
    out.write_text(f"<!doctype html><meta charset=utf-8><title>{src.stem}</title>{CSS}"
                   f'<div id="deck"><div class="banner">{BANNER}</div>{html_body}</div>')
    for e in errs:
        print(f"ERROR {e}")
    for w in warns:
        print(f"WARN  {w}")
    print(f"\nwrote {out.relative_to(REPO)} — {len(slides)} slide(s). "
          f"Look at it before sending it.")
    return 1 if errs else 0


PART_CLASS = {"The ask": "ask", "Where this came from": "came", "Terminology": "term",
              "Example": "example", "Options": "options",
              "Recommendation": "recommendation", "Not claimed": "notclaimed"}


def _cls(label: str) -> str:
    return PART_CLASS.get(label.strip(), re.sub(r"[^a-z]", "", label.lower()))


def _pandoc(md: str) -> str:
    try:
        r = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--section-divs", "--wrap=none"],
                           input=md, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"pandoc is needed to render a deck and failed: {e}")
    return r.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="invariants of plan/DECISIONS.md")
    c.add_argument("--strict", action="store_true", help="warnings are failures")
    c.set_defaults(fn=cmd_check)

    p = sub.add_parser("precedent", help="has this already been decided?")
    p.add_argument("terms", nargs="+")
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(fn=cmd_precedent)

    h = sub.add_parser("harvest", help="decision-shaped lines in the tree")
    h.add_argument("--json", action="store_true")
    h.add_argument("--limit", type=int, default=40)
    h.add_argument("--all", action="store_true",
                   help="also scan .claude/skills (off by default: the skills "
                        "describe decision-making and match every pattern)")
    h.set_defaults(fn=cmd_harvest)

    d = sub.add_parser("deck", help="render and check a board deck")
    d.add_argument("source", nargs="?")
    d.add_argument("--scaffold", metavar="BD-0NN")
    d.add_argument("--force", action="store_true")
    d.set_defaults(fn=cmd_deck)

    args = ap.parse_args()
    if args.cmd == "deck" and not args.source and not args.scaffold:
        ap.error("deck needs a source markdown file, or --scaffold BD-0NN")
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
