"""T2 — full-population round trip of corpus_v5c, every emitted row. Analysis, not evidence.

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
      nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t2_fullpop.py

What it does, and why it is INDEPENDENT of the build's label code:
  (1) TARGET and PROOF of all 697,393 rows: decode the shard ids (one layout decode, a marker per
      pointer) and ALIGN against the build's intended source text — `target_text(decl)` for the target,
      `proof_source` for the proof. Every text run must match byte-for-byte; each marker must consume a
      whitespace-free run that is a written form of `deps[j]`. Nothing from `scmd.tok.align` is used.
  (2) SLOTS, all 7,581,162 writes: every slot's ids must equal the premise's rest rendered from
      records.jsonl with the build's semantics (first record carrying pp_type → premise_rest SOURCE;
      else the bank → HYP), encoded as a continuation and cut at lp - name_lp. Cached per premise and
      compared per WRITE, so a slot whose bytes differ across rows is caught too.
  (3) What the build's flattening (`scmd/data/premise.py:147`) does to meaning in targets and slots.
  (4) Truncated slots: which premises, and whether the cut removed the conclusion.
Writes t2_fullpop.json and pickles for t3 (sample decls, non-emitted blocks, needed type records).
Memory ~4-5 GB peak; ~10 min.
"""
import collections, json, pickle, random, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/tokenization")
from common import (SHARD, RECORDS, DEPS, BANK, OUT, ROLE, decode_marked, split_marked, align,
                    classify, comment_spans, flatten_hazards)
from scmd.data.shard import ShardReader
from scmd.data.build import target_text
from scmd.data.premise import premise_rest, HYP, SOURCE, _from_source
from scmd.lean.verify import strip_attributes
from scmd.lean.hypo import load_bank
from scmd.tok.corpus import load_deps_by_module
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC, LEAD
from scmd.tok.hf import LeanTokenizer

T0 = time.time()
OUTP = Path(OUT)
def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)

r = ShardReader(SHARD, check_geometry=False)
g = r.manifest.geometry
V, REST = g.vocab_size, g.lp - g.name_lp
assert r.manifest.corpus_id.startswith("d8edcd7502f2560e")
n = len(r)
tok = PureTokenizer.from_artifact("ms16k")
inv = tok._inv
hf = LeanTokenizer.from_artifact("ms16k")
z = np.load(Path(SHARD) / "atlas.npz")
role = z["role"].astype(np.int64)
ords = r.decl_ords()
ord2row = {int(o): i for i, o in enumerate(ords.tolist())}
assert len(ord2row) == n

# the stratified sample for t3 (exact re-derivation): 4,000 per role, seed 13013
rng = np.random.default_rng(13013)
SAMPLE = set()
for rk in ROLE:
    idx = np.flatnonzero(role == rk)
    SAMPLE.update(int(x) for x in rng.choice(idx, size=min(4000, idx.size), replace=False))
log("sample", len(SAMPLE))

deps_by_key = load_deps_by_module(DEPS)
log("deps_by_key", len(deps_by_key))

TO, TA = r._o["target"], r._a["target"]
PO, PA = r._o["proof"], r._a["proof"]
row_key = [None] * n
stats = {rn: collections.Counter() for rn in ROLE.values()}
mclass = {("target", rn): collections.Counter() for rn in ROLE.values()}
mclass.update({("proof", rn): collections.Counter() for rn in ROLE.values()})
fails = []
other_ex = collections.defaultdict(list)
haz_tgt = {rn: collections.Counter() for rn in ROLE.values()}
haz_ex = collections.defaultdict(list)
sample_decls, nonemitted = {}, []
files_by_name = collections.defaultdict(set)
KEEP = ("full_name", "module", "file", "stmt_source", "proof_source", "pp_type", "spans", "char_end",
        "char_start", "opens", "keyword", "is_private", "prefix_source", "is_thm", "value_sep")

ordinal = 0
with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        rmod = rec.get("module") or ""
        for d in (rec.get("decls") or ()):
            o = ordinal
            ordinal += 1
            is_block = bool(d.get("is_thm") and d.get("proof_source"))
            if is_block:
                files_by_name[d["full_name"]].add(str(d.get("file") or ""))
            i = ord2row.get(o)
            if i is None:
                if is_block:
                    nonemitted.append({k: d.get(k) for k in KEEP} | {"_ord": o, "_rmod": rmod})
                continue
            name = d["full_name"]
            key = (str(d.get("module") or ""), name)
            row_key[i] = key
            rn = ROLE[int(role[i])]
            st = stats[rn]
            st["rows"] += 1
            deps = deps_by_key.get(key, ())
            if len(deps) != int(r._o["premise_len"][i + 1] - r._o["premise_len"][i]):
                st["deps_len_mismatch"] += 1
            # ── target ──
            tt = target_text(d)
            ids = TA[TO[i]:TO[i + 1]].tolist()
            parts = split_marked(decode_marked(ids, inv, V, CODEC))
            ok, bad, cl, why = align(tt, parts, deps)
            st["target_ok"] += ok
            for j, w, c in cl:
                mclass[("target", rn)][c] += 1
                if c == "other" and len(other_ex[("target", c)]) < 40:
                    other_ex[("target", c)].append((name, w, deps[j] if j < len(deps) else None))
            if not ok and len(fails) < 200:
                fails.append({"stream": "target", "row": i, "decl": name, "why": why, "at": bad,
                              "src": tt[max(0, bad - 60):bad + 60],
                              "dec": "".join(parts[0::2])[max(0, bad - 60):bad + 60]})
            # ── proof ──
            ps = d.get("proof_source") or ""
            ids = PA[PO[i]:PO[i + 1]].tolist()
            parts = split_marked(decode_marked(ids, inv, V, CODEC))
            ok, bad, cl, why = align(ps, parts, deps)
            st["proof_ok"] += ok
            for j, w, c in cl:
                mclass[("proof", rn)][c] += 1
                if c == "other" and len(other_ex[("proof", c)]) < 40:
                    other_ex[("proof", c)].append((name, w, deps[j] if j < len(deps) else None))
            if not ok and len(fails) < 200:
                fails.append({"stream": "proof", "row": i, "decl": name, "why": why, "at": bad,
                              "src": ps[max(0, bad - 60):bad + 60],
                              "dec": "".join(parts[0::2])[max(0, bad - 60):bad + 60]})
            if "\n" in ps:
                st["proof_multiline"] += 1
            # ── what flattening did to the TARGET ──
            stripped = strip_attributes(d.get("stmt_source") or "")
            if "\n" in stripped:
                st["stmt_multiline"] += 1
            h = flatten_hazards(stripped)
            for k2, v2 in h.items():
                if v2:
                    haz_tgt[rn][k2] += 1
                    if len(haz_ex[("target", k2)]) < 8:
                        haz_ex[("target", k2)].append((name, stripped[:400]))
            if i in SAMPLE:
                sample_decls[i] = {k: d.get(k) for k in KEEP} | {"_ord": o, "_rmod": rmod}
log("pass A done", ordinal, "decls;", sum(s["rows"] for s in stats.values()), "rows;",
    len(nonemitted), "non-emitted blocks")
assert all(k is not None for k in row_key)

# ── needed premise names: every dep of every emitted row, + non-emitted blocks' deps ────────────────
need = set()
for key in row_key:
    need.update(deps_by_key.get(key, ()))
for d in nonemitted:
    need.update(deps_by_key.get((str(d.get("module") or ""), d["full_name"]), ()))
log("needed premise names", len(need))
types = {}          # name -> (pp_type, stmt_source, module, keyword, file)
with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            nm = d.get("full_name")
            if nm in need and nm not in types and d.get("pp_type"):
                types[nm] = (d["pp_type"], d.get("stmt_source") or "", d.get("module"),
                             d.get("keyword"), d.get("file"))
bank = {k: v.hyp_type for k, v in load_bank(BANK).items() if k in need}
log("types", len(types), "bank", len(bank))

# ── slot population ─────────────────────────────────────────────────────────────────────────────
PLO, PLA = r._o["premise_len"], np.asarray(r._a["premise_len"], dtype=np.int64)
PRO, PRA = r._o["premise"], r._a["premise"]
exp = {}            # name -> (bytes of expected ids (cut), n_full, rest, via)
slot_st = collections.Counter()
slot_role = {rn: collections.Counter() for rn in ROLE.values()}
slot_fail = []
first_occ = {}      # name -> (row, a, b)
occ_count = collections.Counter()

def expected(nm):
    e = exp.get(nm)
    if e is not None:
        return e
    t = types.get(nm)
    if t is not None:
        pp, src = t[0], t[1]
        via = "record_stmt" if src else "record_pp_via_from_source"
        rest = premise_rest(nm, pp, style=SOURCE, stmt_source=src)
    else:
        via = "bank_hyp"
        rest = premise_rest(nm, bank[nm], style=HYP)
    enc = CODEC.encode(rest)
    assert enc.startswith(LEAD)
    full = hf.encode_codec(enc[len(LEAD):])
    cut = np.asarray(full[:REST], dtype=np.uint16).tobytes()
    e = (cut, len(full), rest, via)
    exp[nm] = e
    return e

for i in range(n):
    deps = deps_by_key.get(row_key[i], ())
    lens = PLA[PLO[i]:PLO[i + 1]]
    a = int(PRO[i])
    rn = ROLE[int(role[i])]
    for j, ln in enumerate(lens.tolist()):
        b = a + ln
        nm = deps[j]
        cut, nfull, rest, via = expected(nm)
        got = PRA[a:b].tobytes()
        slot_st["writes"] += 1
        slot_role[rn]["writes"] += 1
        if got == cut:
            slot_st["ids_equal"] += 1
        else:
            slot_st["ids_differ"] += 1
            if len(slot_fail) < 50:
                slot_fail.append({"row": i, "j": j, "premise": nm, "via": via, "got_len": ln,
                                  "exp_len": min(nfull, REST)})
        if nfull > REST:
            slot_st["writes_cut"] += 1
            slot_role[rn]["writes_cut"] += 1
        elif nfull == REST:
            slot_st["writes_exact_fit_at_cap"] += 1
        occ_count[nm] += 1
        if nm not in first_occ:
            first_occ[nm] = (i, a, b)
        a = b
log("slot writes", slot_st["writes"], "equal", slot_st["ids_equal"])

# ── per DISTINCT premise: decode round trip, render path, flatten hazards, truncation anatomy ──────
dist = collections.Counter()
via_occ = collections.Counter()
haz_slot = collections.Counter()
haz_slot_occ = collections.Counter()
trunc = []
dec_fail = []
ppfs_ex = []

def top_colon(rest: str) -> int:
    """Index of the top-level ':' that opens the conclusion (depth 0 over ([{⦃⟨), else -1."""
    depth = 0
    for k, c in enumerate(rest):
        if c in "([{⦃⟨":
            depth += 1
        elif c in ")]}⦄⟩":
            depth = max(0, depth - 1)
        elif c == ":" and depth == 0 and rest[k + 1:k + 2] in (" ", "") and rest[k - 1:k] in (" ", ""):
            return k
    return -1

for nm, (i, a, b) in first_occ.items():
    cut, nfull, rest, via = exp[nm]
    w = occ_count[nm]
    dist["premises"] += 1
    dist[f"via_{via}"] += 1
    via_occ[via] += w
    ids = PRA[a:b].tolist()
    dec = CODEC.decode(LEAD + "".join(inv[x] for x in ids).replace("▁", " "))
    if nfull <= REST:
        if dec == rest:
            dist["decode_exact"] += 1
        else:
            dist["decode_differs"] += 1
            if len(dec_fail) < 30:
                dec_fail.append((nm, rest[:200], dec[:200]))
    else:
        if rest.startswith(dec):
            dist["cut_decode_is_prefix"] += 1
        else:
            dist["cut_decode_not_prefix"] += 1
            if len(dec_fail) < 30:
                dec_fail.append((nm, rest[:200], dec[:200]))
        col = top_colon(rest)
        kept = len(dec)
        t = types.get(nm)
        trunc.append({"premise": nm, "occ": w, "via": via, "full_tokens": nfull, "rest_chars": len(rest),
                      "kept_chars": kept, "colon_at": col,
                      "conclusion_lost": (col >= 0 and kept <= col), "no_colon": col < 0,
                      "has_assign": ":=" in rest, "has_where": " where " in rest,
                      "keyword": t[3] if t else "bank", "module": t[2] if t else None})
    if via == "record_pp_via_from_source":
        pp = types[nm][0]
        s = " ".join(pp.split())
        first_tok = s.split(" ", 1)[0] if s else ""
        dist["pp_via_from_source"] += 1
        if first_tok and first_tok not in ("{", "(", "[", "⦃", ":") and not first_tok.startswith(("{", "(", "[", "⦃")):
            dist["pp_via_from_source_first_token_deleted"] += 1
            via_occ["pp_first_token_deleted"] += w
            if len(ppfs_ex) < 25:
                ppfs_ex.append((nm, pp[:160], rest[:160], w))
    t = types.get(nm)
    src = strip_attributes(t[1]) if (t and t[1]) else ""
    if src:
        h = flatten_hazards(src)
        for k2, v2 in h.items():
            if v2:
                haz_slot[k2] += 1
                haz_slot_occ[k2] += w
                if len(haz_ex[("slot", k2)]) < 8:
                    haz_ex[("slot", k2)].append((nm, src[:400]))
    if comment_spans(rest):
        dist["rest_has_comment"] += 1
        haz_slot_occ["rest_has_comment"] += w
log("distinct premises", dist["premises"])

tr = collections.Counter()
for t in trunc:
    tr["premises_cut"] += 1
    tr["occ_cut"] += t["occ"]
    tr["conclusion_lost"] += t["conclusion_lost"]
    tr["conclusion_lost_occ"] += t["occ"] * t["conclusion_lost"]
    tr["no_colon"] += t["no_colon"]
    tr["has_assign"] += t["has_assign"]
    tr["has_where"] += t["has_where"]
    tr[f"kw_{t['keyword']}"] += 1
    lib = (t["module"] or "bank").split(".")[0]
    tr[f"lib_{lib}"] += 1
    tr[f"via_{t['via']}"] += 1
kept_frac = [t["kept_chars"] / max(1, t["rest_chars"]) for t in trunc]
trunc_sorted = sorted(trunc, key=lambda t: -t["occ"])

out = {
    "corpus_id": r.manifest.corpus_id, "n_rows": n, "sample_seed": 13013, "sample_size": len(SAMPLE),
    "rows_by_role": {k: dict(v) for k, v in stats.items()},
    "marker_classes": {f"{s}/{rn}": dict(c) for (s, rn), c in mclass.items()},
    "other_examples": {f"{k[0]}": v for k, v in other_ex.items()},
    "align_failures": fails,
    "target_flatten_hazards": {k: dict(v) for k, v in haz_tgt.items()},
    "slots": dict(slot_st), "slots_by_role": {k: dict(v) for k, v in slot_role.items()},
    "slot_failures": slot_fail,
    "distinct_premises": dict(dist), "occ_by_render_path": dict(via_occ),
    "slot_flatten_hazards_distinct": dict(haz_slot), "slot_flatten_hazards_occ": dict(haz_slot_occ),
    "hazard_examples": {f"{a}/{b}": v for (a, b), v in haz_ex.items()},
    "pp_via_from_source_examples": ppfs_ex,
    "decode_failures": dec_fail,
    "truncation": dict(tr),
    "truncation_kept_frac": {"p10": float(np.percentile(kept_frac, 10)) if kept_frac else None,
                             "p50": float(np.percentile(kept_frac, 50)) if kept_frac else None,
                             "p90": float(np.percentile(kept_frac, 90)) if kept_frac else None},
    "truncation_top": trunc_sorted[:40],
    "elapsed_s": round(time.time() - T0, 1),
}
OUTP.joinpath("t2_fullpop.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
need_small = set()
for i, d in sample_decls.items():
    need_small.update(deps_by_key.get((str(d.get("module") or ""), d["full_name"]), ()))
for d in nonemitted:
    need_small.update(deps_by_key.get((str(d.get("module") or ""), d["full_name"]), ()))
with open(OUTP / "t2_for_t3.pkl", "wb") as fh:
    pickle.dump({"sample_decls": sample_decls, "nonemitted": nonemitted,
                 "deps": {k: deps_by_key.get(k, ()) for k in
                          [(str(d.get("module") or ""), d["full_name"]) for d in
                           list(sample_decls.values()) + nonemitted]},
                 "types": {k: types[k] for k in need_small if k in types},
                 "bank": {k: bank[k] for k in need_small if k in bank},
                 "files_by_name": {k: v for k, v in files_by_name.items() if len(v) > 1},
                 "trunc": trunc}, fh)
log("done")
print(json.dumps({k: out[k] for k in ("rows_by_role", "slots", "distinct_premises", "truncation")},
                 indent=1))
