"""verify_lanes_B T3: the <unk> refusals, re-derived without replaying the build's refusal chain.

Population: every candidate block (is_thm and a proof, iter_blocks' predicate) whose declaration
ordinal is NOT in the shard's prov. For each: target text (_from_source, the definition), proof_source,
and every dep's slot text (SOURCE from the first record carrying the name and a pp_type, else the
hypothesis bank's type, as build.py:649-661 does). A character is representable iff it is a
single-character entry of the tokenizer's vocab (BPE, byte_fallback false, read from tokenizer.json).
Earlier refusals applied independently: no deps record; > 208 deps; a dep with neither record nor bank.
"""
import sys, os, json, pickle, time, re
import numpy as np
from collections import Counter, defaultdict

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT = os.path.dirname(os.path.abspath(__file__))
SH = "/data/scmd/shards/corpus_v5c"
TOK = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c/scmd/tok/artifacts/{}/tokenizer.json"


def alphabet(which):
    v = json.load(open(TOK.format(which), encoding="utf-8"))["model"]["vocab"]
    return {p for p in v if len(p) == 1}


def area(module):
    m = re.match(r"P2M\.Sol\.S_([^_.]+)", module or "")
    if m:
        return "P2M:" + m.group(1)
    m = re.match(r"Theorems\.Thm_([^_.]+)", module or "")
    if m:
        return "Thm:" + m.group(1)
    m = re.match(r"Definitions\.Def_([^_.]+)", module or "")
    if m:
        return "Def:" + m.group(1)
    return "mathlib"


def main():
    from scmd.data.premise import _from_source, render_premise, SOURCE, HYP
    t0 = time.time()
    A16 = alphabet("ms16k")
    A4 = alphabet("ms16kv4")
    print("alphabet ms16k", len(A16), "ms16kv4", len(A4), "v4 ⊇ 16k:", A16 <= A4)
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    types = pickle.load(open(f"{OUT}/idx_types.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    emitted = set(((pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)).tolist())
    cand = {o: b for o, b in blocks.items() if b[6]}
    non = {o: b for o, b in cand.items() if o not in emitted}
    print("candidates", len(cand), "emitted", len(emitted), "non-emitted", len(non))
    need = {(b[0], b[1]) for b in non.values()}
    deps = {}
    for line in open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8"):
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for d in rec.get("decls") or ():
            k = (d.get("module") or mod, d["full_name"])
            if k in need:
                deps[k] = tuple(d.get("deps") or ())
    bank = {}
    for line in open("/data/scmd/data/v5c/bank_merged_v5c.jsonl", encoding="utf-8"):
        r = json.loads(line)
        rows = r.get("rows") if isinstance(r, dict) and "rows" in r else [r]
        for x in rows or ():
            if isinstance(x, dict) and x.get("name") and x.get("hyp_type"):
                bank[x["name"]] = x["hyp_type"]
    print("bank", len(bank), round(time.time() - t0, 1), flush=True)
    c = Counter()
    per = []
    chars16 = Counter()
    for o, b in non.items():
        mod, name, fil, lib, stmt, proof, _ = b
        key = (mod, name)
        if key not in deps:
            c["pre:no_deps_record"] += 1
            reason = "no_deps_record"
        else:
            ds = deps[key]
            if len(ds) > 208:
                reason = "over_k"
            elif any(d not in types and d not in bank for d in ds):
                reason = "unrenderable"
            else:
                reason = None
        ds = deps.get(key, ())
        tgt = _from_source(name, stmt) if stmt.strip() else ""
        slot_texts = []
        for d in ds:
            if d in types:
                pp, src = types[d]
                slot_texts.append(render_premise(d, pp, style=SOURCE, stmt_source=src)[len(d):])
            elif d in bank:
                try:
                    slot_texts.append(render_premise(d, bank[d], style=HYP)[len(d):])
                except ValueError:
                    pass
        bad = {}
        for stream, txt in (("target", tgt), ("proof", proof), ("slot", "".join(slot_texts))):
            u = {ch for ch in txt if ch not in " \n" and ch not in A16}
            if u:
                bad[stream] = u
        allbad = set().union(*bad.values()) if bad else set()
        if allbad:
            c["U:any_unk_char"] += 1
            c[f"U:reason_{reason}"] += 1
            c[f"U:lib_{lib}"] += 1
            if reason is None:
                for ch in allbad:
                    chars16[ch] += 1
            per.append({"ord": o, "name": name, "module": mod, "lib": lib, "reason": reason,
                        "streams": sorted(bad), "chars": sorted(allbad),
                        "all_chars_ok_v4": all(ch in A4 for t in (tgt, proof, "".join(slot_texts))
                                                for ch in t if ch not in " \n")})
        else:
            c[f"clean:reason_{reason}"] += 1
    print(json.dumps(dict(sorted(c.items())), indent=1))
    json.dump({"counts": dict(c), "per": per, "chars16": {f"U+{ord(k):04X} {k}": v for k, v in chars16.most_common()}},
              open(f"{OUT}/t3_unk.json", "w"), indent=1, ensure_ascii=False)
    # emitted rows by area (denominator for loss rates)
    em_area = Counter(area(b[0]) for o, b in cand.items() if o in emitted)
    json.dump(dict(em_area), open(f"{OUT}/t3_emitted_area.json", "w"), indent=1)
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
