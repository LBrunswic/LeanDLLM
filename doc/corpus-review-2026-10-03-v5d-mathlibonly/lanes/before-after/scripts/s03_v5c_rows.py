"""s03 — corpus_v5c, every Mathlib row that has a v5d-ml partner (out/pairs.tsv): per-row defect flags,
re-derived with the 2026-09-28 review's OWN instruments wherever they exist (named per field below).

Instruments reused (read-only, nothing re-implemented where an instrument exists):
  * per-row record + deps: verify_pointers/rows/chunk_*.pkl (prep.py: the build's join, 0 mismatches)
  * decode + align of pointers: verify_pointers/vplib.py `decode_marked`, `align`, `refs_of` (atlas `ref`)
  * unbacked-pointer classes: verify_pointers/out/unbacked_reclass2.jsonl (`cls2`), and the same
    `classify` (reuse.py, verbatim from reclass2.py) run on EVERY pointer for a like-for-like census
  * line-start field labels on reference-backed pointers: tgtlabels.py `where_field` (extra finding A)
  * target labels: tgtlabels.py's rule, with the build's own `_is_alternative_label` /
    `_is_binding_before_assign` (extra finding B)
  * comments: Article 13's `comment_spans` (verify_slots/audit_lexer.py, verbatim from 463377e) on the
    audit's decode convention (s10_claim1_rows.py), plus the eaten-marker flags (claim1_eaten.npy) and
    eaten-marker targets (claim1_targets_rows.json)
  * slots: verify_slots idx.npz / names.pkl (slot -> premise), render.npz (record vs bank, truncation),
    claim3_flags.npz (binders omitted), claim4_flags.npz (body text in slot), render_txt.pkl (decoded
    slot text), and the lead's concept census rule (concept keyword + BODY regex)
  * label-only slots: verify_lanes_B/l2_label_only_v3.npy; value text in target: c4pass_rows.json;
    field-notation-only proofs: c3_only_rows.json; bank-form regex: distractors/extras.py `HYP`.
Writes out/v5c_rows.jsonl (one line per matched row), out/v5c_ptr_samples.json (seeded reservoir of
pointers per class, with context, for hand checks), out/sample30_v5c.json (the 30 side-by-side rows).
"""
import collections
import json
import pickle
import random
import re
import sys
import time
from pathlib import Path

import os
import numpy as np

T0 = time.time()
LIMIT = int(os.environ.get("LIMIT", "0"))
HERE = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after")
OUT = HERE / "out"
sys.path.insert(0, str(HERE / "scripts"))
import reuse  # noqa: E402

C = reuse.v5c_classifier()
L = C.L
from scmd.data.shard import ShardReader          # noqa: E402  (v5c worktree, via vplib's sys.path)
from scmd.tok.pure import PureTokenizer          # noqa: E402
from scmd.tok.align import _is_alternative_label, _is_binding_before_assign  # noqa: E402
VS = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
sys.path.insert(0, str(VS))
from audit_lexer import comment_spans            # noqa: E402

SH = Path("/data/scmd/shards/corpus_v5c")
VP = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
V = 16384


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


pairs = {}
for l in list(open(OUT / "pairs.tsv"))[1:]:
    a, b, mod, nm, st, chk = l.rstrip("\n").split("\t")
    pairs[int(a)] = (int(b), st)
sample30 = {r["v5c_row"]: r for r in json.load(open(OUT / "sample30.json"))["rows"]}
log("matched v5c rows", len(pairs))

# ---- verify_slots per-premise arrays --------------------------------------------------------------
idx = np.load(VS / "idx.npz")
name_id = idx["name_id"]
slen = idx["length"]
nslots_row = idx["nslots_row"]
first_slot_of_row = np.concatenate([[0], np.cumsum(nslots_row)])
names = pickle.load(open(VS / "names.pkl", "rb"))["names"]
eaten = np.load(VS / "claim1_eaten.npy") > 0
audit_hit = np.load(VS / "claim1_audit_hit.npy")
c3 = np.load(VS / "claim3_flags.npz")
p_EXPL, p_NAMED, p_INST = c3["p_EXPL"], c3["p_NAMED"], c3["p_INST"]
t_EXPL, t_NAMED, t_INST = c3["t_EXPL"], c3["t_NAMED"], c3["t_INST"]
c4 = np.load(VS / "claim4_flags.npz")
body_B = c4["B_shown"]
rnd = np.load(VS / "render.npz")
srcs, full_len, shard_len = rnd["srcs"], rnd["full_len"], rnd["shard_len"]
shard_txt = pickle.load(open(VS / "render_txt.pkl", "rb"))["shard_txt"]
tgt_eaten = set(json.load(open(VS / "claim1_targets_rows.json")))
prem_kw = pickle.load(open(OUT / "v5c_prem_kw.pkl", "rb"))
log("verify_slots arrays loaded")

# ---- other reused per-row outputs -----------------------------------------------------------------
unb = collections.defaultdict(list)
for line in open(VP / "out" / "unbacked_reclass2.jsonl", encoding="utf-8"):
    u = json.loads(line)
    if u["row"] in pairs:
        unb[u["row"]].append(u)
c4rows = {d["row"]: d for d in json.load(open(VP / "c4pass_rows.json")) if d["row"] in pairs}
c3o = json.load(open(VP / "c3_only_rows.json"))
c3_only, c3_only_empty = set(c3o["only"]), set(c3o["only_emptybase"])
lo = np.load(Path("/data/scmd/scratch/v5c-review/tmp/verify_lanes_B/l2_label_only_v3.npy"))
label_only = collections.Counter(int(r) for r, j in lo if int(r) in pairs)
log("reused outputs loaded: unbacked rows", len(unb), "c4 rows", len(c4rows), "label-only rows", len(label_only))

HYP = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')  # extras.py:17
KW = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*'
                r'(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|irreducible_def)\b')  # gold_forms.py:34
BODY = re.compile(r":=|\bwhere\b|(^|\s)\|\s")                      # concept_census.py
CONCEPT = {"def", "abbrev", "instance", "structure", "class", "inductive", "opaque"}

tok = PureTokenizer.from_artifact("ms16k")
rd = ShardReader(SH, check_geometry=False)


def dec_audit(ids):
    """s10_claim1_rows.py's convention: each run decoded separately, a NUL at each pointer."""
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run:
                parts.append(tok.decode(run))
                run = []
            parts.append("\u0000")
        else:
            run.append(x)
    if run:
        parts.append(tok.decode(run))
    return "".join(parts)


def dec_view(ids, names_=None):
    """The model's view: codec join, ONE layout decode, ⟦Pj⟧ (or ⟦Pj=name⟧) at each pointer."""
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run:
                parts.append(tok.decode_codec(run))
                run = []
            j = x - V
            parts.append(f"⟦P{j}⟧" if names_ is None else f"⟦P{j}={names_[j] if j < len(names_) else '?'}⟧")
        else:
            run.append(x)
    if run:
        parts.append(tok.decode_codec(run))
    return tok.codec.decode("".join(parts))


SUSPECT = ("A_pattern_rfl", "B_local_section", "B_local_stmt", "B_local_proof", "C_case_label",
           "D_notation_token", "D_notation_other", "E_keyword", "E_tactic_word", "F_local_notation_alias",
           "H_field_label")
reservoir = collections.defaultdict(list)
seen_cls = collections.Counter()
rng = random.Random(20261003)


def keep(cls, item, k=60):
    seen_cls[cls] += 1
    n = seen_cls[cls]
    if len(reservoir[cls]) < k:
        reservoir[cls].append(item)
    else:
        m = rng.randrange(n)
        if m < k:
            reservoir[cls][m] = item


meta = json.load(open(VP / "rows" / "prep_meta.json"))
bounds = meta["bounds"]
fo = open(OUT / ("v5c_rows.jsonl" if not LIMIT else "v5c_rows_test.jsonl"), "w", encoding="utf-8")
s30 = {}
n_done = 0
consistency = collections.Counter()
for k in range(meta["nchunk"]):
    lo_, hi_ = bounds[k], bounds[k + 1]
    if not any(lo_ <= r < hi_ for r in pairs):
        continue
    chunk = pickle.load(open(VP / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    for rec in chunk:
        r = rec["row"]
        if r not in pairs:
            continue
        ex = rd.example(r)
        deps = rec["deps"] or []
        tgt, prf = ex["target"], ex["proof"]
        out = {"row": r, "v5d_row": pairs[r][0], "v5d_status": pairs[r][1], "n_slots": len(deps),
               "n_slots_distinct": len(set(deps)), "keyword": rec["keyword"]}
        # ---- target and proof pointers
        tp = [int(x) - V for x in tgt if int(x) >= V]
        pp = [int(x) - V for x in prf if int(x) >= V]
        out["n_tgt_ptr"], out["n_prf_ptr"] = len(tp), len(pp)
        out["n_slots_pointed"] = len(set(tp) | set(pp))
        out["tgt_tokens"], out["prf_tokens"] = len(tgt), len(prf)
        # ---- comments (Article 13's instrument and convention)
        ta, pa = dec_audit(tgt), dec_audit(prf)
        out["c_tgt"] = bool(("--" in ta or "/-" in ta) and comment_spans(ta))
        out["c_prf"] = bool(("--" in pa or "/-" in pa) and comment_spans(pa))
        out["c_tgt_eaten"] = r in tgt_eaten
        # ---- slots
        a0, a1 = int(first_slot_of_row[r]), int(first_slot_of_row[r + 1])
        nids = name_id[a0:a1]
        assert len(nids) == len(deps) and all(names[int(n)] == d for n, d in zip(nids, deps)), r
        sl = {"audit": 0, "eaten": 0, "empty": 0, "bank": 0, "trunc": 0, "expl": 0, "named": 0, "inst": 0,
              "body": 0, "concept": 0, "concept_sig_only": 0, "hyp": 0, "colon": 0, "kw_leak": 0}
        for s_, n in zip(range(a0, a1), nids):
            n = int(n)
            t = shard_txt[n]
            sl["audit"] += bool(audit_hit[n])
            sl["eaten"] += bool(eaten[n])
            sl["empty"] += int(slen[s_]) == 0
            sl["bank"] += int(srcs[n]) == 1
            sl["trunc"] += int(full_len[n]) > int(shard_len[n])
            sl["expl"] += bool(p_EXPL[n]); sl["named"] += bool(p_NAMED[n]); sl["inst"] += bool(p_INST[n])
            sl["body"] += bool(body_B[n])
            kw = prem_kw.get(names[n], (None,))[0]
            kw = kw.split()[-1] if kw else None
            if kw in CONCEPT:
                sl["concept"] += 1
                sl["concept_sig_only"] += not BODY.search(t)
            sl["hyp"] += bool(HYP.search(t))
            sl["colon"] += t.startswith(" : ")
            sl["kw_leak"] += bool(KW.match(t))
        out["slots"] = sl
        out["slots_label_only"] = label_only.get(r, 0)
        # ---- target
        out["t_expl"], out["t_named"], out["t_inst"] = bool(t_EXPL[r]), bool(t_NAMED[r]), bool(t_INST[r])
        tv = dec_view(tgt)
        sn = (rec.get("source_name") or "").split(".")[-1]
        first = (tv.split(None, 1) or [""])[0]
        out["t_starts_own_name"] = bool(sn) and (first == rec["full_name"] or first == sn
                                                 or first.endswith("." + sn))
        out["t_first_token"] = first[:80]
        out["t_kw"] = bool(KW.match(tv))
        c4r = c4rows.get(r)
        out["t_value_text"] = sorted(c4r["cls"]) if c4r else []
        out["proof_only_fieldnotation"] = r in c3_only
        out["proof_only_fieldnotation_emptybase"] = r in c3_only_empty
        # ---- proof pointers: align, back with .ilean refs, classify
        src = rec["proof_source"] or ""
        occ, ok, why = L.align(src, L.decode_marked(prf), deps)
        out["align_ok"] = ok
        pr, sr = L.refs_of(rec["ord"])
        unb_by_s = {(u["s"], u["e"]): u["cls2"] for u in unb.get(r, ())}
        cls_counter = collections.Counter()
        n_unbacked, n_label_linestart = 0, 0
        for j, s, e, w in occ:
            backed = any(a < e and s < b and cst == deps[j] for a, b, cst, fp in pr)
            u = {"s": s, "e": e, "w": w, "dep": deps[j]}
            mine = C.classify(u, rec)
            if not backed:
                n_unbacked += 1
                c2 = unb_by_s.get((s, e))
                consistency["unbacked_cls2_equal" if c2 == mine else "unbacked_cls2_differs"] += 1
                cls = "unbacked:" + (c2 or mine)
            else:
                cls = "backed:" + mine
                if C.where_field(src, s, e):
                    n_label_linestart += 1
                    cls_counter["backed_linestart_field_label"] += 1
                    keep("v5c|backed_linestart_field_label", [r, deps[j], src[max(0, s - 50):s] + "⟦" + src[s:e] + "⟧" + src[e:e + 40]])
            cls_counter[cls] += 1
            base = cls.split(":", 1)[1]
            if base in SUSPECT:
                keep("v5c|" + cls, [r, deps[j], src[max(0, s - 50):s] + "⟦" + src[s:e] + "⟧" + src[e:e + 40]])
        out["n_unbacked"] = n_unbacked
        out["ptr_classes"] = dict(cls_counter)
        if not ok:
            consistency["align_fail"] += 1
        # ---- target labels (tgtlabels.py's rule)
        stmt = rec["stmt_source"] or ""
        dset = set(deps)
        tl = collections.Counter()
        for a, b, const, fp in sr:
            if fp != 1 or const not in dset:
                continue
            s = a + 7 if stmt.startswith("_root_.", a) else a
            kind = ("alt_label" if _is_alternative_label(stmt, s, b)
                    else "named_arg_or_brace_field" if _is_binding_before_assign(stmt, s, b)
                    else "where_field" if C.where_field(stmt, s, b) else None)
            if kind:
                tl[kind] += 1
        out["tgt_label_ptrs"] = dict(tl)
        # ---- references not in BASE (first_piece 0: field notation and other non-first pieces)
        fp0 = {cst for a, b, cst, fp in pr + sr if fp == 0} - dset
        out["n_fp0_consts_outside_base"] = len(fp0)
        out["n_fp1_consts"] = len({cst for a, b, cst, fp in pr + sr if fp == 1})
        fo.write(json.dumps(out, ensure_ascii=False) + "\n")
        if r in sample30:
            s30[r] = {"v5c_row": r, "decl": ex["decl"], "keyword": rec["keyword"], "module": rec["module"],
                      "target_model_view": tv, "target_annotated": dec_view(tgt, deps),
                      "proof_model_view": dec_view(prf), "proof_annotated": dec_view(prf, deps),
                      "slots": [{"j": j, "premise": deps[j], "text": shard_txt[int(n)], "tokens": int(slen[a0 + j]),
                                 "src": "bank" if int(srcs[int(n)]) == 1 else "record",
                                 "truncated": int(full_len[int(n)]) > int(shard_len[int(n)]),
                                 "keyword": prem_kw.get(deps[j], (None,))[0],
                                 "pointed_by": ("T" if j in tp else "") + ("P" if j in pp else "")}
                                for j, n in enumerate(nids)],
                      "stmt_source": stmt, "proof_source": src, "pp_type": rec.get("pp_type"),
                      "row_stats": out}
        n_done += 1
        if n_done % 20000 == 0:
            log("rows", n_done)
        if LIMIT and n_done >= LIMIT:
            break
    del chunk
    if LIMIT and n_done >= LIMIT:
        break
fo.close()
sfx = "" if not LIMIT else "_test"
json.dump({"seed": 20261003, "classes_seen": dict(seen_cls), "samples": reservoir,
           "consistency": dict(consistency)}, open(OUT / f"v5c_ptr_samples{sfx}.json", "w"), indent=1, ensure_ascii=False)
json.dump(s30, open(OUT / f"sample30_v5c{sfx}.json", "w"), indent=1, ensure_ascii=False)
log("done", n_done, dict(consistency))
