#!/usr/bin/env python3
"""Reading aids and a register checker for the `open-questions` skill.

    PYTHONNOUSERSITE=1 python3 .claude/skills/open-questions/oq.py inventory <doc.md> [--all] [--json]
    PYTHONNOUSERSITE=1 python3 .claude/skills/open-questions/oq.py cites     <doc.md> [--only ALIAS ...]
                                                                  [--alias NAME=SRC ...] [--lines N]
    PYTHONNOUSERSITE=1 python3 .claude/skills/open-questions/oq.py check     <doc.md> [--strict]

NOT A GATED MEASUREMENT. It reads markdown and git objects, computes no project figure, writes
nothing and satisfies no `required_measurement`.

inventory  A map of what an analysis claims and how it supports each claim: its sections; evidence
           tags ([m] [d] [d★] [c] [r] [lit] [x]); hedged lines and lines naming an unknown; rule lines
           (must / never / may not — a rule binds only with a reason); choice lines; `[x]` design
           choices; figures in paragraphs that carry no tag and no citation; the ID families already
           in use, so a register does not collide with them; register-like sections that already
           exist; and whether the document itself is committed and pushed. A READING AID: it flags
           lines and judges none of them. Most flagged lines are fine.

cites      Resolves every `ALIAS:line[-line]` citation through the document's own sources table (any
           table with an `alias` column) — at the pinned revision when the row names one
           (`ref @ sha : path`), on disk otherwise — and every `path.ext:line` citation (at `@sha`
           when one precedes the path), then prints the cited lines beside the citing sentence.
           Per source it says whether it resolved, why not, and whether it is durable: pushed,
           committed but local, untracked, or only on this host's disk. It SHOWS the span; whether
           the span supports the sentence is the reviewer's judgement. `--alias NAME=SRC` adds or
           overrides a source, where SRC is `/abs/path`, a repo path, or `REV:path`.

check      The structural invariants of the register the skill writes, found by table header
           wherever the tables sit:
             * IDs are unique across the register — they are permanent, and a duplicate breaks
               every cross-reference without raising anything;
             * every experiment settles at least one item that exists, and names its host, its cost
               and an instrument readiness: ready / partial — <gap> / none — <what to build>;
             * every open assumption and question names what settles it;
             * verdicts use the vocabulary, and a held or refuted assumption names its check;
             * an open experiment whose items are all settled is flagged (withdraw it, or say why
               it stays), as is a choice with fewer than two options or gating nothing.
           It does not check that any row is TRUE. That is the review.

EXIT CODE: 0; `check --strict` returns 1 when it finds an ERROR; unreadable input returns 2.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass, field

# ─────────────────────────────────────────────────────────────── markdown ──

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
CODESPAN = re.compile(r"`[^`]*`")


def split_row(line: str) -> list[str]:
    """Cells of one table row. A `|` inside a code span or escaped as `\\|` is not a separator."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, tick, i = [], [], False, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if ch == "`":
            tick = not tick
        if ch == "|" and not tick:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


@dataclass
class Line:
    no: int
    text: str
    code: bool      # inside a fenced block
    table: bool     # a table row (header, separator or body)
    heading: bool
    section: str    # nearest heading above, without its hashes


@dataclass
class Table:
    line: int
    header: list[str]
    rows: list[tuple[int, list[str]]]
    section: str


@dataclass
class Doc:
    path: pathlib.Path
    lines: list[Line]
    tables: list[Table]
    headings: list[tuple[int, int, str]]   # (line, level, title)


def parse(path: pathlib.Path) -> Doc:
    raw = path.read_text(encoding="utf-8").splitlines()
    lines: list[Line] = []
    headings: list[tuple[int, int, str]] = []
    tables: list[Table] = []
    in_code, section, i = False, "", 0
    while i < len(raw):
        text = raw[i]
        if FENCE.match(text):
            in_code = not in_code
            lines.append(Line(i + 1, text, True, False, False, section))
            i += 1
            continue
        if in_code:
            lines.append(Line(i + 1, text, True, False, False, section))
            i += 1
            continue
        h = HEADING.match(text)
        if h:
            section = h.group(2).strip()
            headings.append((i + 1, len(h.group(1)), section))
            lines.append(Line(i + 1, text, False, False, True, section))
            i += 1
            continue
        if text.lstrip().startswith("|") and i + 1 < len(raw) and SEP.match(raw[i + 1]):
            header = [c.strip().strip("*").lower() for c in split_row(text)]
            lines.append(Line(i + 1, text, False, True, False, section))
            lines.append(Line(i + 2, raw[i + 1], False, True, False, section))
            rows, j = [], i + 2
            while j < len(raw) and raw[j].lstrip().startswith("|"):
                rows.append((j + 1, split_row(raw[j])))
                lines.append(Line(j + 1, raw[j], False, True, False, section))
                j += 1
            tables.append(Table(i + 1, header, rows, section))
            i = j
            continue
        lines.append(Line(i + 1, text, False, False, False, section))
        i += 1
    return Doc(path, lines, tables, headings)


def clip(s: str, n: int = 150) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


# ──────────────────────────────────────────────────────────────────── git ──

def git(args: list[str], cwd: pathlib.Path | str) -> tuple[int, str]:
    try:
        p = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:  # no git, or a hung remote
        return 1, str(e)
    return p.returncode, p.stdout


def repo_root(p: pathlib.Path) -> pathlib.Path | None:
    d = p if p.is_dir() else p.parent
    rc, out = git(["rev-parse", "--show-toplevel"], d)
    return pathlib.Path(out.strip()) if rc == 0 and out.strip() else None


def pushed(repo: pathlib.Path, rev: str) -> bool | None:
    """True if a remote-tracking branch contains `rev` (as of the last fetch); None if unknown."""
    rc, sha = git(["rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], repo)
    if rc != 0:
        return None
    rc, out = git(["branch", "-r", "--contains", sha.strip()], repo)
    return bool(out.strip()) if rc == 0 else None


def doc_state(path: pathlib.Path) -> str:
    root = repo_root(path)
    if root is None:
        return "not in a git repository"
    rel = str(path.resolve().relative_to(root.resolve()))
    _, last = git(["log", "-1", "--format=%h %cs", "--", rel], root)
    _, dirty = git(["status", "--porcelain", "--", rel], root)
    if not last.strip():
        return f"UNTRACKED in {root}" if dirty.strip() else f"not committed in {root}"
    sha = last.split()[0]
    p = pushed(root, sha)
    where = {True: "pushed", False: "NOT PUSHED", None: "push state unknown"}[p]
    return f"last commit {last.strip()} · {where}" + (" · WORKING COPY DIRTY" if dirty.strip() else "")


# ────────────────────────────────────────────────────────────── inventory ──

TAG_RE = re.compile(r"\[(m|d★|d|c|r|lit|x)\]")
CITE_RE = re.compile(r"(?<![\w/.-])[A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)?:\d+")
PATHCITE_RE = re.compile(r"[\w./-]+\.(?:py|md|toml|json|jsonl|tex|lean|sh|txt|ya?ml|cfg|ini):\d+")
SUPPORT_RE = re.compile(r"§\s?\d|\bsee\b|\bmeasured\b|\bderived\b")
FIG_RE = re.compile(r"(?<![\w.:/-])(\d{1,3}(?:,\d{3})+|\d+\.\d+|\d+(?:\.\d+)?\s?%|\d+(?:\.\d+)?\s?×|\d{4,})(?![\w-])")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?Z?)?\b")
ID_RE = re.compile(r"(?<![\w/.-])(\*\*|\[)?([A-Z]{1,3})(\d{1,3})(\*\*|\])?(?![\w-])")

CATEGORIES = {
    "hedge": re.compile(
        r"\b(assum\w*|presum\w*|probabl[ey]|likely|unlikely|expect\w*|appears? to|seems?|suppos\w*|"
        r"believ\w*|guess\w*|speculat\w*|conjectur\w*|plausibl[ey]|we take|taken as|treated as|"
        r"in principle|should (?:hold|work|transfer|carry|be fine|suffice))\b", re.I),
    "unknown": re.compile(
        r"\b(unknown|unclear|unmeasured|untested|unverified|unchecked|unargued|unread|unregistered|"
        r"not (?:yet )?(?:measured|tested|registered|built|run|checked|verified|known)|"
        r"never (?:measured|tested|run|built|checked)|no one has|nobody has|owed|pending|TBD|"
        r"to be (?:decided|measured|determined)|open question|remains? open)\b", re.I),
    "rule": re.compile(
        r"\b(must(?: not)?|never|always|cannot|may not|forbid\w*|refus\w*|required|mandatory|"
        r"binds?|is not allowed)\b", re.I),
    "choice": re.compile(
        r"\b(decid\w*|decision|ruling|rule on|maintainer|choose|chos[ea]n|choices?|options?|"
        r"alternatives?|defaults?|recommend\w*|prefer\w*|trade-?offs?)\b|\((?:a|b)\)", re.I),
}
REGISTERISH = re.compile(
    r"open question|question|assumption|decision|choice|tension|contradiction|untested|would test|"
    r"experiment|risk|amendment|caveat|limitation|does not say|not claimed|adoption|next step|owed|"
    r"remains", re.I)


def blocks(doc: Doc) -> dict[int, bool]:
    """line -> whether its paragraph (or its section heading) carries a tag or a citation."""
    supported: dict[int, bool] = {}
    heading_tag: dict[str, bool] = {}
    for no, _, title in doc.headings:
        heading_tag[title] = bool(TAG_RE.search(title))
    para: list[Line] = []

    def flush() -> None:
        ok = any(TAG_RE.search(x.text) or CITE_RE.search(x.text) or PATHCITE_RE.search(x.text)
                 or SUPPORT_RE.search(x.text) for x in para)
        for x in para:
            supported[x.no] = ok or heading_tag.get(x.section, False)
        para.clear()

    for ln in doc.lines:
        if ln.code or ln.table or ln.heading or not ln.text.strip():
            flush()
            continue
        para.append(ln)
    flush()
    return supported


def inventory(doc: Doc, show_all: bool, as_json: bool) -> int:
    body = [ln for ln in doc.lines if not ln.code and not ln.heading]
    tags: dict[str, int] = {}
    for ln in doc.lines:
        if ln.code:
            continue
        for t in TAG_RE.findall(ln.text):
            tags[t] = tags.get(t, 0) + 1
    found: dict[str, list[tuple[int, str, str]]] = {k: [] for k in CATEGORIES}
    found["design [x]"] = []
    found["untagged figure"] = []
    supported = blocks(doc)
    for ln in body:
        if ln.table and SEP.match(ln.text):
            continue
        for cat, rx in CATEGORIES.items():
            if rx.search(CODESPAN.sub("", ln.text)):
                found[cat].append((ln.no, ln.section, ln.text))
        if "[x]" in ln.text:
            found["design [x]"].append((ln.no, ln.section, ln.text))
        if not ln.table and not supported.get(ln.no, True):
            probe = DATE_RE.sub("", CODESPAN.sub("", ln.text))
            if FIG_RE.search(probe):
                found["untagged figure"].append((ln.no, ln.section, ln.text))

    families: dict[str, dict] = {}
    for ln in doc.lines:
        if ln.code:
            continue
        for m in ID_RE.finditer(ln.text):
            pre, num, style = m.group(2), int(m.group(3)), (m.group(1) or "") + (m.group(4) or "")
            f = families.setdefault(pre, {"nums": set(), "styles": set(), "first": ln.no})
            f["nums"].add(num)
            if style in ("****", "[]"):
                f["styles"].add("bold" if style == "****" else "bracketed")
    fams = {p: f for p, f in families.items() if len(f["nums"]) >= 2}
    regish = [(no, title) for no, _, title in doc.headings if REGISTERISH.search(title)]

    if as_json:
        print(json.dumps({
            "doc": str(doc.path), "lines": len(doc.lines), "state": doc_state(doc.path),
            "sections": [{"line": no, "level": lv, "title": t} for no, lv, t in doc.headings],
            "tags": tags,
            "id_families": {p: {"n": len(f["nums"]), "min": min(f["nums"]), "max": max(f["nums"]),
                                "styles": sorted(f["styles"]), "first_line": f["first"]}
                            for p, f in sorted(fams.items())},
            "register_like_sections": [{"line": no, "title": t} for no, t in regish],
            "flags": {k: [{"line": no, "section": s, "text": t} for no, s, t in v]
                      for k, v in found.items()},
        }, ensure_ascii=False, indent=1))
        return 0

    print(f"{doc.path} — {len(doc.lines)} lines · {len(doc.headings)} headings · {len(doc.tables)} tables")
    print(f"  state: {doc_state(doc.path)}")
    print("  evidence tags: " + (" · ".join(f"[{k}] {v}" for k, v in sorted(tags.items())) or "none"))
    if fams:
        print("  ID families in use (a register must not collide with these):")
        for p, f in sorted(fams.items(), key=lambda kv: -len(kv[1]["nums"])):
            st = f" ({', '.join(sorted(f['styles']))})" if f["styles"] else ""
            print(f"    {p}{min(f['nums'])}…{p}{max(f['nums'])}  n={len(f['nums'])}{st}  first L{f['first']}")
    if regish:
        print("  register-like sections already present (extend these, in their own format):")
        for no, t in regish:
            print(f"    L{no}  {t}")
    print("  sections:")
    for no, lv, t in doc.headings:
        if lv <= 3:
            print(f"    L{no:<5} {'  ' * (lv - 1)}{clip(t, 90)}")
    cap = None if show_all else 25
    notes = {
        "hedge": "hedged lines — each may hide an assumption",
        "unknown": "lines naming an unknown, an owed item or something unmeasured",
        "rule": "rule lines — does each carry its reason?",
        "choice": "lines about a decision, an option or a default",
        "design [x]": "design choices marked [x] — choices, not findings",
        "untagged figure": "figures in paragraphs with no tag and no citation (tables skipped)",
    }
    for cat in ("unknown", "hedge", "rule", "choice", "design [x]", "untagged figure"):
        items = found[cat]
        print(f"\n## {cat}: {len(items)} — {notes[cat]}")
        for no, sec, text in items[:cap]:
            print(f"  L{no:<5} [{clip(sec, 28)}] {clip(text, 140)}")
        if cap is not None and len(items) > cap:
            print(f"  … {len(items) - cap} more (--all, or --json)")
    return 0


# ────────────────────────────────────────────────────────────────── cites ──

@dataclass
class Source:
    alias: str
    where: str
    state_written: str = ""
    kind: str = "unresolved"          # git | disk | unresolved
    repo: pathlib.Path | None = None
    rev: str | None = None
    path: str | None = None
    reason: str = ""
    text: list[str] | None = None
    durability: str = ""
    cites: list[tuple[int, int, int, str]] = field(default_factory=list)  # (docline, a, b, context)
    base: pathlib.Path | None = None      # directory of a resolved disk file ('same KB, …')
    tree: pathlib.Path | None = None      # its worktree root ('same worktree, …')
    read_at: str | None = None            # the revision a repo path was read at
    live: list[str] | None = None         # the working-tree text, for drift against read_at


def expand_braces(p: str) -> list[str]:
    m = re.search(r"\{([^{}]+)\}", p)
    if not m:
        return [p]
    out = []
    for alt in m.group(1).split(","):
        out += expand_braces(p[: m.start()] + alt.strip() + p[m.end():])
    return out


PATHLIKE = re.compile(r"^(?:~|/|…|\.\.\.|[\w.-]+/)[\w./{},…~ -]*$|^[\w.-]+\.(?:md|py|toml|json|jsonl|tex|txt)$")


def path_tokens(s: str) -> list[str]:
    """Path-looking tokens of a `where` cell, in order, braces expanded."""
    toks: list[str] = []
    for code in re.findall(r"`([^`]+)`", s) or re.split(r"[,;]\s*", s):
        code = code.strip()
        if " " in code and not code.startswith(("…", "/", "~")):
            continue
        if PATHLIKE.match(code) and ("/" in code or "." in code):
            toks += expand_braces(code)
    return toks


def worktrees_root(root: pathlib.Path) -> pathlib.Path | None:
    parts = root.resolve().parts
    if ".claude" in parts and "worktrees" in parts:
        i = parts.index("worktrees")
        return pathlib.Path(*parts[: i + 1])
    cand = root / ".claude" / "worktrees"
    return cand if cand.is_dir() else None


def is_rev(tok: str, root: pathlib.Path) -> bool:
    """A backticked `origin/main` or `corpus/constitution` is a revision, not a path."""
    if (root / tok).exists():
        return False
    rc, _ = git(["rev-parse", "--verify", "--quiet", f"{tok}^{{commit}}"], root)
    return rc == 0


def resolve_where(src: Source, where: str, prev: Source | None, root: pathlib.Path) -> list[str]:
    """Fill src.kind/repo/rev from the `where` cell; return the list of paths it names."""
    w = where.replace("`", "").strip()
    m = re.match(r"^(?P<ref>[^\s@]+)\s*@\s*(?P<sha>[0-9a-f]{7,40})\s+:\s+(?P<rest>.+)$", w)
    m2 = re.match(r"^(?P<ref>[^\s@:]+)\s+:\s+(?P<rest>.+)$", w)
    same = re.match(r"^same (?:branch|ref)\s*:\s*(?P<rest>.+)$", w, re.I)
    if same and prev is not None and prev.kind == "git":
        src.kind, src.repo, src.rev = "git", prev.repo, prev.rev
        return path_tokens(where.split(":", 1)[1])
    rel = re.match(r"^same (?P<what>kb|directory|dir|folder|worktree|repo|tree)\b[\s,:]*(?P<rest>.+)$", w, re.I)
    if rel and prev is not None and prev.base is not None:
        base = prev.base if rel.group("what").lower() in ("kb", "directory", "dir", "folder") else prev.tree
        toks = path_tokens(where.split(",", 1)[1] if "," in where else rel.group("rest"))
        if base is not None and toks and "<" not in toks[0]:
            src.kind = "disk"
            return [str(base / t) for t in toks]
    if re.match(r"^(same|that)\b", w, re.I):
        src.reason = "relative to another row ('same …' / 'that …') — pass --alias NAME=SRC"
        return []
    if m or m2:
        mm = m or m2
        ref = mm.group("ref")
        rev = mm.group("sha") if m else ref
        rest_raw = where.split(" : ", 1)[1] if " : " in where else where.split(":", 1)[1]
        if ref.startswith(("~", "/")):
            repo = pathlib.Path(os.path.expanduser(ref))
            if not (repo / ".git").exists() and repo_root(repo) is None:
                src.reason = f"repository {ref} not found on this host"
                return []
            src.kind, src.repo, src.rev = "git", repo, (mm.group("sha") if m else "HEAD")
        else:
            src.kind, src.repo, src.rev = "git", root, rev
        return path_tokens(rest_raw)
    toks = [t for t in path_tokens(where) if not is_rev(t, root)]
    if toks:
        src.kind = "disk"
    elif re.search(r"https?://", where):
        src.reason = "a web source — not resolved; quote it into a note if a claim leans on it"
    elif re.search(r"`[^`]+`", where):
        src.reason = "names a revision but no file (its `path:line` citations resolve separately)"
    return toks


def by_basename(name: str, root: pathlib.Path) -> tuple[str | None, str]:
    """`run.py:1714` — the repo habitually abbreviates; accept a basename only when it is unique."""
    rc, out = git(["ls-files", f"*/{name}", name], root)
    hits = sorted(set(out.split())) if rc == 0 else []
    if len(hits) == 1:
        return hits[0], f"GUESSED by basename: {hits[0]} — confirm it is the file the document meant"
    return None, (f"ambiguous basename — {len(hits)} tracked files named {name}" if hits
                  else f"{name} not in this repo")


def load(src: Source, root: pathlib.Path, doc_rev: str | None = None) -> None:
    if src.path is None:
        if not src.reason:
            src.reason = "no path in its `where` cell"
        src.kind = "unresolved"
        return
    p = src.path
    if src.kind == "git":
        rc, sha = git(["rev-parse", "--verify", "--quiet", f"{src.rev}^{{commit}}"], src.repo)
        if rc != 0:
            src.kind, src.reason = "unresolved", f"revision {src.rev} not in {src.repo}"
            return
        rc, out = git(["show", f"{sha.strip()}:{p}"], src.repo)
        if rc != 0 and "/" not in p:
            hit, why = by_basename(p, src.repo)
            if hit:
                rc, out = git(["show", f"{sha.strip()}:{hit}"], src.repo)
                src.reason, p = why, hit
        if rc != 0:
            src.kind, src.reason = "unresolved", f"{p} not at {src.rev}"
            return
        src.text = out.splitlines()
        pu = pushed(src.repo, sha.strip())
        src.durability = {True: "pushed", False: "LOCAL ONLY", None: "?"}[pu]
        return
    if p.startswith(("…/", "...")):
        wt = worktrees_root(root)
        rel = p.split("/", 1)[1] if "/" in p else p
        cand = (wt / rel) if wt else None
        fp = cand if cand and cand.exists() else None
    elif p.startswith(("/", "~")):
        fp = pathlib.Path(os.path.expanduser(p))
    else:
        rp = p
        if not (root / rp).exists() and "/" not in rp:
            hit, why = by_basename(rp, root)
            src.reason = why
            if hit:
                rp = hit
        fp = root / rp
        if doc_rev:
            # A repo path with no revision is read as it stood when the document was committed:
            # that is the code the document described. The working tree is kept for a drift check.
            rc, out = git(["show", f"{doc_rev}:{rp}"], root)
            if rc == 0:
                src.text, src.read_at = out.splitlines(), doc_rev
                if fp.is_file():
                    src.live = fp.read_text(encoding="utf-8", errors="replace").splitlines()
                src.base, src.tree = fp.parent, root
                pu = pushed(root, doc_rev)
                src.durability = "tracked" + {True: " · pushed", False: " · NOT PUSHED", None: ""}[pu]
                return
    if fp is None or not fp.is_file():
        src.kind = "unresolved"
        src.reason = src.reason or f"{p} not on this host"
        return
    src.text = fp.read_text(encoding="utf-8", errors="replace").splitlines()
    src.base = fp.parent
    r = repo_root(fp)
    src.tree = r
    if r is None:
        src.durability = "host disk only"
    else:
        rel = str(fp.resolve().relative_to(r.resolve()))
        rc, _ = git(["ls-files", "--error-unmatch", rel], r)
        if rc != 0:
            src.durability = "UNTRACKED"
        else:
            _, dirty = git(["status", "--porcelain", "--", rel], r)
            _, last = git(["log", "-1", "--format=%h", "--", rel], r)
            pu = pushed(r, last.strip()) if last.strip() else None
            src.durability = ("tracked" + (" · dirty" if dirty.strip() else "")
                              + {True: " · pushed", False: " · NOT PUSHED", None: ""}[pu])


def sources_from(doc: Doc, root: pathlib.Path, extra: list[str], doc_rev: str | None) -> dict[str, Source]:
    out: dict[str, Source] = {}
    for t in doc.tables:
        if not any(h.startswith("alias") for h in t.header):
            continue
        ai = next(i for i, h in enumerate(t.header) if h.startswith("alias"))
        wi = next((i for i, h in enumerate(t.header) if h.startswith("where")), min(2, len(t.header) - 1))
        si = next((i for i, h in enumerate(t.header) if h.startswith("state")), None)
        prev: Source | None = None
        for _, cells in t.rows:
            if len(cells) <= max(ai, wi):
                continue
            aliases = [a.strip() for g in re.findall(r"\*\*([^*]+?)\*\*", cells[ai]) for a in g.split(",")]
            aliases = [a for a in aliases if a]
            if not aliases:
                continue
            state = cells[si] if si is not None and si < len(cells) else ""
            probe = Source(aliases[0], cells[wi], state)
            paths = resolve_where(probe, cells[wi], prev, root)
            first: Source | None = None
            for k, a in enumerate(aliases):
                s = Source(a, cells[wi], state, probe.kind, probe.repo, probe.rev, None, probe.reason)
                if paths:
                    s.path = paths[k] if len(paths) == len(aliases) else paths[0]
                    if len(paths) not in (1, len(aliases)):
                        s.reason = f"{len(paths)} paths for {len(aliases)} aliases; took the first"
                load(s, root, doc_rev)
                out[a] = s
                first = first or s
            prev = first if first is not None and first.text is not None else prev
    for spec in extra:
        name, _, where = spec.partition("=")
        s = Source(name, where, "(--alias)")
        if re.match(r"^[^/~][^:]*:[^/]", where) and not where.startswith(("/", "~")):
            s.kind, s.repo = "git", root
            s.rev, s.path = where.split(":", 1)
        else:
            s.kind, s.path = "disk", where
        load(s, root, doc_rev)
        out[name] = s
    return out


def doc_revision(path: pathlib.Path, root: pathlib.Path) -> str | None:
    """The document's own last commit, if it is committed and clean — else None (read the tree)."""
    try:
        rel = str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return None
    _, last = git(["log", "-1", "--format=%H", "--", rel], root)
    _, dirty = git(["status", "--porcelain", "--", rel], root)
    return last.strip() or None if not dirty.strip() else None


def cites(doc: Doc, only: list[str], extra: list[str], nlines: int) -> int:
    root = repo_root(doc.path) or doc.path.parent
    doc_rev = doc_revision(doc.path, root)
    print(f"{doc.path}: repo paths with no revision are read "
          + (f"at {doc_rev[:9]}, the document's own last commit — the code it described; "
             f"a DRIFT line means the working tree differs there now" if doc_rev
             else "from the working tree (the document is uncommitted or dirty)"))
    srcs = sources_from(doc, root, extra, doc_rev)
    names = sorted(srcs, key=len, reverse=True)
    alias_rx = (re.compile(r"(?<![\w/.-])(" + "|".join(re.escape(n) for n in names)
                           + r"):(\d+)(?:\s*[-–]\s*(\d+))?") if names else None)
    path_rx = re.compile(r"(?:@(?P<sha>[0-9a-f]{7,40})\s+)?(?P<path>[\w./-]*[\w-]+\.(?:py|md|toml|json|jsonl|"
                         r"tex|lean|sh|txt|ya?ml|cfg|ini)):(?P<a>\d+)(?:\s*[-–]\s*(?P<b>\d+))?"
                         r"(?P<more>(?:,\s*:\d+(?:\s*[-–]\s*\d+)?)*)")
    src_table_lines = {no for t in doc.tables if any(h.startswith("alias") for h in t.header)
                       for no, _ in t.rows}
    pathsrc: dict[str, Source] = {}
    n_nested = 0
    for ln in doc.lines:
        if ln.code or ln.no in src_table_lines:
            continue
        text = ln.text
        if alias_rx:
            for m in alias_rx.finditer(text):
                if text[m.end():m.end() + 1] == ":":
                    n_nested += 1
                    continue
                a, b = int(m.group(2)), int(m.group(3) or m.group(2))
                srcs[m.group(1)].cites.append((ln.no, a, b, text))
        for m in path_rx.finditer(text):
            sha, p = m.group("sha"), m.group("path")
            key = f"{sha + ':' if sha else ''}{p}"
            if key not in pathsrc:
                s = Source(key, key, "", "git" if sha else "disk", root, sha, p)
                load(s, root, doc_rev)
                pathsrc[key] = s
            spans = [(int(m.group("a")), int(m.group("b") or m.group("a")))]
            for extra_m in re.finditer(r":(\d+)(?:\s*[-–]\s*(\d+))?", m.group("more") or ""):
                spans.append((int(extra_m.group(1)), int(extra_m.group(2) or extra_m.group(1))))
            for a, b in spans:
                pathsrc[key].cites.append((ln.no, a, b, text))

    allsrc = [*srcs.values(), *pathsrc.values()]
    if only:
        allsrc = [s for s in allsrc if s.alias in only]
    n = ok = oor = unres = drift = 0
    for s in allsrc:
        if not s.cites:
            continue
        if s.kind == "unresolved":
            loc = s.reason
        elif s.kind == "git":
            loc = f"{s.rev}:{s.path} in {s.repo}"
        else:
            loc = f"{s.path} @ {s.read_at[:9]}" if s.read_at else str(s.path)
        note = f" · {s.reason}" if s.text is not None and s.reason else ""
        print(f"\n== {s.alias}  → {loc}" + (f"  ({len(s.text)} lines · {s.durability}{note})" if s.text else ""))
        for docline, a, b, ctx in s.cites:
            n += 1
            tag = f"{s.alias}:{a}" + (f"-{b}" if b != a else "")
            print(f"L{docline:<5} {tag:<18} {clip(ctx, 160)}")
            if s.text is not None and s.reason.startswith("GUESSED"):
                print(f"        {s.reason}")
            if s.text is None:
                unres += 1
                print(f"        UNRESOLVED — {s.reason}")
                continue
            if a < 1 or b > len(s.text) or b < a:
                oor += 1
                print(f"        OUT OF RANGE — the source has {len(s.text)} lines")
                continue
            ok += 1
            span = list(range(a, b + 1))
            shown = span if len(span) <= nlines else span[: nlines - 1] + [span[-1]]
            for k, i in enumerate(shown):
                if k and i != shown[k - 1] + 1:
                    print("        ⋮")
                print(f"  {i:>5}│ {clip(s.text[i - 1], 150)}")
            if s.live is not None and s.live[a - 1:b] != s.text[a - 1:b]:
                drift += 1
                now = s.live[a - 1] if a - 1 < len(s.live) else "(past the end of the file)"
                print(f"        DRIFT — the working tree differs here since {s.read_at[:9]}; L{a} now reads: "
                      f"{clip(now, 110)}")
    print(f"\ncitations: {n} · shown {ok} · out of range {oor} · unresolved {unres} · drifted {drift}"
          + (f" · {n_nested} nested ALIAS:key:line not followed" if n_nested else ""))
    print("sources (durability as computed here; the document's own `state` column in brackets):")
    for s in srcs.values():
        if only and s.alias not in only:
            continue
        if s.text is None:
            what = f"UNRESOLVED — {s.reason}"
        elif s.kind == "git":
            what = f"{s.rev}:{s.path}"
        else:
            what = f"{s.path} @ {s.read_at[:9]}" if s.read_at else str(s.path)
        print(f"  {s.alias:<14} {clip(what, 84):<86} {s.durability or '-':<24} [{clip(s.state_written, 40)}] cited {len(s.cites)}×")
    return 0


# ────────────────────────────────────────────────────────────────── check ──

VERDICTS = {"refuted", "dubious", "plausible", "unexamined", "holds"}
RESULTS = {"holds", "refuted", "corrected", "narrowed", "inconclusive", "partly"}
CLOSED = re.compile(r"\b(settled|ruled|done|withdrawn|superseded)\b[^|]{0,40}?\d{4}-\d{2}-\d{2}"
                    r"|registered as X-\d{3}|superseded by", re.I)
READY = re.compile(r"^\W*(ready|partial|none)\b\W*(.*)$", re.I)
IDTOK = re.compile(r"(?<![\w/.-])\[?([A-Z]{1,3}\d{1,3})\]?(?![\w-])")


def kind_of(t: Table) -> str | None:
    h = " | ".join(t.header)
    first = t.header[0] if t.header else ""
    if first not in ("id", "#", ""):
        return None
    if "check" in h and "result" in h:
        return "C"
    if "assumption" in h and "verdict" in h:
        return "A"
    if "settles" in h or "decision rule" in h:
        return "E"
    if "choice" in h or "options" in h or (("decision" in h) and "rule" not in h):
        return "D"
    if "question" in h:
        return "Q"
    return None


def col(t: Table, *names: str) -> int | None:
    for n in names:
        for i, h in enumerate(t.header):
            if h.startswith(n):
                return i
    return None


def cell(cells: list[str], i: int | None) -> str:
    return cells[i].strip() if i is not None and i < len(cells) else ""


def first_word(text: str) -> str:
    """`**refuted**: it passes …` → `refuted`."""
    m = re.match(r"[a-z]+", re.sub(r"[*`_\s]+", " ", text).strip().lower())
    return m.group(0) if m else ""


def check(doc: Doc, strict: bool) -> int:
    regs = [(kind_of(t), t) for t in doc.tables]
    regs = [(k, t) for k, t in regs if k]
    if not regs:
        print(f"{doc.path}: no register tables found (headers: id | … with verdict / settles / "
              f"options / question / check+result)")
        return 1 if strict else 0
    doc_ids: set[str] = set()
    for ln in doc.lines:
        if not ln.code:
            for m in re.finditer(r"\*\*\[?([A-Z]{1,3}\d{1,3})\]?\*\*|\[([A-Z]{1,3}\d{1,3})\]", ln.text):
                doc_ids.add(m.group(1) or m.group(2))
    rows: dict[str, tuple[str, int, list[str], Table]] = {}
    errors: list[str] = []
    warns: list[str] = []
    grouped: dict[tuple[int, str], list[str]] = {}

    def gwarn(t: Table, rid: str, msg: str) -> None:
        """A warning that repeats row after row is one finding about the table, not twenty."""
        grouped.setdefault((t.line, msg), []).append(rid)
    for k, t in regs:
        for no, cells in t.rows:
            rid = re.sub(r"[*`\s]", "", cells[0]) if cells else ""
            if not re.match(r"^[A-Z]{1,3}\d{1,3}[a-z]?$", rid):
                continue
            if rid in rows:
                errors.append(f"L{no} {rid}: duplicate ID (first at L{rows[rid][1]})")
                continue
            rows[rid] = (k, no, cells, t)
    known = set(rows) | doc_ids
    prefixes = {re.match(r"[A-Z]+", r).group(0) for r in rows}

    def refs(text: str) -> list[str]:
        return [m.group(1) for m in IDTOK.finditer(CODESPAN.sub("", text))
                if re.match(r"[A-Z]+", m.group(1)).group(0) in prefixes]

    def is_closed(k: str, cells: list[str], t: Table) -> bool:
        if k == "C":
            return True
        if k == "A" and first_word(cell(cells, col(t, "verdict"))) in ("holds", "refuted"):
            return True
        return bool(CLOSED.search(" | ".join(cells)))

    closed = {rid for rid, (k, _, cells, t) in rows.items() if is_closed(k, cells, t)}
    settled_by_e: dict[str, list[str]] = {}
    counts: dict[str, dict[str, int]] = {}
    for rid, (k, no, cells, t) in rows.items():
        c = counts.setdefault(k, {})
        if k == "C":
            word = first_word(cell(cells, col(t, "result")))
            c[word or "?"] = c.get(word or "?", 0) + 1
            if word not in RESULTS:
                errors.append(f"L{no} {rid}: result should open with one of {sorted(RESULTS)}")
            if not cell(cells, col(t, "check")):
                errors.append(f"L{no} {rid}: no check recorded — publish the command you ran")
        elif k == "A":
            v = first_word(cell(cells, col(t, "verdict")))
            c[v or "?"] = c.get(v or "?", 0) + 1
            if v not in VERDICTS:
                errors.append(f"L{no} {rid}: verdict '{v}' not in {sorted(VERDICTS)}")
            closer = cell(cells, col(t, "settled", "closes", "closed"))
            if v in ("holds", "refuted"):
                if not re.search(r"\b[CE]\d+\b|\d{4}-\d{2}-\d{2}", closer):
                    warns.append(f"L{no} {rid}: {v} — name the check (C#) or result (E#, dated) that shows it")
            elif rid not in closed and not closer.strip("—- "):
                errors.append(f"L{no} {rid}: open, and nothing settles it — name an E#, a D#, or 'accepted — <why>'")
            if not cell(cells, col(t, "if false")):
                gwarn(t, rid, "no 'if false' — what changes if this is wrong? (load-bearing only)")
            if not cell(cells, col(t, "where")):
                gwarn(t, rid, "no 'where' — anchor it in the analysis, or write 'raised here'")
            if not cell(cells, col(t, "support")):
                gwarn(t, rid, "no 'support' — tag it, or say 'none'")
            for r in refs(closer):
                if r not in known:
                    errors.append(f"L{no} {rid}: settled by {r}, which is not in the register")
        elif k == "Q":
            state = "closed" if rid in closed else "open"
            c[state] = c.get(state, 0) + 1
            closer = cell(cells, col(t, "settled", "closes", "closed"))
            if rid not in closed and not closer.strip("—- "):
                errors.append(f"L{no} {rid}: open, and nothing settles it — name an E#, a D#, R/M/T, or 'accepted — <why>'")
            for r in refs(closer):
                if r not in known:
                    errors.append(f"L{no} {rid}: settled by {r}, which is not in the register")
        elif k == "D":
            state = "ruled" if rid in closed else "open"
            c[state] = c.get(state, 0) + 1
            opts = cell(cells, col(t, "options", "choice"))
            if col(t, "options") is None:
                gwarn(t, rid, "no options column — a choice needs its alternatives and what each loses")
            elif len(re.findall(r"\(([a-z])\)", opts)) < 2 and " or " not in opts:
                warns.append(f"L{no} {rid}: fewer than two options — (a) … (b) …")
            g = col(t, "gates")
            if g is not None and not cell(cells, g).strip("—- ") and rid not in closed:
                warns.append(f"L{no} {rid}: gates nothing — which item or experiment waits on it?")
            for r in refs(" ".join(cells[1:])):
                if r not in known:
                    warns.append(f"L{no} {rid}: mentions {r}, which is not in the register")
        elif k == "E":
            s_i = col(t, "settles")
            items = refs(cell(cells, s_i)) if s_i is not None else []
            state = "closed" if rid in closed else "open"
            if s_i is None or not items:
                errors.append(f"L{no} {rid}: settles nothing named — list the A/Q/D items it settles")
            for r in items:
                if r not in known:
                    errors.append(f"L{no} {rid}: settles {r}, which is not in the register")
                settled_by_e.setdefault(r, []).append(rid)
            inst = cell(cells, col(t, "instrument"))
            mr = READY.match(inst.replace("*", ""))
            rd = mr.group(1).lower() if mr else "?"
            c[f"{state}:{rd}"] = c.get(f"{state}:{rd}", 0) + 1
            if state == "open":
                if not mr:
                    errors.append(f"L{no} {rid}: instrument must open with ready / partial / none")
                elif rd in ("partial", "none") and len(re.findall(r"\w+", mr.group(2))) < 3:
                    errors.append(f"L{no} {rid}: '{rd}' must name the gap or what must be built")
                for need in ("host", "cost"):
                    if not cell(cells, col(t, need)).strip("—- "):
                        errors.append(f"L{no} {rid}: no {need}")
                if not cell(cells, col(t, "decision rule")).strip("—- "):
                    errors.append(f"L{no} {rid}: no decision rule — which result moves which choice, fixed before it runs")
                if items and all(r in closed for r in items):
                    warns.append(f"L{no} {rid}: every item it settles is already settled — withdraw it, or say why it stays")
    for rid, (k, no, cells, t) in rows.items():
        if k in ("A", "Q") and rid not in closed:
            closer = cell(cells, col(t, "settled", "closes", "closed"))
            has_e = rid in settled_by_e or re.search(r"\bE\d+\b", closer)
            if not has_e and not re.search(r"\bD\d+\b|\bR\b|ruling|accepted|\bM\b|\bT\b", closer):
                warns.append(f"L{no} {rid}: no experiment settles it and no ruling is named")

    for (tline, msg), ids in grouped.items():
        span = ", ".join(ids) if len(ids) <= 4 else f"{ids[0]}…{ids[-1]} ({len(ids)} rows)"
        warns.append(f"L{tline} table · {span}: {msg}")

    header_ok = any(re.search(r"[Rr]eviewed \d{4}-\d{2}-\d{2} at `?[0-9a-f]{7,40}", ln.text) for ln in doc.lines)
    n = {k: sum(1 for r in rows.values() if r[0] == k) for k in "CAQDE"}
    print(f"{doc.path} — register: {n['C']} checked · {n['A']} assumptions · {n['Q']} questions · "
          f"{n['D']} choices · {n['E']} experiments")
    for k, label in (("A", "assumptions"), ("Q", "questions"), ("D", "choices"), ("E", "experiments"), ("C", "checks")):
        if counts.get(k):
            print(f"  {label}: " + " · ".join(f"{kk} {vv}" for kk, vv in sorted(counts[k].items())))
    if not header_ok:
        warns.append("no 'Reviewed <YYYY-MM-DD> at <sha>' line — say which revision the register reviewed")
    for e in errors:
        print(f"ERROR {e}")
    for w in warns:
        print(f"WARN  {w}")
    print(("OK" if not errors else "FAIL") + f" — {len(errors)} errors, {len(warns)} warnings")
    return 1 if (strict and errors) else 0


# ─────────────────────────────────────────────────────────────────── main ──

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("inventory", help="map an analysis's claims, hedges, rules, choices and IDs")
    a.add_argument("doc")
    a.add_argument("--all", action="store_true", help="list every flagged line, not the first 25 per class")
    a.add_argument("--json", action="store_true")
    c = sub.add_parser("cites", help="print each cited span beside the sentence that cites it")
    c.add_argument("doc")
    c.add_argument("--only", nargs="*", default=[], help="restrict to these aliases (or path keys)")
    c.add_argument("--alias", action="append", default=[], metavar="NAME=SRC",
                   help="add or override a source: /abs/path, repo/path, or REV:path")
    c.add_argument("--lines", type=int, default=4, help="cited lines to print per citation (default 4)")
    k = sub.add_parser("check", help="check the register's structural invariants")
    k.add_argument("doc")
    k.add_argument("--strict", action="store_true", help="exit 1 on any ERROR")
    args = ap.parse_args()
    path = pathlib.Path(args.doc)
    if not path.is_file():
        print(f"no such file: {path}", file=sys.stderr)
        return 2
    doc = parse(path)
    if args.cmd == "inventory":
        return inventory(doc, args.all, args.json)
    if args.cmd == "cites":
        return cites(doc, args.only, args.alias, max(1, args.lines))
    return check(doc, args.strict)


if __name__ == "__main__":
    sys.exit(main())
