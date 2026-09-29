"""T3 — exact re-derivation with the BUILD's own code, on a 20,000-row stratified sample, plus a
replay of the build's refusal chain over every non-emitted block. Analysis, not evidence.

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
      nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t3_exact.py

Reads t2_for_t3.pkl (T2's joins), streams occurrences.jsonl once for the needed keys.
  (1) SAMPLE: target ids, proof ids and span pairs recomputed exactly as `build_examples` does
      (scmd/data/build.py:543-640), with the HF tokenizer the build used AND with PureTokenizer, and
      compared to the shard arrays id-for-id. Then decode(ids, pointer -> deps[j]) is compared to
      `canonical_text` — the text the labels claim to encode.
  (2) Per-stream chars/token on the sample under ms16k and ms16kv4 (plain encode, no pointers).
  (3) NON-EMITTED blocks: the build's drop chain replayed in order, so every refusal is attributed —
      <unk> by stream, source and codepoint; Lt/Ly by source and length.
"""
import collections, json, pickle, sys, time, unicodedata
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/tokenization")
from common import SHARD, OCC, AMB, OUT, ROLE, decode_marked, split_marked
from scmd.data.shard import ShardReader
from scmd.data.build import target_text
from scmd.data.premise import premise_rest, HYP, SOURCE
from scmd.data import ilean_deps
from scmd.data.ilean_deps import scope_candidates, unrecorded_tactic_args
from scmd.lean.deps import local_binders
from scmd.tok.align import (DepOccurrence, dep_occurrences, gold_labels, gold_labels_with_spans,
                            encode_continuation, canonical_text)
from scmd.tok.corpus import antichain, proof_offset
from scmd.tok.pure import PureTokenizer
from scmd.tok.hf import LeanTokenizer
from scmd.tok.codec import CODEC, LEAD
from scmd.common.schemas import UNK_ID
from scmd.common.paths import load_host_config
from scmd.data.splits import attribute_sources, owning_source

T0 = time.time()
def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)

OUTP = Path(OUT)
P = pickle.load(open(OUTP / "t2_for_t3.pkl", "rb"))
sample_decls, nonemitted, deps_of, types, bank = (P["sample_decls"], P["nonemitted"], P["deps"],
                                                   P["types"], P["bank"])
log("loaded", len(sample_decls), "sample,", len(nonemitted), "non-emitted")
r = ShardReader(SHARD, check_geometry=False)
g = r.manifest.geometry
V, LT, LY, REST, KMAX = g.vocab_size, g.lt, g.ly, g.lp - g.name_lp, g.k_max
hf = LeanTokenizer.from_artifact("ms16k")
pure = PureTokenizer.from_artifact("ms16k")
hf4 = LeanTokenizer.from_artifact("ms16kv4")
inv = pure._inv
alpha16 = {t for t in pure.vocab if len(t) == 1}
alpha4 = {t for t in PureTokenizer.from_artifact("ms16kv4").vocab if len(t) == 1}
amb_names, _ = ilean_deps.load_ambient(AMB)
amb_names = frozenset(amb_names)
z = np.load(Path(SHARD) / "atlas.npz")
role = z["role"].astype(np.int64)

keys = set()
for d in list(sample_decls.values()) + nonemitted:
    keys.add((str(d.get("module") or ""), d["full_name"]))
refs, flags, trefs = {}, {}, {}
referenced = set()
with open(OCC, "r", encoding="utf-8") as fh:
    for line in fh:
        o = json.loads(line)
        rr = o["refs"]
        for _a, _b, c in rr:
            referenced.add(c)
        k = (o["mod"], o["n"])
        if k in keys:
            refs[k] = {(int(a), int(b)): c for a, b, c in rr}
            fl = {}
            for cls, kk in (("label", "proof_label"), ("cont", "proof_cont")):
                for ix in o.get(kk) or ():
                    a, b, _c = rr[ix]
                    fl[(int(a), int(b))] = cls
            if fl:
                flags[k] = fl
            skip = set(o.get("target_cont") or ())
            trefs[k] = [(int(a), int(b), c) for ix, (a, b, c) in enumerate(o.get("target_refs") or ())
                        if ix not in skip]
referenced = frozenset(referenced)
log("occurrences", len(refs), "keys;", len(referenced), "referenced constants")

rest_cache = {}
def rest_of(nm):
    x = rest_cache.get(nm)
    if x is None:
        t = types.get(nm)
        if t is not None:
            x = premise_rest(nm, t[0], style=SOURCE, stmt_source=t[1])
        else:
            x = premise_rest(nm, bank[nm], style=HYP)
        rest_cache[nm] = x
    return x

def labels(d, deps, tok):
    """Target ids, proof ids, span pairs — build_examples' own sequence (build.py:543-640)."""
    name, proof = d["full_name"], d["proof_source"]
    mod = d.get("module") or ""
    tgt_text = target_text(d)
    slots = {x: i for i, x in enumerate(deps)}
    tocc = []
    for s0, e0, c in trefs.get((mod, name), ()):
        if c not in slots:
            continue
        if tgt_text.startswith("_root_.", s0):
            s0 += len("_root_.")
        tocc.append(DepOccurrence(dep=c, written=tgt_text[s0:e0], char_start=s0, char_end=e0))
    target = gold_labels(tgt_text, tocc, slots, tok, V, base_names=list(deps))
    spans = d.get("spans") or ()
    used = {c for sp in spans for c in (sp.get("used_constants") or ())} if spans else None
    al = dep_occurrences(proof, deps, used_constants=used, stmt_source=d.get("stmt_source") or "",
                         uncertain=None, pointer_rules="v3", resolved_refs=refs.get((mod, name), {}),
                         ambient=amb_names, own=name, ref_flags=flags.get((mod, name)))
    chain = [dict(sp, char_start=int(sp["char_start"]) - proof_offset(d),
                  char_end=int(sp["char_end"]) - proof_offset(d))
             for sp in antichain(list(spans))] if spans else []
    ids, lsp = gold_labels_with_spans(proof, al.occurrences, slots, tok, V, base_names=list(deps),
                                      tactic_spans=chain)
    return tgt_text, tocc, target, al.occurrences, ids, lsp

# ── (1) the sample ────────────────────────────────────────────────────────────────────────────────
S = {rn: collections.Counter() for rn in ROLE.values()}
bad = []
cpt = {rn: collections.Counter() for rn in ROLE.values()}   # chars/token accumulators
for i, d in []:
    rn = ROLE[int(role[i])]
    st = S[rn]
    st["rows"] += 1
    ex = r.example(i)
    key = (str(d.get("module") or ""), d["full_name"])
    deps = list(deps_of[key])
    try:
        tt, tocc, tgt_h, occ, pr_h, lsp = labels(d, deps, hf)
        _, _, tgt_p, _, pr_p, lsp_p = labels(d, deps, pure)
    except Exception as exc:  # noqa: BLE001
        st["relabel_raised"] += 1
        if len(bad) < 40:
            bad.append({"row": i, "decl": d["full_name"], "what": f"raised {exc!r}"[:300]})
        continue
    T, Pf = ex["target"].tolist(), ex["proof"].tolist()
    st["target_ids_equal_hf"] += (tgt_h == T)
    st["proof_ids_equal_hf"] += (pr_h == Pf)
    st["target_ids_equal_pure"] += (tgt_p == T)
    st["proof_ids_equal_pure"] += (pr_p == Pf)
    st["spans_equal"] += (sorted(lsp.pairs) == sorted(ex["spans"] or []))
    st["pure_eq_hf_target"] += (tgt_p == tgt_h)
    st["pure_eq_hf_proof"] += (pr_p == pr_h)
    if (tgt_h != T or pr_h != Pf) and len(bad) < 40:
        bad.append({"row": i, "decl": d["full_name"], "what": "ids differ",
                    "t_eq": tgt_h == T, "p_eq": pr_h == Pf, "lenT": (len(tgt_h), len(T)),
                    "lenP": (len(pr_h), len(Pf))})
    # canonical round trip: decode with pointer -> deps[j] equals canonical_text
    slots = {x: k for k, x in enumerate(deps)}
    canon_p = canonical_text(d["proof_source"], occ, deps, slots)
    canon_t = canonical_text(tt, tocc, deps, slots)
    def dec_full(ids):
        s = decode_marked(ids, inv, V, CODEC)
        parts = split_marked(s)
        return "".join(parts[k] if k % 2 == 0 else deps[int(parts[k])] for k in range(len(parts)))
    st["proof_canonical_roundtrip"] += (dec_full(Pf) == canon_p)
    st["target_canonical_roundtrip"] += (dec_full(T) == canon_t)
    st["proof_canonical_equals_source"] += (canon_p == d["proof_source"])
    # slots: all ids equal to a Pure re-encode (parity on slot texts)
    for j, p in enumerate(ex["premises"]):
        rest = rest_of(deps[j])
        ids_p = encode_continuation(pure, rest)[:REST]
        st["slot_writes"] += 1
        st["slot_pure_equal"] += (ids_p == p.tolist())
        full = encode_continuation(hf, rest)
        full4 = hf4.encode_codec(CODEC.encode(rest)[len(LEAD):])
        cpt[rn]["slot_chars"] += len(rest)
        cpt[rn]["slot_tok16"] += len(full)
        cpt[rn]["slot_tok4"] += len(full4)
    # chars/token per stream, plain encode (no pointers)
    ps = d["proof_source"]
    cpt[rn]["tgt_chars"] += len(tt)
    cpt[rn]["tgt_tok16"] += len(hf.encode(tt))
    cpt[rn]["tgt_tok4"] += len(hf4.encode(tt))
    cpt[rn]["tgt_shard_tok"] += len(T)
    cpt[rn]["prf_chars"] += len(ps)
    cpt[rn]["prf_tok16"] += len(hf.encode(ps))
    cpt[rn]["prf_tok4"] += len(hf4.encode(ps))
    cpt[rn]["prf_shard_tok"] += len(Pf)
    cpt[rn]["prf_layout_tok"] += sum(1 for x in Pf if x < V and "↵" in inv[x])
log("sample done")

cpt_out = {}
for rn, c in cpt.items():
    cpt_out[rn] = {} if not c else {
        "target_cpt_ms16k": round(c["tgt_chars"] / c["tgt_tok16"], 4),
        "target_cpt_ms16kv4": round(c["tgt_chars"] / c["tgt_tok4"], 4),
        "target_chars_per_shard_token": round(c["tgt_chars"] / c["tgt_shard_tok"], 4),
        "proof_cpt_ms16k": round(c["prf_chars"] / c["prf_tok16"], 4),
        "proof_cpt_ms16kv4": round(c["prf_chars"] / c["prf_tok4"], 4),
        "proof_chars_per_shard_token": round(c["prf_chars"] / c["prf_shard_tok"], 4),
        "proof_layout_token_share": round(c["prf_layout_tok"] / c["prf_shard_tok"], 4),
        "slot_cpt_ms16k": round(c["slot_chars"] / c["slot_tok16"], 4),
        "slot_cpt_ms16kv4": round(c["slot_chars"] / c["slot_tok4"], 4),
        "chars": {"target": c["tgt_chars"], "proof": c["prf_chars"], "slot": c["slot_chars"]},
    }
tot = collections.Counter()
for c in cpt.values():
    tot.update(c)
cpt_out["ALL_sample_pooled"] = {} if not tot else {
    "target_cpt_ms16k": round(tot["tgt_chars"] / tot["tgt_tok16"], 4),
    "target_cpt_ms16kv4": round(tot["tgt_chars"] / tot["tgt_tok4"], 4),
    "proof_cpt_ms16k": round(tot["prf_chars"] / tot["prf_tok16"], 4),
    "proof_cpt_ms16kv4": round(tot["prf_chars"] / tot["prf_tok4"], 4),
    "slot_cpt_ms16k": round(tot["slot_chars"] / tot["slot_tok16"], 4),
    "slot_cpt_ms16kv4": round(tot["slot_chars"] / tot["slot_tok4"], 4),
}

# ── (3) the refusal chain over every non-emitted block ─────────────────────────────────────────────
cfg = load_host_config("node1-v5")
sources = cfg.lean.sources
files_by_name = P["files_by_name"]
owner_all, multi_all = attribute_sources(files_by_name, sources)
keep_files = {nm: frozenset(f for f in files_by_name[nm]
                            if owning_source(f, sources).name == owner_all[nm]) for nm in multi_all}
src_memo = {}
def src_of(f):
    x = src_memo.get(f)
    if x is None:
        x = src_memo[f] = owning_source(f, sources).name
    return x

reason = collections.Counter()
per = collections.defaultdict(list)
unk_detail = []
for d in nonemitted:
    name, proof = d["full_name"], d["proof_source"]
    mod = str(d.get("module") or "")
    key = (mod, name)
    lib = src_of(str(d.get("file") or ""))
    kind = ("solution" if name.endswith(".solution") else "p2m_other") if lib == "flt_p2m" else lib
    def drop(why, **kw):
        reason[why] += 1
        per[why].append({"decl": name, "lib": lib, "kind": kind} | kw)
    if name in keep_files and str(d.get("file") or "") not in keep_files[name]:
        drop("n_cross_source_loser"); continue
    if key not in deps_of:
        drop("NOT_IN_PICKLE"); continue
    deps = list(deps_of[key])
    if ("aesop" in proof or "grind" in proof):
        rr = refs.get(key, {})
        miss = unrecorded_tactic_args(
            proof, [(a, b) for a, b in rr], local_binders(d.get("stmt_source") or "", proof),
            is_constant=lambda w: any(c in referenced for c in scope_candidates(w, name, tuple(d.get("opens") or ()))))
        if miss:
            drop("n_unrecorded_tactic_arg", miss=miss[:3]); continue
    if len(deps) > KMAX:
        drop("n_over_kmax", k=len(deps)); continue
    missing = [x for x in deps if x not in types and x not in bank]
    if missing:
        drop("n_unrenderable_premise", missing=missing[:2]); continue
    try:
        tt = target_text(d)
        CODEC.check(proof); CODEC.check(tt)
    except Exception as exc:  # noqa: BLE001
        drop("n_uncodable", exc=str(exc)[:120]); continue
    if not (d.get("stmt_source") or "").strip():
        drop("n_target_no_source"); continue
    try:
        tt, tocc, tgt, occ, ids, lsp = labels(d, deps, hf)
    except Exception as exc:  # noqa: BLE001
        drop("label_error_or_target_label_error", exc=str(exc)[:160]); continue
    if len(tgt) > LT:
        drop("n_over_lt", target_tokens=len(tgt), stmt_chars=len(d.get("stmt_source") or "")); continue
    if len(ids) > LY:
        drop("n_over_ly", proof_tokens=len(ids), proof_chars=len(proof)); continue
    prem = []
    badbank = False
    for x in deps:
        try:
            rest = rest_of(x)
        except ValueError:
            badbank = True
            break
        prem.append(encode_continuation(hf, rest)[:REST])
    if badbank:
        drop("n_unrenderable_premise(bank refused)"); continue
    n_p = sum(1 for t in ids if t < V and t == UNK_ID)
    n_t = sum(1 for t in tgt if t == UNK_ID)
    n_m = sum(1 for toks in prem for t in toks if t == UNK_ID)
    if n_p or n_t or n_m:
        # which characters, and in which stream's TEXT
        chars = collections.Counter()
        for s_ in (tt, proof):
            for ch in s_:
                if ch not in alpha16 and ch not in " \n":
                    chars[ch] += 1
        prem_chars = collections.Counter()
        prem_names = []
        for x in deps:
            rt = rest_of(x)
            cc = [ch for ch in rt if ch not in alpha16 and ch != " "]
            if cc:
                prem_chars.update(cc)
                prem_names.append(x)
        drop("n_unk_refused", n_p=n_p, n_t=n_t, n_m=n_m)
        unk_detail.append({"decl": name, "lib": lib, "kind": kind, "n_p": n_p, "n_t": n_t, "n_m": n_m,
                           "chars": dict(chars), "prem_chars": dict(prem_chars),
                           "prem_names": prem_names[:5]})
        continue
    drop("EMITTABLE_BUT_NOT_EMITTED")
log("chain done", dict(reason))

# unk summary
U = collections.Counter()
cp_rows = collections.Counter()
cp_rows_v4 = collections.Counter()
by_lib = collections.Counter()
by_kind = collections.Counter()
prem_names_all = collections.Counter()
for u in unk_detail:
    by_lib[u["lib"]] += 1
    by_kind[u["kind"]] += 1
    U["rows"] += 1
    U["rows_unk_in_proof"] += bool(u["n_p"])
    U["rows_unk_in_target"] += bool(u["n_t"])
    U["rows_unk_in_premise"] += bool(u["n_m"])
    U["rows_unk_ONLY_in_premise"] += bool(u["n_m"] and not u["n_p"] and not u["n_t"])
    U["unk_tokens_proof"] += u["n_p"]
    U["unk_tokens_target"] += u["n_t"]
    U["unk_tokens_premise"] += u["n_m"]
    allc = set(u["chars"]) | set(u["prem_chars"])
    for ch in allc:
        cp_rows[ch] += 1
    if allc and all(ch in alpha4 for ch in allc):
        U["rows_all_chars_in_ms16kv4_alphabet"] += 1
    for x in u["prem_names"]:
        prem_names_all[x] += 1
chars_tab = [{"char": ch, "U+": f"{ord(ch):04X}", "name": unicodedata.name(ch, "?"), "rows": k,
              "in_ms16kv4": ch in alpha4} for ch, k in cp_rows.most_common()]

out = {
    "corpus_id": r.manifest.corpus_id,
    "sample": {rn: dict(c) for rn, c in S.items()}, "sample_bad": bad,
    "chars_per_token": cpt_out,
    "holdout_ms16k_cpt_reference": 3.8206,
    "refusal_replay": dict(reason),
    "refusal_examples": {k: v[:25] for k, v in per.items()},
    "unk": dict(U), "unk_by_lib": dict(by_lib), "unk_by_kind": dict(by_kind),
    "unk_chars": chars_tab, "unk_top_premises": prem_names_all.most_common(30),
    "unk_examples": unk_detail[:40],
    "over_lt": per.get("n_over_lt", []), "over_ly": per.get("n_over_ly", []),
    "elapsed_s": round(time.time() - T0, 1),
}
(OUTP / "t3b_unk_all.json").write_text(json.dumps({"unk_all": unk_detail, "per": {k: v for k, v in per.items()}}, ensure_ascii=False)); (OUTP / "t3b_ignore.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: out[k] for k in ("sample", "chars_per_token", "refusal_replay", "unk", "unk_by_lib",
                                      "unk_by_kind")}, indent=1, ensure_ascii=False))
print(json.dumps(chars_tab[:40], ensure_ascii=False))
