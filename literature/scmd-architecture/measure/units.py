#!/usr/bin/env python
"""Per-row lengths of corpus_v5b in CONSTITUTIONAL units — names count one.

NOT A GATED MEASUREMENT. For every declaration of corpus_v5's records this lexes the statement
(after the declaration's own name) and the proof with the Lean-rules lexer of the small-vocabulary
study, then scores both under that study's 2,025-row vocabulary (`both-T2L-900`): a template token
costs 1 plus one reference token per name it contains. The per-declaration figures are joined to
corpus_v5b's rows BY NAME, which is a measurement convenience and not a corpus operation.

The lexer and the symbol table are NOT copied here. They are read at run time from the branch that
owns them (`origin/tok/v5c-small-vocab`), so this file cannot drift from the study it reproduces.

Run (node1, ~3 min at 12 workers):
    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python units.py
"""
from __future__ import annotations

import importlib.util
import json
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
BRANCH = "origin/tok/v5c-small-vocab"
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
DEPS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/deps.jsonl")
SHARD = Path("/data/scmd/shards/corpus_v5b")
SB = Path("/data/scmd/tok/syntax_budget_v1")
TT = Path("/data/scmd/tok/type_tok_v1")
OUT = Path(__file__).resolve().parent / "out"
WORKERS = 12
MAX_INDENT = 64
P = "P"
_G: dict = {}


def _vendor(tmp: Path) -> None:
    for f in ("syntax_budget.py",):
        src = subprocess.run(["git", "-C", str(REPO), "show", f"{BRANCH}:tools/measure/{f}"],
                             check=True, capture_output=True).stdout
        (tmp / f).write_bytes(src)


def _init(tmp: str) -> None:
    sys.path.insert(0, str(REPO))
    spec = importlib.util.spec_from_file_location("syntax_budget", Path(tmp) / "syntax_budget.py")
    sb = importlib.util.module_from_spec(spec)
    sys.modules["syntax_budget"] = sb
    spec.loader.exec_module(sb)
    sb._init1(json.loads((SB / "token_table.json").read_text()),
              json.loads((SB / "categories.json").read_text()))
    from tokenizers import Tokenizer
    _G["sb"] = sb
    _G["lexer"] = sb._G["lexer"]
    _G["sym"] = json.loads((TT / "symbols.json").read_text())
    tok = Tokenizer.from_file(str(TT / "arms" / "both-T2L-900" / "tokenizer.json"))
    _G["tok"] = tok
    _G["inv"] = {i: t for t, i in tok.get_vocab().items()}


def _encode(lex) -> str:
    sym, parts = _G["sym"], []
    for kind, text, _a, _b in lex:
        if kind == "ident":
            parts.append(P)
        elif kind == "num":
            parts.extend(sym.get(f"#{c}", sym["#."]) for c in text)
        elif kind in ("str", "char"):
            parts.append(sym[f"<{kind}>"])
        elif kind == "unknown":
            parts.append(text)
        else:
            parts.append(sym.get(text, text))
    return "".join(parts)


def _with_layout(src: str, lex):
    out, prev = [], 0
    for x in lex:
        gap = src[prev:x[2]]
        if "\n" in gap and out:
            ind = len(gap) - gap.rfind("\n") - 1
            out.append(("lay", f"↵{min(ind, MAX_INDENT)}", x[2], x[2]))
        out.append(x)
        prev = x[3]
    return out


def _cost(lines: list[str]) -> tuple[list[int], int]:
    """T2L cost per line: tokens + holes. A line the tokenizer cannot cover costs its base."""
    inv, out, dropped = _G["inv"], [], 0
    for enc, ln in zip(_G["tok"].encode_batch(lines), lines):
        toks = [inv[i] for i in enc.ids]
        if sum(len(t) for t in toks) != len(ln):
            out.append(len(ln))
            dropped += 1
            continue
        out.append(len(toks) + sum(t.count(P) for t in toks if t != P))
    return out, dropped


def _chunk(args) -> str:
    lo, hi, k = args
    sb, lx = _G["sb"], _G["lexer"]
    names, stmt, proof, meta = [], [], [], []
    with open(RECORDS, "rb") as fh:
        fh.seek(lo)
        if lo:
            fh.readline()
        while fh.tell() < hi:
            line = fh.readline()
            if not line:
                break
            rec = json.loads(line)
            for d in rec.get("decls") or []:
                s = d.get("stmt_source") or ""
                ls = sb._type_part(sb._classify(s, list(lx.lex(s)), proof=False))
                p = d.get("proof_source") or ""
                lp = _with_layout(p, sb._classify(p, list(lx.lex(p)), proof=True)) if p else []
                names.append(d["full_name"])
                stmt.append(_encode(ls))
                proof.append(_encode(lp))
                meta.append((sum(1 for x in ls if x[0] == "ident"),
                             sum(1 for x in lp if x[0] == "ident"),
                             sum(1 for x in lp if x[0] == "lay")))
    sc, sd = _cost(stmt)
    pc, pd = _cost(proof)
    path = OUT / "units_parts" / f"{k:04d}.npz"
    np.savez(path, names=np.asarray(names, dtype=object),
             stmt_base=np.asarray([len(x) for x in stmt], dtype=np.int32),
             proof_base=np.asarray([len(x) for x in proof], dtype=np.int32),
             stmt_cost=np.asarray(sc, dtype=np.int32), proof_cost=np.asarray(pc, dtype=np.int32),
             meta=np.asarray(meta, dtype=np.int32).reshape(-1, 3),
             dropped=np.asarray([sd, pd]))
    return str(path)


def main() -> None:
    (OUT / "units_parts").mkdir(parents=True, exist_ok=True)
    os.nice(10)
    size = RECORDS.stat().st_size
    n_chunks = WORKERS * 8
    cuts = [size * i // n_chunks for i in range(n_chunks + 1)]
    with tempfile.TemporaryDirectory() as tmp:
        _vendor(Path(tmp))
        with mp.Pool(WORKERS, initializer=_init, initargs=(tmp,)) as pool:
            parts = pool.map(_chunk, [(cuts[i], cuts[i + 1], i) for i in range(n_chunks)],
                             chunksize=1)
    cols = {k: [] for k in ("names", "stmt_base", "proof_base", "stmt_cost", "proof_cost", "meta")}
    dropped = np.zeros(2, dtype=np.int64)
    for p in sorted(parts):
        z = np.load(p, allow_pickle=True)
        for k in cols:
            cols[k].append(z[k])
        dropped += z["dropped"]
    names = np.concatenate(cols["names"])
    sb_, pb_, sc_, pc_ = (np.concatenate(cols[k]).astype(np.int64)
                          for k in ("stmt_base", "proof_base", "stmt_cost", "proof_cost"))
    meta = np.concatenate(cols["meta"]).astype(np.int64)
    first: dict[str, int] = {}
    for i, nm in enumerate(names):
        first.setdefault(nm, i)

    deps: dict[str, list[str]] = {}
    with open(DEPS, encoding="utf-8") as fh:
        for line in fh:
            for d in json.loads(line).get("decls") or []:
                deps.setdefault(d["full_name"], d.get("deps") or [])

    rows = (SHARD / "decls.txt").read_text(encoding="utf-8").split("\n")
    z = np.load(SHARD / "atlas.npz")
    n = z["target_len"].shape[0]
    rows = rows[:n]
    ix = np.asarray([first.get(r, -1) for r in rows], dtype=np.int64)
    ok = ix >= 0
    per = {"t_base": sb_, "t_cost": sc_, "y_base": pb_, "y_cost": pc_,
           "t_names": meta[:, 0], "y_names": meta[:, 1], "y_layout": meta[:, 2]}
    out = {k: np.where(ok, v[ix.clip(min=0)], -1) for k, v in per.items()}
    slot_max = np.zeros(n, dtype=np.int64)
    slot_sum = np.zeros(n, dtype=np.int64)
    n_known = np.zeros(n, dtype=np.int64)
    n_deps = np.zeros(n, dtype=np.int64)
    flat: list[int] = []
    for r, nm in enumerate(rows):
        ds = deps.get(nm, ())
        n_deps[r] = len(ds)
        cs = [int(sc_[first[d]]) for d in ds if d in first]
        if cs:
            slot_max[r], slot_sum[r], n_known[r] = max(cs), sum(cs), len(cs)
            flat.extend(cs)
    np.savez(OUT / "units.npz", joined=ok, slot_max=slot_max, slot_sum=slot_sum,
             n_slots_known=n_known, n_deps=n_deps, slot_flat=np.asarray(flat, dtype=np.int64),
             all_stmt_cost=sc_, all_stmt_base=sb_, **out)
    summary = {"declarations": int(names.size), "distinct_names": len(first),
               "rows": int(n), "rows_joined": int(ok.sum()),
               "lines_the_tokenizer_could_not_cover": {"stmt": int(dropped[0]),
                                                       "proof": int(dropped[1])},
               "ratio_cost_over_base": {"stmt": float(sc_.sum() / sb_.sum()),
                                        "proof": float(pc_.sum() / max(pb_.sum(), 1))},
               "gold_slots_with_a_statement": int(n_known.sum()), "gold_slots": int(n_deps.sum())}
    (OUT / "units.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
