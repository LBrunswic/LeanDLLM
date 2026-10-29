"""cst2k over a released v5e database: the census, the fit text, and the certification figures.

Reads a scmdb/5 release's text layer (every render, every `ok` row's proof with its reference spans,
tactic records and locals) and runs `scmd.tok.cst` over it. The database is read the way the v5d
view reads it: `scmd.data.view.source`'s classification of each proof occurrence
(`occurrence_kind`, `case_label_spans`) through the vendored reader. That reader is pinned at
scmd-bench 3fe533f, whose format list stops at scmdb/4; its text-layer code is byte-identical to
v5e/builder's (45a8084…4b5e7cf), so this tool admits scmdb/5 for the text layer alone
(`_open`), and says so in every output. The view must re-vendor the reader before it reads scmdb/5.

Subcommands (all CPU; run them capped, one at a time, on node1):
  census   every text symbolised: the base inventory by class and split, refusals by reason, the
           symbol-level round trip, the scoped-token and word-class tallies.
  base     the base symbol list from a census (the artifact's `symbols` stage).
  floors   the open-class word floor's trade-off: base size, V and refused texts per floor.
  streams  the fit text: the train split's served texts as merge views (`fit.py` reads them).
  measure  the certification figures over every text, with a FITTED artifact.

The term family (cst2k's O1, `scmd.tok.cst.term`) has no text in the database: a view writes its
kernel-term S-expressions (`python -m scmd.data.view.cli2 term-symbols`, one JSON line per stream,
holes as `P`). `census` and `measure` take that file (`--term-streams`), and with `--view-splits`
(the view's `splits.json`) every text's split is the view's: a row is train when it is train-side in
every split, a target's print or term stream goes with its row, and a slot's (a constant the
universe shows, whatever row it serves) is train. Without it, the provisional module split applies.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path
from typing import Any, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.tok.cst.lex import TokenTable  # noqa: E402
from scmd.tok.cst.scopes import active_namespaces, inner_opens  # noqa: E402
from scmd.tok.cst.symbols import (LAYOUT, LOCAL, NUMERAL, SYNTAX, SymbolRefusal,  # noqa: E402
                                  render, symbolise)
from scmd.tok.cst.term import TERM, keys_to_term, symbolise_term  # noqa: E402

#: The provisional split (the plan's Phase 5): 10% of MODULES held out by a seeded hash, until the
#: v5e view's own split exists. Recorded in the card so the fit can be redone on the view's.
SPLIT_SEED = 20261004
HELD_PER_MILLE = 100


def held_out(module: str) -> bool:
    h = hashlib.sha256(f"{SPLIT_SEED}:{module}".encode()).digest()
    return int.from_bytes(h[:4], "little") % 1000 < HELD_PER_MILLE


def split_spec() -> dict[str, Any]:
    if _G.get("view_splits") is not None:
        return {"rule": "the view's splits.json: a row is train when it is train-side in every split; "
                        "a constant's print goes with its row when it is a target, else train; a term "
                        "stream likewise (a slot segment is train)",
                "source": _G["view_splits_path"], "sha256": _G["view_splits_sha"],
                "splits": _G["view_splits_names"], "status": "the view's split (O1 re-census, 2026-10-05)"}
    return {"rule": "sha256(f'{seed}:{module}')[:4] little-endian % 1000 < per_mille -> held",
            "seed": SPLIT_SEED, "held_per_mille": HELD_PER_MILLE, "unit": "module",
            "status": "provisional: replace with the v5e view's train split when it exists"}


def load_view_splits(path: str | None) -> None:
    """`_G["view_splits"]`: const id -> train (bool), from a view's `splits.json`."""
    if not path:
        _G["view_splits"] = None
        return
    raw = Path(path).read_bytes()
    doc = json.loads(raw)
    names = list(doc["splits"])
    _G["view_splits"] = {int(c): all(v.get(k) == "train" for k in names)
                         for c, v in doc["assignment_by_id"].items()}
    _G.update(view_splits_path=str(path), view_splits_sha=hashlib.sha256(raw).hexdigest(),
              view_splits_names=names)


def split_of_const(c: int, *, row: bool) -> str:
    """A text's split. With the view's split: a row (`row=True`) is train when every split puts it
    train-side, and is not in the view (`none`) when the view emitted no example for it; a print or
    term stream of constant `c` is held only when `c` is a held-out row's target."""
    vs = _G.get("view_splits")
    if vs is None:
        return "held" if held_out(_G["mods"][c]) else "train"
    side = vs.get(int(c))
    if side is None:
        return "none" if row else "train"
    return "train" if side else "held"


# ══ the release ═══════════════════════════════════════════════════════════════════════════════════

_G: dict[str, Any] = {}


def _reader():
    from scmd.data.vendor import scmdb_reader as R
    if "scmdb/5" not in R.FORMATS:
        # the text layer is read by code identical at 3fe533f and at v5e/builder; see the docstring
        R.FORMATS = tuple(R.FORMATS) + ("scmdb/5",)
    return R


def _reader_pin() -> str:
    """The vendored reader as its pin names it (`scmd/data/vendor/SCMDB_READER.json`)."""
    pin = json.loads((Path(__file__).resolve().parents[2] / "scmd" / "data" / "vendor" /
                      "SCMDB_READER.json").read_text(encoding="utf-8"))
    return f"scmd/data/vendor/scmdb_reader.py @ scmd-bench {pin['branch']} {pin['commit'][:7]}"


def _open(path: str):
    R = _reader()
    db = R.Database(path)
    if db.manifest.get("format") not in ("scmdb/4", "scmdb/5") or not db.has_text:
        raise SystemExit(f"{path}: not a scmdb/4-5 database with a text layer")
    return db


def _names(path: str) -> tuple[list[str], list[str]]:
    """Every constant's printed name and module, streamed (the reader's `constants` would hold every
    field of 749k constants in memory)."""
    R = _reader()
    p = Path(path)
    names: list[Any] = [None]
    with open(p / "names.jsonl", encoding="utf-8") as fh:
        for line in fh:
            names.append(json.loads(line))
    disp: list[str] = []
    mods: list[str] = []

    def parts(i: int) -> tuple:
        out = []
        while i:
            parent, kind, part = names[i][:3]
            out.append((kind, part))
            i = parent
        return tuple(reversed(out))

    with open(p / "constants.jsonl", encoding="utf-8") as fh:
        for line in fh:
            c = json.loads(line)
            disp.append(R.display_parts(R.user_parts(parts(c["name"]))))
            mods.append(c["module"])
    return disp, mods


def _blank(src: str, spans) -> str:
    chars = list(src)
    for s, e in spans:
        for k in range(s, min(e, len(chars))):
            if chars[k] != "\n":
                chars[k] = " "
    return "".join(chars)


# ══ texts ═════════════════════════════════════════════════════════════════════════════════════════


def _render_items(lo: int, hi: int) -> Iterator[tuple[str, dict[str, Any]]]:
    with open(Path(_G["db_path"]) / "text" / "renders.jsonl", "rb") as fh:
        fh.seek(lo)
        if lo:
            fh.readline()
        while fh.tell() < hi:
            line = fh.readline()
            if not line:
                break
            yield "render", json.loads(line)


def symbolise_render(r: dict[str, Any], table: TokenTable):
    """A render: printed in the root scope, so the global table only; its spans and locals."""
    refs = [(s, e, c, kind) for s, e, kind, c, _p in r["spans"] if c is not None]
    locals_ = [(s, e, "".join(str(p) for _k, p in name)) for s, e, _i, name, _prop in r["locals"]]
    return symbolise(r["text"], refs, locals_, matcher=table.matcher(),
                     notation_words=table.scoped_words(), **_dyn())


def _dyn() -> dict[str, Any]:
    """`census --dynamic-locals` (A6, `cst2k_v6dv`): no per-text local cap, a `where` helper a local."""
    return {"local_cap": None, "aux_as_local": True} if _G.get("dynamic_locals") else {}


def proof_inputs(db, t: dict[str, Any], names: list[str], stmt_locals: dict[int, tuple[str, ...]],
                 table: TokenTable) -> tuple[str, list, list, list, frozenset[str]]:
    """A row's proof as `symbolise` takes it: refs classified as the view classifies them, the
    binder table's locals, the tactic records, and the scopes its declaration opens."""
    from scmd.data.view.source import case_label_spans, occurrence_kind
    recs = db.proof_records_of(t, ("occ", "tactic", "local"))
    text = t["proof"]
    tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
    alts = case_label_spans(text, tactics)
    refs, locs = [], []
    for o in recs:
        if o["t"] == "local":
            locs.append((o["s"], o["e"], text[o["s"]:o["e"]]))
            continue
        if o["t"] != "occ":
            continue
        if o.get("prov") == "fvar":
            locs.append((o["s"], o["e"], text[o["s"]:o["e"]]))
            continue
        if o.get("const") is None:
            continue
        s, e = o["s"], o["e"]
        k = occurrence_kind(o, names[o["const"]], text[s:e], before=text[max(0, s - 2):s],
                            after=text[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
        if k is not None:
            refs.append((s, e, int(o["const"]), k))
    bound = set(stmt_locals.get(t["c"], ())) | {b for _a, b in t.get("renamed") or ()}
    locs.extend(sorted(bound))
    # the declaration's scopes, read off its module's source
    _al, _s0, _e0, m, d = db.proof_alignment(t)
    src = _G.get("_src")
    if src is None or src[0] != t["module"]:
        src = (t["module"], _blank(m["src"], m["comments"]))
        _G["_src"] = src
    did = d["regions"].get("declId")
    dname = src[1][did[0]:did[1]].strip() if did else ""
    known = table.scoped.keys()
    ns = active_namespaces(src[1], d["s"], dname, known=known) | inner_opens(text, known=known)
    return text, refs, locs, tactics, ns


def _opens_of(db, t: dict[str, Any]) -> frozenset[str]:
    """Every namespace a proof's declaration opens, for NAME resolution (NC-11): the same reading of
    its module's source as `proof_inputs`, not restricted to namespaces with scoped tokens."""
    _al, _s0, _e0, m, d = db.proof_alignment(t)
    src = _G.get("_src")
    if src is None or src[0] != t["module"]:
        src = (t["module"], _blank(m["src"], m["comments"]))
        _G["_src"] = src
    did = d["regions"].get("declId")
    dname = src[1][did[0]:did[1]].strip() if did else ""
    return active_namespaces(src[1], d["s"], dname, known=None) | inner_opens(t["proof"])


# ══ census ════════════════════════════════════════════════════════════════════════════════════════


def _new_tally() -> dict[str, Any]:
    return {"inv": collections.Counter(), "words": collections.Counter(), "refusals": collections.Counter(),
            "refusal_examples": {}, "n": collections.Counter(), "symbols": collections.Counter(),
            "holes": collections.Counter(), "roundtrip_bad": collections.Counter(),
            "roundtrip_examples": [], "lengths": collections.defaultdict(list),
            "scoped": collections.Counter(), "stmt": {}, "texts": []}


def _text_record(tl, stream: str, split: str, where: str, meta: dict[str, Any], sym=None,
                 err: SymbolRefusal | None = None) -> None:
    """One compact line per text, for the vocabulary-policy analysis (`--texts`)."""
    if not _G.get("texts"):
        return
    rec: dict[str, Any] = {"s": stream, "p": split, "w": where, **meta}
    if err is not None:
        rec["r"] = err.reason
        rec["d"] = err.detail[:40]
    else:
        words: dict[str, list[str]] = {}
        for i, cls in sym.word_class.items():
            words.setdefault(cls, []).append(sym.keys[i][1:])
        rec["W"] = {k: sorted(set(v)) for k, v in words.items()}
        rec["X"] = sorted({k[1:] for k in sym.keys if k[0] == LOCAL})
        wi = set(sym.word_class)
        rec["S"] = sorted({k[1:] for i, k in enumerate(sym.keys) if k[0] == SYNTAX and i not in wi})
        rec["L"] = sorted({int(k[1:]) for k in sym.keys if k[0] == LAYOUT}) if "L" not in meta else rec["L"]
        rec["lay"] = sorted({int(k[1:]) for k in sym.keys if k[0] == LAYOUT})
        rec["num"] = sorted({k[1:] for k in sym.keys if k[0] == NUMERAL})
        rec["n"] = len(sym.keys)
        rec["h"] = len(sym.holes)
        if stream == "term":
            rec["T"] = sorted({k[1:] for k in sym.keys if k[0] == TERM})
    tl["texts"].append(rec)


def _tally(tl, stream: str, split: str, text: str, sym=None, err: SymbolRefusal | None = None,
           where: str = "", meta: dict[str, Any] | None = None) -> None:
    _text_record(tl, stream, split, where, meta or {}, sym, err)
    tl["n"][(stream, split)] += 1
    if err is not None:
        tl["refusals"][(stream, err.reason)] += 1
        ex = tl["refusal_examples"].setdefault((stream, err.reason), [])
        if len(ex) < 12:
            ex.append({"where": where, "detail": err.detail[:80],
                       "context": text[max(0, err.pos - 60):err.pos + 60]})
        return
    for k in sym.keys:
        tl["inv"][(stream, split, k)] += 1
    for i, cls in sym.word_class.items():
        tl["words"][(cls, sym.keys[i][1:])] += 1
    tl["symbols"][(stream, split)] += len(sym.keys)
    tl["holes"][(stream, split)] += len(sym.holes)
    tl["lengths"][stream].append(len(sym.keys))
    back = " ".join(keys_to_term(sym.keys)) if stream == "term" else render(sym.keys, sym.hole_text)
    if back != text:
        tl["roundtrip_bad"][stream] += 1
        if len(tl["roundtrip_examples"]) < 10:
            tl["roundtrip_examples"].append({"where": where, "text": text[:200]})


def _census_renders(args) -> dict[str, Any]:
    lo, hi = args
    table: TokenTable = _G["table"]
    mods = _G["mods"]
    tl = _new_tally()
    for _kind, r in _render_items(lo, hi):
        if r.get("text") is None:
            tl["n"][("render_no_text", r["status"])] += 1
            continue
        split = split_of_const(r["c"], row=False)
        where = f"c{r['c']}:{r['form']}"
        meta = {"L": r["level"], "v": r["status"]}
        try:
            sym = symbolise_render(r, table)
        except SymbolRefusal as e:
            _tally(tl, "render", split, r["text"], err=e, where=where, meta=meta)
            if r["form"] == "stmt":
                tl["stmt"][r["c"]] = ((), 0, 0, e.reason)
            continue
        _tally(tl, "render", split, r["text"], sym, where=where, meta=meta)
        if r["form"] == "stmt":
            locs = tuple(sorted({"".join(str(p) for _k, p in name) for _s, _e, _i, name, _pp in r["locals"]}))
            tl["stmt"][r["c"]] = (locs, len(sym.keys), len(sym.holes), None)
    return tl


def _census_proofs(modules: list[str]) -> dict[str, Any]:
    db = _open(_G["db_path"])
    table: TokenTable = _G["table"]
    names = _G["names"]
    stmt_locals = _G["stmt_locals"]
    want = set(modules)
    tl = _new_tally()
    for t in _rows_of(db, want):
        split = split_of_const(t["c"], row=True) if _G.get("view_splits") is not None else \
            ("held" if held_out(t["module"]) else "train")
        where = f"row{t['row']}"
        try:
            text, refs, locs, tactics, ns = proof_inputs(db, t, names, stmt_locals, table)
        except Exception as e:  # noqa: BLE001 — an alignment failure is a row the reader refuses
            tl["refusals"][("proof", "reader:" + type(e).__name__)] += 1
            continue
        for x in ns:
            tl["scoped"][x] += 1
        try:
            sym = symbolise(text, refs, locs, matcher=table.matcher(ns), tactics=tactics, **_dyn())
        except SymbolRefusal as e:
            _tally(tl, "proof", split, text, err=e, where=where, meta={"c": t["c"]})
            continue
        _tally(tl, "proof", split, text, sym, where=where, meta={"c": t["c"]})
    return tl


def term_items(path: str) -> Iterator[tuple[str, str, list[str]]]:
    """`(where, split, symbols)` per stream of a view's `term-symbols` file (holes are `P`): a
    target's stream goes with its row's split, a slot segment's is train."""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            kind, _, rest = d["where"].partition(":")
            if kind == "target":
                split = split_of_const(int(rest), row=True) if _G.get("view_splits") is not None else "train"
            else:
                split = "train"
            yield d["where"], split, d["symbols"]


def _census_terms(path: str) -> dict[str, Any]:
    tl = _new_tally()
    for where, split, syms in term_items(path):
        text = " ".join(syms)
        try:
            sym = symbolise_term(syms, local_cap=None) if _G.get("dynamic_locals") else symbolise_term(syms)
        except SymbolRefusal as e:
            _tally(tl, "term", split, text, err=e, where=where)
            continue
        _tally(tl, "term", split, text, sym, where=where)
    return tl


def _rows_of(db, modules: set[str]) -> Iterator[dict[str, Any]]:
    off = _G["row_offsets"]
    path = Path(_G["db_path"]) / "text" / "rows.jsonl"
    with open(path, "rb") as fh:
        for mod in sorted(modules):
            for lo, hi in off.get(mod, ()):
                fh.seek(lo)
                while fh.tell() < hi:
                    t = json.loads(fh.readline())
                    if t["status"] == "ok" and t.get("proof"):
                        yield t


def _row_offsets(path: Path) -> dict[str, list[tuple[int, int]]]:
    """Byte ranges of `text/rows.jsonl` per module (rows are grouped by module)."""
    out: dict[str, list[tuple[int, int]]] = {}
    with open(path, "rb") as fh:
        pos = 0
        cur, start = None, 0
        for line in fh:
            m = json.loads(line)["module"]
            if m != cur:
                if cur is not None:
                    out.setdefault(cur, []).append((start, pos))
                cur, start = m, pos
            pos += len(line)
        if cur is not None:
            out.setdefault(cur, []).append((start, pos))
    return out


def _merge(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    for k in ("inv", "words", "refusals", "n", "symbols", "holes", "roundtrip_bad", "scoped"):
        a[k].update(b[k])
    for k, v in b["refusal_examples"].items():
        a["refusal_examples"].setdefault(k, []).extend(v)
        a["refusal_examples"][k] = a["refusal_examples"][k][:12]
    a["roundtrip_examples"] = (a["roundtrip_examples"] + b["roundtrip_examples"])[:20]
    for k, v in b["lengths"].items():
        a["lengths"][k].extend(v)
    a["stmt"].update(b["stmt"])
    a["texts"].extend(b["texts"])
    return a


def _pct(xs: list[int], q: float) -> int:
    if not xs:
        return 0
    ys = sorted(xs)
    return ys[min(len(ys) - 1, int(q * len(ys)))]


def cmd_census(a) -> int:
    t0 = time.time()
    load_view_splits(a.view_splits)
    table = TokenTable.load(a.tokens)
    _G.update(db_path=a.db, table=table, texts=a.texts, dynamic_locals=bool(getattr(a, "dynamic_locals", False)))
    print("names…", flush=True)
    names, mods = _names(a.db)
    _G.update(names=names, mods=mods)
    print(f"  {len(names)} constants, {time.time() - t0:.0f}s", flush=True)
    rpath = Path(a.db) / "text" / "renders.jsonl"
    size = rpath.stat().st_size
    step = max(1, size // (a.workers * 16))
    chunks = [(lo, min(size, lo + step)) for lo in range(0, size, step)]
    if a.limit_renders:
        chunks = chunks[:a.limit_renders]
    total = _new_tally()
    ctx = mp.get_context("fork")
    with ctx.Pool(a.workers) as pool:
        for k, tl in enumerate(pool.imap_unordered(_census_renders, chunks)):
            _merge(total, tl)
            if k % 20 == 0:
                print(f"  renders {k + 1}/{len(chunks)} {time.time() - t0:.0f}s", flush=True)
    print(f"renders done {time.time() - t0:.0f}s", flush=True)
    _G["stmt_locals"] = {c: v[0] for c, v in total["stmt"].items()}
    _G["row_offsets"] = _row_offsets(Path(a.db) / "text" / "rows.jsonl")
    modules = sorted(_G["row_offsets"])
    if a.limit_modules:
        modules = modules[:a.limit_modules]
    groups = [modules[i::a.workers * 8] for i in range(a.workers * 8)]
    with ctx.Pool(a.workers) as pool:
        for k, tl in enumerate(pool.imap_unordered(_census_proofs, groups)):
            _merge(total, tl)
            if k % 8 == 0:
                print(f"  proofs {k + 1}/{len(groups)} {time.time() - t0:.0f}s", flush=True)
    print(f"proofs done {time.time() - t0:.0f}s", flush=True)
    if a.term_streams:
        _merge(total, _census_terms(a.term_streams))
        print(f"term streams done {time.time() - t0:.0f}s", flush=True)
    _write_census(total, a, time.time() - t0)
    return 0


def _write_census(tl: dict[str, Any], a, elapsed: float) -> None:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inv: dict[str, dict[str, int]] = {}
    for (stream, split, k), n in tl["inv"].items():
        d = inv.setdefault(k, {})
        d[f"{stream}.{split}"] = d.get(f"{stream}.{split}", 0) + n
    by_class = collections.Counter()
    for k in inv:
        by_class[k[0]] += 1
    words: dict[str, dict[str, int]] = {}
    for (cls, w), n in tl["words"].items():
        words.setdefault(cls, {})[w] = n
    doc = {
        "argv": sys.argv, "elapsed_s": round(elapsed, 1), "database": a.db,
        "token_table": {"path": a.tokens, "sha256": hashlib.sha256(Path(a.tokens).read_bytes()).hexdigest()},
        "split": split_spec(),
        "term_streams": ({"path": a.term_streams,
                          "sha256": sha256_file(Path(a.term_streams))}
                         if getattr(a, "term_streams", "") else None),
        "n": {f"{s}.{p}": v for (s, p), v in sorted(tl["n"].items())},
        "symbols": {f"{s}.{p}": v for (s, p), v in sorted(tl["symbols"].items())},
        "holes": {f"{s}.{p}": v for (s, p), v in sorted(tl["holes"].items())},
        "refusals": {f"{s}:{r}": v for (s, r), v in sorted(tl["refusals"].items())},
        "refusal_examples": {f"{s}:{r}": v for (s, r), v in sorted(tl["refusal_examples"].items())},
        "symbol_roundtrip_bad": dict(tl["roundtrip_bad"]),
        "symbol_roundtrip_examples": tl["roundtrip_examples"],
        "lengths": {s: {"n": len(v), "p50": _pct(v, .5), "p90": _pct(v, .9), "p99": _pct(v, .99),
                        "max": max(v) if v else 0} for s, v in tl["lengths"].items()},
        "inventory_by_class": dict(by_class),
        "scoped_namespaces_opened": dict(tl["scoped"].most_common()),
    }
    (out / "census.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "stmt_locals.json").write_text(json.dumps({str(c): list(v[0]) for c, v in sorted(tl["stmt"].items())},
                                                     ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "inventory.json").write_text(json.dumps(inv, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    (out / "words.json").write_text(json.dumps(words, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    if tl["texts"]:
        with open(out / "texts.jsonl", "w", encoding="utf-8") as fh:
            for rec in sorted(tl["texts"], key=lambda r: (r["s"], r["w"])):
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({k: doc[k] for k in ("n", "refusals", "symbol_roundtrip_bad", "lengths",
                                          "inventory_by_class")}, indent=1, ensure_ascii=False))


# ══ the base (the symbols stage) ══════════════════════════════════════════════════════════════════

#: The fit population, until the view serves its own: what a v5e view would show as TEXT. A print is
#: served when its verdict is identity (D10: exact, alpha, alpha_univ) at L0 (ruling Q2: the L0 print
#: only); the term family's s-expressions do not exist yet. Every `ok` row's proof is served.
IDENTITY = ("exact", "alpha", "alpha_univ")


def served(rec: dict[str, Any]) -> bool:
    return rec["s"] in ("proof", "term") or (rec.get("L") == 0 and rec.get("v") in IDENTITY)


def cmd_base(a) -> int:
    """The base symbol list from a census's `texts.jsonl` (train split, served texts, not refused),
    written as the artifact's base stage: `symbols.json`, `tokens.json` and `CARD.json`."""
    from scmd.tok.artifacts import CARD_FILE
    from scmd.tok.cst.fit import BaseRule, Census, base_symbols, class_counts
    from scmd.tok.cst.tokenizer import (KEY, SELF_KEY, SYMBOLS_FILE, TOKENS_FILE, tokenizer_id_of,
                                        v_rule)
    from scmd.common.schemas import SPECIAL_TOKENS
    census_dir = Path(a.census)
    texts = census_dir / "texts.jsonl"
    cen = Census()
    n = {"served": 0, "served_train": 0, "refused_train": 0}
    with open(texts, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if not served(r):
                continue
            n["served"] += 1
            if r["p"] != "train":
                continue
            n["served_train"] += 1
            if "r" in r:
                n["refused_train"] += 1
                continue
            cen.add(r["S"], r["W"], r["X"], r["num"], r.get("T", ()))
    rule = BaseRule.dynamic(word_floor=a.word_floor) if a.dynamic_locals else BaseRule(word_floor=a.word_floor)
    made_dyn = "--dynamic-locals" in (json.loads((census_dir / "census.json").read_text(encoding="utf-8"))
                                      .get("argv") or ())
    if a.dynamic_locals != made_dyn:
        raise SystemExit(f"base {'--dynamic-locals ' if a.dynamic_locals else ''}reads a census made "
                         f"{'with' if a.dynamic_locals else 'without'} --dynamic-locals (the two serve "
                         "different texts: the static cap refuses rows the dynamic one keeps)")
    keys, cls_of = base_symbols(cen, rule)
    V = v_rule(len(keys))
    # `fit_artifact` refuses a base with no merges; refused HERE, before a base stage exists for a
    # view to be built on (WP-M V02-03: the v6a census at floor 10 is 3,038 rows against V 2560).
    if V - len(keys) <= 0:
        raise SystemExit(f"the base has {len(keys)} rows at word floor {a.word_floor}; V = {V} "
                         f"(v_rule) leaves {V - len(keys)} merges, which `fit` refuses. Nothing is "
                         "written: state the floor the tokenizer is ruled at (--word-floor; a "
                         "shipped CARD records it as rule.word_floor)")
    cdoc = json.loads((census_dir / "census.json").read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tokens_bytes = Path(a.tokens).read_bytes()
    manifest = json.loads((Path(a.db) / "MANIFEST.json").read_text())
    (out / TOKENS_FILE).write_bytes(tokens_bytes)
    sym_doc = {"n_special": len(SPECIAL_TOKENS), "keys": keys, "classes": [cls_of[k] for k in keys]}
    (out / SYMBOLS_FILE).write_text(json.dumps(sym_doc, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    tt = json.loads(tokens_bytes)
    card = {
        "key": KEY,
        "stage": "base",
        "what": "cst2k, the constitutional syntax tokenizer: Lean's lexer, names as holes, T2L merges",
        "spec": ["doc/v5d-tokenizer-proposal-2026-09-29.md", "doc/v5e-view-design-2026-10-04.md §3",
                 "doc/v5e-cst2k-adaptation-2026-10-04.md"],
        # corpus and format are the release's own, and `made_by` is what the caller states: both were
        # literals ("v5e-mathlibonly", "... v4.33.1") that cst2k_v6's CARD carries for the v6a release
        # and its v4.34.0 table. `lean_githash` is the table's pin either way.
        "database": {"database_id": manifest["database_id"], "corpus": manifest.get("corpus"),
                     "release": a.db, "format": manifest.get("format"), "reader": _reader_pin()},
        "token_table": {"file": TOKENS_FILE, "sha256": hashlib.sha256(tokens_bytes).hexdigest(),
                        "lean_githash": tt.get("lean_githash"), "n_global": len(tt["global"]),
                        "n_scoped_namespaces": len(tt.get("scoped") or {}),
                        "made_by": a.tokens_made_by},
        "population": {"texts": "every ok row's proof, every L0 render whose verdict is exact, alpha "
                                "or alpha_univ (D10), and every term-family stream the view writes "
                                "(targets and slot segments, O1) when the census read them; train split "
                                "only; refused texts excluded",
                       "split": cdoc.get("split"), "term_streams": cdoc.get("term_streams"), **n, "census": {"texts_sha256": sha256_file(texts),
                                                              "argv": cdoc.get("argv")}},
        "rule": rule.as_dict(),
        "base": {"n": len(keys), "by_class": class_counts(cls_of)},
        "V_rule": "2048, or 2560 if the base exceeds 1536 rows (plan, Phase 5; pre-registered)",
        "V": V,
        "n_merges": V - len(keys),
        "specials": list(SPECIAL_TOKENS),
        "self_id": keys.index(SELF_KEY),
        "hole_id": -1,
        "merge_view": {"name_char": "P", "pua_base": "U+F0000", "max_token_length": 16,
                       "pre_tokenizer": "T2L: a name next to a name, and every layout symbol, isolated"},
    }
    files = {SYMBOLS_FILE: (out / SYMBOLS_FILE).read_bytes(), TOKENS_FILE: tokens_bytes}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (out / CARD_FILE).write_text(json.dumps(card, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"base": card["base"], "V": V, "n_merges": card["n_merges"], **n}, indent=1))
    return 0


# ══ the fit text and the merges ═══════════════════════════════════════════════════════════════════


def _stream_renders(args) -> list[tuple[str, str, Any]]:
    """One chunk of renders: `(where, split, payload)` for each served print, where payload is the
    merge view (stage `streams`) or the measurement record (stage `measure`)."""
    lo, hi = args
    tok = _G["tok"]
    mods = _G["mods"]
    job = _G["job"]
    out = []
    for _kind, r in _render_items(lo, hi):
        if r.get("text") is None:
            continue
        split = split_of_const(r["c"], row=False)
        rec = {"s": "render", "L": r["level"], "v": r["status"], "p": split}
        if job == "streams" and not (split == "train" and served(rec)):
            continue
        refs = [(s0, e0, c, k) for s0, e0, k, c, _p in r["spans"] if c is not None]
        locs = [(s0, e0, "".join(str(p) for _k, p in name)) for s0, e0, _i, name, _pp in r["locals"]]
        out.append(_one(tok, job, f"c{r['c']}:{r['form']}", split, rec, r["text"], refs, locs, (), None, "print"))
    return [x for x in out if x is not None]


def _stream_proofs(modules: list[str]) -> list[tuple[str, str, Any]]:
    db = _open(_G["db_path"])
    tok = _G["tok"]
    names = _G["names"]
    stmt_locals = _G["stmt_locals"]
    job = _G["job"]
    out = []
    for t in _rows_of(db, set(modules)):
        split = split_of_const(t["c"], row=True) if _G.get("view_splits") is not None else \
            ("held" if held_out(t["module"]) else "train")
        if job == "streams" and split != "train":
            continue
        rec = {"s": "proof", "p": split, "c": t["c"], "m": t["module"]}
        try:
            text, refs, locs, tactics, ns = proof_inputs(db, t, names, stmt_locals, tok.table)
            if job == "measure":
                rec["opens"] = sorted(_G["opens_of"](db, t))
        except Exception as e:  # noqa: BLE001
            if job == "measure":
                out.append((f"row{t['row']}", split, {**rec, "r": "reader:" + type(e).__name__}))
            continue
        out.append(_one(tok, job, f"row{t['row']}", split, rec, text, refs, locs, ns, tactics, "proof"))
    return [x for x in out if x is not None]


def _one(tok, job, where, split, rec, text, refs, locs, ns, tactics, kind):
    from scmd.data.compliance import comment_spans
    from scmd.tok.cst.encode import EncodeRefusal, merge_view
    try:
        sym = tok.symbolise(text, refs, locs, scopes=ns, tactics=tactics, kind=kind)
        if job == "streams":
            view, _fill = merge_view(sym, tok.alphabet, dynamic_locals=getattr(tok, "dynamic_locals", False))
            return (where, split, (view, len(comment_spans(text))))
        return (where, split, _G["measure_one"](tok, rec, text, sym, tactics))
    except SymbolRefusal as e:
        return None if job == "streams" else (where, split, {**rec, "r": e.reason})
    except EncodeRefusal as e:
        return None if job == "streams" else (where, split, {**rec, "r": e.reason, "d": e.detail})


def _load_for_streams(a, tok) -> None:
    _G.update(db_path=a.db, tok=tok, job=a.cmd)
    names, mods = _names(a.db)
    _G.update(names=names, mods=mods)


def cmd_streams(a) -> int:
    """The fit text: every served train text's merge view, one per line, in a fixed order (sorted by
    where it came from), written with its sha256. Texts the base refuses are not in it."""
    from scmd.tok.cst.tokenizer import Cst2k
    t0 = time.time()
    tok = Cst2k.base(a.artifact)
    _load_for_streams(a, tok)
    ctx = mp.get_context("fork")
    rpath = Path(a.db) / "text" / "renders.jsonl"
    size = rpath.stat().st_size
    step = max(1, size // (a.workers * 16))
    chunks = [(lo, min(size, lo + step)) for lo in range(0, size, step)]
    got: list[tuple[str, str, str]] = []
    with ctx.Pool(a.workers) as pool:
        for part in pool.imap_unordered(_stream_renders, chunks):
            got.extend(part)
    print(f"render streams {len(got)} {time.time() - t0:.0f}s", flush=True)
    stmt = json.loads((Path(a.census) / "stmt_locals.json").read_text()) if (Path(a.census) / "stmt_locals.json").is_file() else None
    _G["stmt_locals"] = {int(k): tuple(v) for k, v in (stmt or {}).items()}
    _G["row_offsets"] = _row_offsets(Path(a.db) / "text" / "rows.jsonl")
    modules = sorted(_G["row_offsets"])
    groups = [modules[i::a.workers * 8] for i in range(a.workers * 8)]
    with ctx.Pool(a.workers) as pool:
        for part in pool.imap_unordered(_stream_proofs, groups):
            got.extend(part)
    got.sort(key=lambda x: x[0])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    n_comment = 0
    with open(out / "fit_text.txt", "w", encoding="utf-8") as fh:
        for _w, _s, (view, nc) in got:
            if nc:
                n_comment += 1                     # never written: Article 13
                continue
            fh.write(view + "\n")
            h.update(view.encode("utf-8") + b"\n")
    doc = {"n_texts": len(got) - n_comment, "sha256": h.hexdigest(), "artifact": str(a.artifact),
           "base_tokenizer_id": tok.tokenizer_id, "comment_free_checked": len(got),
           "texts_with_a_comment": n_comment,
           "population": {"texts": "every ok row's proof, and every L0 render whose verdict is exact, "
                                   "alpha or alpha_univ (D10); train split; texts the base refuses excluded",
                          "split": split_spec(), "database": a.db},
           "elapsed_s": round(time.time() - t0, 1), "argv": sys.argv}
    (out / "fit_text.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(doc), flush=True)
    return 0


# ══ the measure stage: the certification figures ══════════════════════════════════════════════════

#: Tactic records that are not a tactic of their own for span alignment: wrappers, sequences, rule
#: elements and token nodes. What stays is what S5 aligned: each tactic, `· tac` blocks included.
_NOT_A_TACTIC = frozenset({"null", "by", "Lean.Parser.Term.byTactic", "Lean.Parser.Term.byTactic'",
                           "Lean.Parser.Tactic.tacticSeq", "Lean.Parser.Tactic.tacticSeq1Indented",
                           "Lean.Parser.Tactic.tacticSeqBracketed", "Lean.cdotTk"})


def _antichain(spans):
    """The outermost spans, deduplicated (S5's `antichain`), sorted."""
    out, reach = [], -1
    for a, b in sorted(set(spans), key=lambda x: (x[0], -x[1])):
        if b <= reach:
            continue
        out.append((a, b))
        reach = b
    return out


def alignment(sym, units, tactics) -> tuple[int, int, int]:
    """`(n_spans, n_aligned, n_separable)` for one proof. A tactic span is ALIGNED when no token's
    content crosses either end: a token's content runs from its first to its last symbol that is
    not whitespace (a space, a break or a glue may sit at either edge of a token, which generalises
    S5's leading-space leniency to a BPE that merges a space on either side). A span is SEPARABLE
    when no token's content reaches into it and into another span of the antichain."""
    import bisect
    ws = ("_", "l", "g")
    ext = []
    for a, b in units:
        idx = [i for i in range(a, b) if sym.keys[i][0] not in ws]
        if idx:
            ext.append((sym.offs[idx[0]][0], sym.offs[idx[-1]][1]))
    ext.sort()
    starts = [x for x, _ in ext]
    spans = _antichain([(s, e) for s, e, k in tactics
                        if k not in _NOT_A_TACTIC and not k.startswith("«") and e > s])
    n_al = 0
    ranges = []
    for s, e in spans:
        ok = True
        for p in (s, e):
            k = bisect.bisect_left(starts, p) - 1          # last token starting before p
            if k >= 0 and ext[k][0] < p < ext[k][1]:
                ok = False
        n_al += ok
        lo = bisect.bisect_right([y for _, y in ext], s)    # first token ending after s
        hi = bisect.bisect_left(starts, e)                  # one past the last token starting before e
        ranges.append((lo, hi))
    bad = set()
    for i in range(len(ranges) - 1):
        if ranges[i][1] > ranges[i + 1][0]:
            bad.update((i, i + 1))
    return len(spans), n_al, len(spans) - len(bad)


def _measure_one(tok, rec: dict[str, Any], text: str, sym, tactics) -> dict[str, Any]:
    """Every certification figure for one text that symbolised (`cmd_measure`)."""
    from scmd.common.schemas import UNK_ID
    from scmd.data import compliance
    from scmd.data.compliance import POINTER_SENTINEL, RowView
    from scmd.tok.cst.encode import merge_parts, unit_ranges
    from scmd.tok.cst.symbols import render_spans
    ids, holes = tok.encode(sym)
    view = tok.merge_view(sym)
    parts = merge_parts(view, tok.alphabet, tok.merges)
    hf = _G["hf"].encode(view).tokens
    out = dict(rec)
    out.update(n_base=len(sym.keys), n_fit=len(ids), n_holes=len(holes),
               unk=sum(1 for i in ids if i == UNK_ID),
               rt=tok.decode(ids, sym.hole_text) == text,
               parity=list(hf) == parts,
               n_ms16k=len(_G["ms16k"].encode(text)))
    if tactics:
        out["al"] = alignment(sym, unit_ranges(parts), tactics)
    # Article 1(c)'s instrument (NC-11): every name a sentinel, then Article 1's resolver reads what
    # is left. Each hit is attributed to the symbol it lands on (`spelled_classes`).
    sent, spans = render_spans(sym.keys, [POINTER_SENTINEL] * len(sym.holes))
    if rec["s"] == "proof":
        name = _G["names"][rec["c"]]
        v = RowView(row=-1, name=name, module=rec.get("m", ""), source_name="", target="", proof=sent,
                    n_pointers=len(holes), opens=tuple(rec.get("opens", ())))
    else:
        v = RowView(row=-1, name="", module="", source_name="", target=sent, proof="",
                    n_pointers=len(holes))
    th, ph, _self = compliance._spelled(v, _G["universe"], frozenset(), (None, None))
    hits = []
    for tok_text, const, start in th + ph:
        hits.append((tok_text, const, spelled_class(sym, spans, start)))
    if hits:
        out["spelled"] = hits[:8]
        out["n_spelled"] = dict(collections.Counter(c for _t, _k, c in hits))
    out.pop("opens", None)
    return out


def _measure_term(tok, where: str, split: str, syms: list[str]) -> dict[str, Any]:
    """Every certification figure for one term-family stream (O1): the round trip is symbols -> ids
    -> symbols (a term stream has no Lean text; its text is its symbols spaced), and the spelled-name
    check reads that text with every hole a sentinel."""
    from scmd.common.schemas import UNK_ID
    from scmd.data import compliance
    from scmd.data.compliance import POINTER_SENTINEL, RowView
    from scmd.tok.cst.encode import EncodeRefusal, merge_parts
    rec: dict[str, Any] = {"s": "term", "p": split}
    try:
        sym = tok.symbolise_term(syms)
        ids, holes = tok.encode(sym)
    except SymbolRefusal as e:
        return {**rec, "r": e.reason}
    except EncodeRefusal as e:
        return {**rec, "r": e.reason, "d": e.detail}
    view = tok.merge_view(sym)
    parts = merge_parts(view, tok.alphabet, tok.merges)
    hf = _G["hf"].encode(view).tokens
    back = tok.decode_term(ids)
    text = " ".join(syms)
    out = dict(rec)
    out.update(n_base=len(sym.keys), n_fit=len(ids), n_holes=len(holes),
               unk=sum(1 for i in ids if i == UNK_ID), rt=back == list(syms), parity=list(hf) == parts,
               n_ms16k=len(_G["ms16k"].encode(text)))
    # Article 1(c)'s resolver over the stream's text, every hole a sentinel and every keyword its bare
    # `%` (the resolver's lexer would read `%lam`'s `lam` as an identifier; a keyword is grammar, and
    # the 23 of them are the closed class `scmd.tok.cst.term` admits); each hit is attributed to the
    # term symbol it lands on
    from scmd.tok.cst.term import annotation_keys
    pieces, spans, pos = [], [], 0
    hits_ann = []
    for k, x in enumerate(syms):
        t = POINTER_SENTINEL if x == "P" else "%" if x.startswith("%") else x
        if k and syms[k - 1] == "%mdata":
            # an annotation payload is one row; its words are annotation keys, each checked against
            # every constant's name here, and the payload is written as `%` for the resolver
            hits_ann += [(key, key, "annotation") for key in (annotation_keys(x) or ()) if key in _G["name_set"]]
            t = "%"
        spans.append((pos, pos + len(t)))
        pieces.append(t)
        pos += len(t) + 1
    v = RowView(row=-1, name="", module="", source_name="", target=" ".join(pieces), proof="",
                n_pointers=len(holes))
    th, ph, _self = compliance._spelled(v, _G["universe"], frozenset(), (None, None))
    hits = list(hits_ann)
    import bisect
    starts = [a for a, _b in spans]
    for tok_text, const, start in th + ph:
        k = bisect.bisect_right(starts, start) - 1
        x = syms[k] if 0 <= k < len(syms) and spans[k][0] <= start < spans[k][1] else None
        cls = ("space" if x is None else "hole" if x == "P" else "term_keyword" if x.startswith("%")
               else "local" if x[:1] in ("x", "h") else "numeral" if x.isdigit() else
               "universe" if x[:1] == "u" else "token")
        hits.append((tok_text, const, cls))
    if hits:
        out["spelled"] = hits[:8]
        out["n_spelled"] = dict(collections.Counter(c for _t, _k, c in hits))
    return out


def _measure_terms(args) -> list[tuple[str, str, dict[str, Any]]]:
    lines, = args
    tok = _G["tok"]
    out = []
    for line in lines:
        d = json.loads(line)
        kind, _, rest = d["where"].partition(":")
        split = (split_of_const(int(rest), row=True) if (kind == "target" and _G.get("view_splits") is not None)
                 else "train")
        out.append((d["where"], split, _measure_term(tok, d["where"], split, d["symbols"])))
    return out


#: A spelled-name hit on one of these is not a constant in the stream: a token of Lean's table
#: (Article 1(c)'s lexer has no table and splits `[X]` or `log⁺`), a tactic name at a tactic head
#: (Article 1(a): "only tactic names … may be memorised"), and D6's declared label vocabulary
#: (labels, named arguments, goal tags, options: "not constants; they stay text").
SPELLED_EXEMPT = {"token": "a token of Lean's table, not an identifier",
                  "notation_token": "a scoped notation token of Lean's table, tagged notation by the "
                                    "database, in a print's root scope (D2: notation stays syntax)",
                  "tactic": "a tactic name at a tactic head (Article 1(a))",
                  "local": "a canonical local of the binder table (Article 4)",
                  "label": "D6", "named_arg": "D6", "case": "D6", "option": "D6"}


def spelled_class(sym, spans, start: int) -> str:
    """What the stream holds where Article 1's resolver found a name: `token`, a word's class, `local`,
    `hole` (the sentinel), or `space`."""
    import bisect
    k = bisect.bisect_right([a for a, _b in spans], start) - 1
    if k < 0 or not (spans[k][0] <= start < spans[k][1]):
        return "space"
    key = sym.keys[k]
    if key[0] == "s":
        cls = sym.word_class.get(k, "token")
        if cls == "notation" and key[1:] in _G.get("scoped_words", ()):
            return "notation_token"
        return cls
    return {"P": "hole", "x": "local", "n": "numeral"}.get(key[0], "space")


def _measure_init(a) -> None:
    from tokenizers import Tokenizer
    from scmd.lean.ambient import NameUniverse
    from scmd.tok.artifacts import TOKENIZER_FILE
    from scmd.tok.cst.tokenizer import Cst2k
    from scmd.tok.pure import PureTokenizer
    tok = Cst2k.load(a.artifact)
    _load_for_streams(a, tok)
    _G["hf"] = Tokenizer.from_file(str(Path(a.artifact) / TOKENIZER_FILE))
    _G["ms16k"] = PureTokenizer.from_artifact("ms16k")
    _G["universe"] = NameUniverse(modules=dict(zip(_G["names"], _G["mods"])), protected=frozenset(),
                                  private_modules={})
    _G["measure_one"] = _measure_one
    _G["opens_of"] = _opens_of
    _G["scoped_words"] = tok.table.scoped_words()
    _G["name_set"] = frozenset(_G["names"])


def cmd_measure(a) -> int:
    """Every text of the release (every render with text, every `ok` proof), and with
    `--term-streams` every term-family stream a view writes, through the FITTED
    tokenizer: refusals by reason, the byte-exact round trip text -> symbols -> ids -> text,
    `<unk>`, HF/pure parity, span alignment, spelled constants (NC-11), and lengths against the base
    and against ms16k. Writes `texts.jsonl` (one record per text) and `measurements.json`."""
    t0 = time.time()
    load_view_splits(a.view_splits)
    _measure_init(a)
    stmt = json.loads((Path(a.census) / "stmt_locals.json").read_text())
    _G["stmt_locals"] = {int(k): tuple(v) for k, v in stmt.items()}
    _G["row_offsets"] = _row_offsets(Path(a.db) / "text" / "rows.jsonl")
    ctx = mp.get_context("fork")
    rpath = Path(a.db) / "text" / "renders.jsonl"
    size = rpath.stat().st_size
    step = max(1, size // (a.workers * 16))
    chunks = [(lo, min(size, lo + step)) for lo in range(0, size, step)]
    modules = sorted(_G["row_offsets"])
    groups = [modules[i::a.workers * 8] for i in range(a.workers * 8)]
    if a.limit:
        chunks, groups = chunks[:a.limit], groups[:a.limit]
    term_chunks: list[tuple[list[str]]] = []
    if a.term_streams:
        with open(a.term_streams, encoding="utf-8") as fh:
            buf: list[str] = []
            for line in fh:
                buf.append(line)
                if len(buf) == 2000:
                    term_chunks.append((buf,))
                    buf = []
            if buf:
                term_chunks.append((buf,))
        if a.limit:
            term_chunks = term_chunks[:a.limit]
    # Records go to a spool on disk as they arrive and into a `MeasureAcc`; the parent never holds
    # them (the list it used to hold passed 48 GB on the full v6a release). `texts.jsonl` keeps its
    # order, sorted by `w`, through a stable external sort keyed on `w` alone.
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    acc = MeasureAcc()
    spool = out / "texts.spool"
    with open(spool, "w", encoding="utf-8") as sp, ctx.Pool(a.workers) as pool:
        def take(part) -> None:
            for w, _sp, r in part:
                if "\t" in w or "\n" in w:
                    raise ValueError(f"a text key the spool cannot carry: {w!r}")
                rec = {"w": w, **r}
                acc.add(rec)
                sp.write(w + "\t" + json.dumps(rec, ensure_ascii=False) + "\n")
        for k, part in enumerate(pool.imap_unordered(_measure_terms, term_chunks)):
            take(part)
            if k % 8 == 0:
                print(f"  term streams {k + 1}/{len(term_chunks)} {time.time() - t0:.0f}s", flush=True)
        for k, part in enumerate(pool.imap_unordered(_stream_renders, chunks)):
            take(part)
            if k % 32 == 0:
                print(f"  renders {k + 1}/{len(chunks)} {time.time() - t0:.0f}s", flush=True)
        for k, part in enumerate(pool.imap_unordered(_stream_proofs, groups)):
            take(part)
            if k % 16 == 0:
                print(f"  proofs {k + 1}/{len(groups)} {time.time() - t0:.0f}s", flush=True)
    sort_spool(spool, out / "texts.jsonl")
    spool.unlink()
    doc = summarise_measure(acc, a)
    doc["elapsed_s"] = round(time.time() - t0, 1)
    doc["argv"] = sys.argv
    doc["fit_text"] = a.fit_text
    doc["term_streams"] = a.term_streams or None
    doc["split"] = split_spec()
    (out / "measurements.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(doc["rows"], indent=1, ensure_ascii=False))
    return 0


def sha256_file(path: Path, block: int = 1 << 24) -> str:
    """A file's sha256 read in 16 MB blocks. The v6 fit text is 50 GB: `read_bytes()` on it is what
    killed `measure` at its summary step once the records stopped doing so first."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(block):
            h.update(chunk)
    return h.hexdigest()


def sort_spool(spool: Path, dest: Path) -> None:
    """`w<TAB>json` lines -> the json lines, ordered by `w` as Python orders str (C-locale byte order
    of UTF-8 is code-point order), stable, on disk (`sort -T` beside the spool)."""
    import subprocess
    env = {**os.environ, "LC_ALL": "C"}
    srt = subprocess.Popen(["sort", "-s", "-t", "\t", "-k1,1", "-S", "1G", "-T", str(spool.parent),
                            str(spool)], stdout=subprocess.PIPE, env=env)
    with open(dest, "w", encoding="utf-8") as fh:
        assert srt.stdout is not None
        for line in srt.stdout:
            fh.write(line.decode("utf-8").split("\t", 1)[1])
    if srt.wait() != 0:
        raise RuntimeError(f"sort failed on {spool}: rc {srt.returncode}")


def _q(xs: list[float], f: float) -> float:
    ys = sorted(xs)
    return ys[min(len(ys) - 1, int(f * len(ys)))] if ys else 0


#: The length populations `summarise_measure` reports, in its order.
_LENGTH_PICKS = (("statement", lambda r: r["s"] == "render" and r["w"].endswith(":stmt")),
                 ("signature", lambda r: r["s"] == "render" and r["w"].endswith(":sig")),
                 ("proof", lambda r: r["s"] == "proof"),
                 ("term_target", lambda r: r["s"] == "term" and r["w"].startswith("target:")),
                 ("term_slot", lambda r: r["s"] == "term" and r["w"].startswith("slot:")))


class MeasureAcc:
    """`summarise_measure`'s inputs, accumulated one record at a time. On the full v6a release the
    list of every record took `cmd_measure`'s parent past its 48 GB cap (2026-10-21, rc 143), so the
    parent now keeps counters and three int arrays per length population, never the records."""

    def __init__(self) -> None:
        from array import array
        self.n_texts = self.n_enc = self.n_rt = self.n_par = self.unk = 0
        self.n_spans = self.n_al = self.n_sep = 0
        self.ref: collections.Counter = collections.Counter()
        self.by_cls: collections.Counter = collections.Counter()
        self.by_cls_served: collections.Counter = collections.Counter()
        self.stream_n: collections.Counter = collections.Counter()
        self.stream_rt: collections.Counter = collections.Counter()
        self.lengths = {(name, pop): {k: array("q") for k in ("n_fit", "n_base", "n_ms16k")}
                        for name, _pick in _LENGTH_PICKS for pop in ("served", "held_served")}

    def add(self, r: dict[str, Any]) -> None:
        self.n_texts += 1
        if "r" in r:
            self.ref[(r["s"], r["r"])] += 1
            return
        self.n_enc += 1
        self.n_rt += bool(r["rt"])
        self.n_par += bool(r["parity"])
        self.unk += r["unk"]
        self.stream_n[r["s"]] += 1
        self.stream_rt[r["s"]] += bool(r["rt"])
        sv = served(r)
        for c, n in (r.get("n_spelled") or {}).items():
            self.by_cls[c] += n
            if sv:
                self.by_cls_served[c] += n
        if "al" in r:
            x = r["al"]
            self.n_spans += x[0]
            self.n_al += x[1]
            self.n_sep += x[2]
        if not sv:
            return
        for name, pick in _LENGTH_PICKS:
            if not pick(r):
                continue
            for pop in ("served", "held_served"):
                if pop == "served" or r["p"] == "held":
                    arrs = self.lengths[(name, pop)]
                    for k, arr in arrs.items():
                        arr.append(r[k])


def summarise_measure(recs, a) -> dict[str, Any]:
    """The `[S43e]` cst2k rows (doc/v5e-S43e-draft-2026-10-04.md) and the report-only figures, from
    the per-text records or from a `MeasureAcc` already fed them."""
    from scmd.data.compliance import tokenizer_fit_violation
    from scmd.tok.artifacts import CARD_FILE
    if isinstance(recs, MeasureAcc):
        acc = recs
    else:
        acc = MeasureAcc()
        for r in recs:
            acc.add(r)
    card = json.loads((Path(a.artifact) / CARD_FILE).read_text(encoding="utf-8"))
    n_enc, ref, n_rt, n_par, unk = acc.n_enc, acc.ref, acc.n_rt, acc.n_par, acc.unk
    by_cls, by_cls_served = acc.by_cls, acc.by_cls_served
    spelled = sum(n for c, n in by_cls.items() if c not in SPELLED_EXEMPT)
    sp_served = sum(n for c, n in by_cls_served.items() if c not in SPELLED_EXEMPT)
    n_spans, n_al, n_sep = acc.n_spans, acc.n_al, acc.n_sep
    # the fit text: its record re-derives (Article 13(a)2)
    ft = card.get("fit_text") or {}
    fit_path = Path(a.fit_text) if a.fit_text else None
    sha_ok = False
    if fit_path is not None and fit_path.is_file():
        sha_ok = sha256_file(fit_path) == ft.get("sha256")
    certified = (tokenizer_fit_violation(card) is None and sha_ok
                 and ft.get("comment_free_checked") == ft.get("n_texts"))
    lengths: dict[str, Any] = {}
    for name, _pick in _LENGTH_PICKS:
        for pop in ("served", "held_served"):
            arrs = acc.lengths[(name, pop)]
            if not arrs["n_fit"]:
                continue
            row = {"n": len(arrs["n_fit"])}
            for k in ("n_fit", "n_base", "n_ms16k"):
                v = list(arrs[k])
                row[k] = {"p50": _q(v, .5), "p90": _q(v, .9), "p99": _q(v, .99), "max": max(v),
                          "sum": sum(v)}
            row["fit_over_base"] = row["n_fit"]["sum"] / row["n_base"]["sum"]
            row["fit_over_ms16k"] = row["n_fit"]["sum"] / row["n_ms16k"]["sum"]
            row["median_fit_over_ms16k"] = _q([f / max(1, m) for f, m in zip(arrs["n_fit"], arrs["n_ms16k"])], .5)
            lengths[f"{name}.{pop}"] = row
    src = f"tools/measure/cst2k_release.py measure; artifact {card.get('tokenizer_id', '')[:16]}"
    rows = [
        {"key": "v5e.cst2k_round_trip_frac", "measured": n_rt / n_enc if n_enc else 0.0, "target": 1.0,
         "op": "==", "n": n_enc, "source": src,
         "detail": "byte-exact text -> symbols -> ids -> text, every text the tokenizer encodes "
                   "(every render with text, every ok proof; refusals counted apart); a term-family "
                   "stream: symbols -> ids -> symbols, identical",
         "by_stream": {st: {"n": acc.stream_n[st], "round_trip": acc.stream_rt[st]}
                       for st in sorted(acc.stream_n)}},
        {"key": "v5e.cst2k_unk", "measured": unk, "target": 0, "op": "==", "source": src,
         "detail": "<unk> ids emitted; a symbol outside the base refuses its text instead",
         "refusals": {f"{s}:{r}": n for (s, r), n in sorted(ref.items())}},
        {"key": "v5e.cst2k_spelled_constants", "measured": spelled, "target": 0, "op": "==",
         "source": src + "; Article 1(c)'s resolver (scmd.data.compliance) on the decoded text, every "
                         "name a sentinel, each hit attributed to the symbol it lands on",
         "served_only": sp_served, "hits_by_class": dict(by_cls), "exempt": SPELLED_EXEMPT},
        {"key": "v5e.cst2k_span_alignment_frac", "measured": n_al / n_spans if n_spans else 1.0,
         "target": 0.995, "op": ">=", "n_spans": n_spans, "source": src,
         "separable_frac": n_sep / n_spans if n_spans else 1.0},
        {"key": "v5e.cst2k_pure_parity", "measured": n_par == n_enc, "frac": n_par / n_enc if n_enc else 0.0,
         "target": True, "op": "==", "source": src + "; HF tokenizers vs scmd.tok.cst.encode, token for token"},
        {"key": "v5e.cst2k_fit_text_certified", "measured": certified, "target": True, "op": "==",
         "source": src, "detail": {"violation": tokenizer_fit_violation(card), "sha256_rederived": sha_ok,
                                   "comment_free_checked": ft.get("comment_free_checked"),
                                   "n_texts": ft.get("n_texts")}},
        {"key": "v5e.V", "measured": card.get("V"), "report_only": True, "source": src,
         "base": card.get("base", {}).get("n"), "n_merges": card.get("n_merges")},
    ]
    for r in rows:
        if r.get("report_only"):
            r["verdict"] = "REPORT"
        elif r["op"] == ">=":
            r["verdict"] = "PASS" if r["measured"] >= r["target"] else "FAIL"
        else:
            r["verdict"] = "PASS" if r["measured"] == r["target"] else "FAIL"
    return {"rows": rows, "lengths": lengths, "n_texts": acc.n_texts, "n_encoded": n_enc,
            "tokenizer_id": card.get("tokenizer_id"), "stage": card.get("stage"),
            "database_id": card.get("database", {}).get("database_id")}


def cmd_fit(a) -> int:
    """The merges, fit on a fit text (`streams`' output, or the view's): `scmd.tok.cst.fit.main`."""
    from scmd.tok.cst.fit import main as fit_main
    return fit_main(["--fit-text", a.fit_text, "--base", a.base, "--out", a.out])


def cmd_floors(a) -> int:
    """The word floor's trade-off, on a census: for each floor, the base size, V by the pre-registered
    rule, and the served texts a base of that floor refuses (`undeclared_word` and its kin), by stream
    and by the class that refuses them. Writes `floors.json` beside the census."""
    from scmd.tok.cst.fit import BaseRule, Census, base_symbols
    from scmd.tok.cst.tokenizer import v_rule
    recs = []
    with open(Path(a.census) / "texts.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if served(r):
                recs.append(r)
    cen = Census()
    for r in recs:
        if r["p"] == "train" and "r" not in r:
            cen.add(r["S"], r["W"], r["X"], r["num"], r.get("T", ()))
    out = {}
    for F in a.floors:
        keys, cls_of = base_symbols(cen, BaseRule(word_floor=F))
        have = set(keys)
        by = collections.Counter()
        texts = collections.Counter()
        for r in recs:
            if "r" in r:
                continue
            miss = set()
            for t in r["S"]:
                if SYNTAX + t not in have:
                    miss.add("token")
            for cls, ws in r["W"].items():
                if any(SYNTAX + w not in have for w in ws):
                    miss.add(cls)
            if any(LOCAL + x not in have for x in r["X"]):
                miss.add("local")
            if any(NUMERAL + c not in have for c in r["num"]):
                miss.add("numeral")
            for m in miss:
                by[(r["s"], r["p"], m)] += 1
            if miss:
                texts[(r["s"], r["p"])] += 1
        out[str(F)] = {"base": len(keys), "V": v_rule(len(keys)),
                       "merges": v_rule(len(keys)) - len(keys) if len(keys) < v_rule(len(keys)) else None,
                       "refused_texts": {f"{s}.{p}": n for (s, p), n in sorted(texts.items())},
                       "refused_by_class": {f"{s}.{p}.{c}": n for (s, p, c), n in sorted(by.items())}}
        print(F, out[str(F)]["base"], out[str(F)]["V"], dict(texts), flush=True)
    n = collections.Counter((r["s"], r["p"]) for r in recs)
    doc = {"served_texts": {f"{s}.{p}": v for (s, p), v in sorted(n.items())},
           "refused_before_the_base": dict(collections.Counter(f"{r['s']}:{r['r']}" for r in recs if "r" in r)),
           "floors": out}
    (Path(a.census) / "floors.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--db", required=True)
    c.add_argument("--tokens", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--workers", type=int, default=8)
    c.add_argument("--limit-renders", type=int, default=0, help="first N chunks only (a smoke run)")
    c.add_argument("--limit-modules", type=int, default=0)
    c.add_argument("--texts", action="store_true", help="also write texts.jsonl, one line per text")
    c.add_argument("--term-streams", default="", help="a view's term-symbols file (the term family, O1)")
    c.add_argument("--view-splits", default="", help="a view's splits.json: the split of every text")
    c.add_argument("--dynamic-locals", action="store_true",
                   help="A6 (cst2k_v6dv): no per-text local cap, a `where` helper is a local (V-4)")
    b = sub.add_parser("base")
    b.add_argument("--census", required=True, help="a census directory with texts.jsonl")
    b.add_argument("--db", required=True)
    b.add_argument("--tokens", required=True)
    b.add_argument("--out", required=True, help="the artifact directory")
    # Required, never defaulted (WP-M X4-09): a default fitted a different base than the CARD being
    # reproduced records in `rule.word_floor`, with nothing said.
    b.add_argument("--word-floor", type=int, required=True,
                   help="the open-class word floor (BaseRule.word_floor), stated: a shipped CARD "
                        "records the ruled floor as rule.word_floor")
    b.add_argument("--tokens-made-by", default=None,
                   help="how --tokens was produced (tool, commit, imports, Lean version), recorded in "
                        "the CARD as stated; absent records null")
    b.add_argument("--dynamic-locals", action="store_true",
                   help="A6 (cst2k_v6dv): three local placeholder rows instead of the local rows")
    st = sub.add_parser("streams")
    st.add_argument("--db", required=True)
    st.add_argument("--artifact", required=True)
    st.add_argument("--census", required=True, help="the census directory (its stmt_locals.json)")
    st.add_argument("--out", required=True)
    st.add_argument("--workers", type=int, default=8)
    f = sub.add_parser("floors")
    f.add_argument("--census", required=True)
    f.add_argument("--floors", type=int, nargs="+", default=[3, 5, 8, 10, 15, 20, 50])
    fi = sub.add_parser("fit")
    fi.add_argument("--fit-text", required=True, help="fit_text.txt; its fit_text.json beside it")
    fi.add_argument("--base", required=True, help="the base artifact directory")
    fi.add_argument("--out", required=True)
    me = sub.add_parser("measure")
    me.add_argument("--db", required=True)
    me.add_argument("--artifact", required=True, help="a FITTED artifact directory")
    me.add_argument("--census", required=True)
    me.add_argument("--fit-text", default="", help="the fit text the artifact's card certifies")
    me.add_argument("--out", required=True)
    me.add_argument("--workers", type=int, default=8)
    me.add_argument("--limit", type=int, default=0)
    me.add_argument("--term-streams", default="", help="a view's term-symbols file (the term family, O1)")
    me.add_argument("--view-splits", default="", help="a view's splits.json: the split of every text")
    a = ap.parse_args()
    return {"census": cmd_census, "base": cmd_base, "floors": cmd_floors, "streams": cmd_streams,
            "fit": cmd_fit, "measure": cmd_measure}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
