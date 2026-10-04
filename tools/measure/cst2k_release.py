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
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path
from typing import Any, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.tok.cst.lex import TokenTable  # noqa: E402
from scmd.tok.cst.scopes import active_namespaces, inner_opens  # noqa: E402
from scmd.tok.cst.symbols import (LAYOUT, LOCAL, NUMERAL, SYNTAX, SymbolRefusal,  # noqa: E402
                                  render, symbolise)

#: The provisional split (the plan's Phase 5): 10% of MODULES held out by a seeded hash, until the
#: v5e view's own split exists. Recorded in the card so the fit can be redone on the view's.
SPLIT_SEED = 20261004
HELD_PER_MILLE = 100


def held_out(module: str) -> bool:
    h = hashlib.sha256(f"{SPLIT_SEED}:{module}".encode()).digest()
    return int.from_bytes(h[:4], "little") % 1000 < HELD_PER_MILLE


def split_spec() -> dict[str, Any]:
    return {"rule": "sha256(f'{seed}:{module}')[:4] little-endian % 1000 < per_mille -> held",
            "seed": SPLIT_SEED, "held_per_mille": HELD_PER_MILLE, "unit": "module",
            "status": "provisional: replace with the v5e view's train split when it exists"}


# ══ the release ═══════════════════════════════════════════════════════════════════════════════════

_G: dict[str, Any] = {}


def _reader():
    from scmd.data.vendor import scmdb_reader as R
    if "scmdb/5" not in R.FORMATS:
        # the text layer is read by code identical at 3fe533f and at v5e/builder; see the docstring
        R.FORMATS = tuple(R.FORMATS) + ("scmdb/5",)
    return R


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
    locals_ = [(s, e, "".join(p for _k, p in name)) for s, e, _i, name, _prop in r["locals"]]
    return symbolise(r["text"], refs, locals_, matcher=table.matcher(),
                     notation_words=table.scoped_words())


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
    _al, s0, _e0, m, d = db.proof_alignment(t)
    key = (t["module"], d["s"])
    src = _G.get("_src")
    if src is None or src[0] != t["module"]:
        src = (t["module"], _blank(m["src"], m["comments"]))
        _G["_src"] = src
    did = d["regions"].get("declId")
    dname = src[1][did[0]:did[1]].strip() if did else ""
    known = table.scoped.keys()
    ns = active_namespaces(src[1], d["s"], dname, known=known)
    cur = tuple(x for x in ns)          # inner opens resolve against the root and the opened ones
    ns = ns | inner_opens(text, known=known)
    del key, s0, cur
    return text, refs, locs, tactics, ns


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
    if render(sym.keys, sym.hole_text) != text:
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
        split = "held" if held_out(mods[r["c"]]) else "train"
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
            locs = tuple(sorted({"".join(p for _k, p in name) for _s, _e, _i, name, _pp in r["locals"]}))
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
        split = "held" if held_out(t["module"]) else "train"
        where = f"row{t['row']}"
        try:
            text, refs, locs, tactics, ns = proof_inputs(db, t, names, stmt_locals, table)
        except Exception as e:  # noqa: BLE001 — an alignment failure is a row the reader refuses
            tl["refusals"][("proof", "reader:" + type(e).__name__)] += 1
            continue
        for x in ns:
            tl["scoped"][x] += 1
        try:
            sym = symbolise(text, refs, locs, matcher=table.matcher(ns), tactics=tactics)
        except SymbolRefusal as e:
            _tally(tl, "proof", split, text, err=e, where=where, meta={"c": t["c"]})
            continue
        _tally(tl, "proof", split, text, sym, where=where, meta={"c": t["c"]})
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
    table = TokenTable.load(a.tokens)
    _G.update(db_path=a.db, table=table, texts=a.texts)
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
    return rec["s"] == "proof" or (rec.get("L") == 0 and rec.get("v") in IDENTITY)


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
            cen.add(r["S"], r["W"], r["X"], r["num"])
    rule = BaseRule(word_floor=a.word_floor)
    keys, cls_of = base_symbols(cen, rule)
    V = v_rule(len(keys))
    cdoc = json.loads((census_dir / "census.json").read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tokens_bytes = Path(a.tokens).read_bytes()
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
        "database": {"database_id": json.loads((Path(a.db) / "MANIFEST.json").read_text())["database_id"],
                     "corpus": "v5e-mathlibonly", "release": a.db, "format": "scmdb/5",
                     "reader": "scmd/data/vendor/scmdb_reader.py @ scmd-bench 3fe533f, admitted for scmdb/5's text layer"},
        "token_table": {"file": TOKENS_FILE, "sha256": hashlib.sha256(tokens_bytes).hexdigest(),
                        "lean_githash": tt.get("lean_githash"), "n_global": len(tt["global"]),
                        "n_scoped_namespaces": len(tt.get("scoped") or {}),
                        "made_by": "scmd-probe tokens (scmd-bench 4b5e7cf), import Mathlib, v4.33.1"},
        "population": {"texts": "every ok row's proof, and every L0 render whose verdict is exact, alpha "
                                "or alpha_univ (D10); train split only; refused texts excluded",
                       "split": split_spec(), **n, "census": {"texts_sha256": hashlib.sha256(texts.read_bytes()).hexdigest(),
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
        split = "held" if held_out(mods[r["c"]]) else "train"
        rec = {"s": "render", "L": r["level"], "v": r["status"], "p": split}
        if job == "streams" and not (split == "train" and served(rec)):
            continue
        refs = [(s0, e0, c, k) for s0, e0, k, c, _p in r["spans"] if c is not None]
        locs = [(s0, e0, "".join(p for _k, p in name)) for s0, e0, _i, name, _pp in r["locals"]]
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
        split = "held" if held_out(t["module"]) else "train"
        if job == "streams" and split != "train":
            continue
        rec = {"s": "proof", "p": split, "c": t["c"], "stmt": t.get("stmt")}
        try:
            text, refs, locs, tactics, ns = proof_inputs(db, t, names, stmt_locals, tok.table)
        except Exception as e:  # noqa: BLE001
            if job == "measure":
                out.append((f"row{t['row']}", split, {**rec, "r": "reader:" + type(e).__name__}))
            continue
        out.append(_one(tok, job, f"row{t['row']}", split, rec, text, refs, locs, ns, tactics, "proof"))
    return [x for x in out if x is not None]


def _one(tok, job, where, split, rec, text, refs, locs, ns, tactics, kind):
    from scmd.tok.cst.encode import EncodeRefusal, merge_view
    try:
        sym = tok.symbolise(text, refs, locs, scopes=ns, tactics=tactics, kind=kind)
        if job == "streams":
            view, _fill = merge_view(sym, tok.alphabet)
            return (where, split, view)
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
    with open(out / "fit_text.txt", "w", encoding="utf-8") as fh:
        for _w, _s, view in got:
            fh.write(view + "\n")
            h.update(view.encode("utf-8") + b"\n")
    doc = {"n_texts": len(got), "sha256": h.hexdigest(), "artifact": str(a.artifact),
           "base_tokenizer_id": tok.tokenizer_id, "elapsed_s": round(time.time() - t0, 1),
           "argv": sys.argv}
    (out / "fit_text.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(doc), flush=True)
    return 0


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
            cen.add(r["S"], r["W"], r["X"], r["num"])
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
    b = sub.add_parser("base")
    b.add_argument("--census", required=True, help="a census directory with texts.jsonl")
    b.add_argument("--db", required=True)
    b.add_argument("--tokens", required=True)
    b.add_argument("--out", required=True, help="the artifact directory")
    b.add_argument("--word-floor", type=int, default=10)
    st = sub.add_parser("streams")
    st.add_argument("--db", required=True)
    st.add_argument("--artifact", required=True)
    st.add_argument("--census", required=True, help="the census directory (its stmt_locals.json)")
    st.add_argument("--out", required=True)
    st.add_argument("--workers", type=int, default=8)
    f = sub.add_parser("floors")
    f.add_argument("--census", required=True)
    f.add_argument("--floors", type=int, nargs="+", default=[3, 5, 8, 10, 15, 20, 50])
    a = ap.parse_args()
    return {"census": cmd_census, "base": cmd_base, "floors": cmd_floors, "streams": cmd_streams}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
