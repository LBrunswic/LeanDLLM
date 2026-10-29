"""VIEW-12 re-verified two ways.

(1) BYTE EQUALITY with the lane's replay: the lane's `exdigest` (blake2b-12 over target, proof, each
    premise, gold and spans as uint16) recomputed HERE from the shard copy's arrays, for every row,
    against `replay_rows.jsonl`'s `digest` (joined by const_id, and by emission order). Reported for
    all 157,996 rows and for a seeded 5,000-row subset (seed 424242).

(2) FIDELITY, a path that shares nothing with the builder's decisions: on the same seeded 5,000
    rows, the shard's streams are decoded (view decoder + ms16k) and ALIGNED against the database's
    own texts (the statement render named by text/rows.jsonl `stmt`, and the stored proof). The text
    between pointers must be equal character for character, and each pointer must stand where the
    database text spells its gold constant (the full name, a dotted suffix, a field component, a
    leading `.x`, with `@`/`_root_.` allowed). Then: gold order = first appearance of pointer
    constants in (target, proof); each gold slot decodes to its constant's accepted sig/stmt render
    (" " + text, cut at Lp - NAME_LP = 72 tokens).
Database files are streamed (text/rows.jsonl, text/renders.jsonl); no reader helper is used."""
import array
import collections
import hashlib
import json
import random
import sys

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
import numpy as np  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.data.view.decode import decode_stream  # noqa: E402
from scmd.tok.codec import CODEC, LEAD  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
REL = "/data/scmd/scratch/v5d/ml-review/release"
REPLAY = "/data/scmd/scratch/v5d/ml-review/lanes/view/out/replay_rows.jsonl"
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
r = ShardReader(SH)
V = int(r.manifest.geometry.vocab_size)
tok = PureTokenizer.from_artifact("ms16k")
cid = r.const_ids().tolist()
N = len(r)


def exdigest(ex):
    h = hashlib.blake2b(digest_size=12)
    for part in (ex["target"], ex["proof"], *ex["premises"]):
        h.update(array.array("H", [int(x) for x in part]).tobytes() + b"|")
    g = r._slice("gold", ex["_i"])
    h.update(array.array("H", [int(x) for x in g]).tobytes() + b"|")
    h.update(array.array("H", [int(x) for x in r._slice("spans", ex["_i"])]).tobytes())
    return h.hexdigest()


rep, rep_order = {}, []
for line in open(REPLAY, encoding="utf-8"):
    if '"reason": "emitted"' not in line:
        continue
    o = json.loads(line)
    rep[o["c"]] = o["digest"]
    rep_order.append(o["c"])
sample = sorted(random.Random(424242).sample(range(N), 5000))
S = set(sample)
mism, mism_s = [], []
for i in range(N):
    ex = r.example(i)
    ex["_i"] = i
    d = exdigest(ex)
    if rep.get(cid[i]) != d:
        mism.append(i)
        if i in S:
            mism_s.append(i)
doc = {"rows": N, "replay_emitted": len(rep), "digest_mismatches_all": len(mism),
       "digest_mismatches_seeded_5000": len(mism_s), "emission_order_equal": rep_order == cid}
print(json.dumps(doc), flush=True)

# ---- (2) fidelity on the seeded 5,000 ----------------------------------------------------------
consts = {}
need = set()
gold_of = {}
for i in sample:
    ex = r.example(i)
    gold_of[i] = ex["gold"]
    need.update(ex["gold"])
    need.add(cid[i])
for k, line in enumerate(open(f"{O}/consts.jsonl", encoding="utf-8")):
    if k in need:
        x = json.loads(line)
        consts[k] = (x[1], tuple(tuple(p) for p in x[2]))
targets = {cid[i]: i for i in sample}
trow = {}
for line in open(f"{REL}/text/rows.jsonl", encoding="utf-8"):
    t = json.loads(line)
    if t["c"] in targets:
        trow[t["c"]] = t
want_forms = {(c, trow[c]["stmt"]) for c in targets}
gold_need = set().union(*gold_of.values())
rend = {}
for line in open(f"{REL}/text/renders.jsonl", encoding="utf-8"):
    # cheap prefilter on the const id before parsing
    j = line.find('"c":')
    c = int(line[j + 4:line.index(",", j)])
    if c not in gold_need and c not in targets:
        continue
    x = json.loads(line)
    key = (x["c"], x["form"])
    if key in want_forms or x["c"] in gold_need:
        rend[key] = (x.get("status"), x.get("text"))
print("renders kept", len(rend), flush=True)


def comps(name):
    out, cur, esc = [], "", False
    for ch in name:
        if ch == "«":
            esc = True
        elif ch == "»":
            esc = False
        if ch == "." and not esc:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def forms(c):
    nm = consts[c][0]
    cs = comps(nm)
    suf = [".".join(cs[k:]) for k in range(len(cs))]
    fs = set(suf) | {"@" + s for s in suf} | {"_root_." + nm, "@_root_." + nm} | {"." + cs[-1]}
    return sorted(fs, key=len, reverse=True)


def align(dec, text):
    """(ok, n_pointers, bad) aligning decoded text `dec` (with pointers) against database `text`."""
    pieces, at = [], 0
    for a, b, c in dec.pointers:
        pieces.append((dec.text[at:a], c))
        at = b
    tail = dec.text[at:]
    pos, bad = 0, []
    for k, (p, c) in enumerate(pieces):
        if not text.startswith(p, pos):
            return False, len(pieces), [("piece", k, text[pos:pos + 40], p[:40])]
        pos += len(p)
        nxt = pieces[k + 1][0] if k + 1 < len(pieces) else tail
        for f in forms(c):
            if text.startswith(f, pos) and text.startswith(nxt[:20], pos + len(f)):
                pos += len(f)
                break
        else:
            # not a recognised spelling of c: find the shortest identifier-ish run before the next piece
            m = 1
            while pos + m <= len(text) and not (text.startswith(nxt[:20], pos + m) and not any(ch.isspace() for ch in text[pos:pos + m])):
                m += 1
            if pos + m > len(text):
                return False, len(pieces), [("lost", k, text[pos:pos + 40], consts[c][0])]
            bad.append((consts[c][0], text[pos:pos + m]))
            pos += m
    if text[pos:] != tail:
        return False, len(pieces), [("tail", text[pos:pos + 40], tail[:40])]
    return True, len(pieces), bad


res = collections.Counter()
other_spellings = collections.Counter()
fails = []
slot_ex = []
for i in sample:
    ex = r.example(i)
    gold = ex["gold"]
    c0 = cid[i]
    t = trow[c0]
    st, stext = rend.get((c0, t["stmt"]), (None, None))
    res["rows"] += 1
    if consts[c0][0] != ex["decl"]:
        res["decl_name_mismatch"] += 1
    parts = lambda c: consts[c][1]  # noqa: E731
    dt = decode_stream(ex["target"], gold, V, tok, parts)
    dp = decode_stream(ex["proof"], gold, V, tok, parts)
    for label, dec, text in (("target", dt, stext), ("proof", dp, t["proof"])):
        ok, n, bad = align(dec, text or "")
        res[f"{label}_aligned"] += ok
        res[f"{label}_pointers"] += n
        if not ok:
            fails.append((i, ex["decl"], label, bad))
        for nm, sp in bad:
            other_spellings[(label, sp == nm.split(".")[-1], nm, sp)] += 1
            res[f"{label}_pointer_unrecognised_spelling"] += 1
    # gold order = first appearance of pointer constants in target then proof
    seen = []
    for dec in (dt, dp):
        for _, _, c in dec.pointers:
            if c not in seen:
                seen.append(c)
    if seen == gold:
        res["gold_order_equal"] += 1
    elif [c for c in gold if c in seen] == seen:
        res["gold_order_equal_except_unpointed"] += 1
    else:
        res["gold_order_differs"] += 1
    # slots
    for j, (c, slot) in enumerate(zip(gold, ex["premises"])):
        stt, txt = rend.get((c, "sig"), rend.get((c, "stmt"), (None, None)))
        full = " " + (txt or "")
        got = CODEC.decode(LEAD + tok.decode_codec([int(v) for v in slot]))
        res["slots"] += 1
        if stt not in ACCEPTED:
            res["slot_render_not_accepted"] += 1
        if got == full:
            res["slot_equal"] += 1
        elif len(slot) == 72 and full.startswith(got.rstrip()):
            res["slot_truncated_prefix"] += 1
        else:
            res["slot_other"] += 1
            if len(slot_ex) < 8:
                slot_ex.append((i, c, consts[c][0], len(slot), got[:80], full[:80]))
doc["fidelity_seeded_5000"] = dict(res)
doc["unrecognised_spellings"] = [[*k, v] for k, v in other_spellings.most_common()]
doc["unrecognised_spellings_numeric"] = sum(v for k, v in other_spellings.items() if k[3].isdigit())
doc["fidelity_fails"] = fails[:30]
doc["slot_other_examples"] = slot_ex
json.dump(doc, open(f"{O}/v12_fidelity.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in doc.items() if k not in ("fidelity_fails",)}, ensure_ascii=False, indent=1))
