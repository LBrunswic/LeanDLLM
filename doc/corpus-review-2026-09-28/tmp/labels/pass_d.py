"""Pass D (labels lane): re-run the BUILD'S OWN label code on a random sample of corpus_v5c rows
and compare id-for-id with the shard's `proof`/`target` arrays.

Replicates `scmd/data/build.py:547-640` for one row: target occurrences from `target_refs` (non-cont,
`scmd/tok/corpus.py:273-285`), `gold_labels` for the target; `dep_occurrences(pointer_rules="v3",
resolved_refs=load_resolved_refs-shaped dict, ref_flags, ambient={inferInstance})` +
`gold_labels_with_spans` for the proof, with the HF tokenizer the build used (no `--pure`).
It also returns each proof pointer's PROVENANCE (resolved by an .ilean reference vs a v2 text
rule), which the shard cannot tell.

    PYTHONNOUSERSITE=1 python pass_d.py N_ROWS [seed]

Analysis, not evidence. No Lean.
"""
import json
import pickle
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

WT = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"
sys.path.insert(0, WT)
sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.build import target_text  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.tok.align import DepOccurrence, dep_occurrences, gold_labels, gold_labels_with_spans  # noqa: E402
from scmd.tok.corpus import antichain, proof_offset  # noqa: E402
from scmd.tok.hf import LeanTokenizer  # noqa: E402

from fetch import fetch  # noqa: E402

TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
OCC = Path("/data/scmd/data/v5c/ilean_full2/occurrences.jsonl")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
AMB = frozenset({"inferInstance"})


def main():
    n = int(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20260928
    t0 = time.time()
    reader = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
    V = reader.manifest.geometry.vocab_size
    ords = reader.decl_ords()
    rng = random.Random(seed)
    rows = sorted(rng.sample(range(len(reader)), n))
    want = {int(ords[i]): i for i in rows}
    recs = fetch(set(want), keys=("full_name", "module", "stmt_source", "pp_type", "proof_source",
                                  "spans", "char_end", "char_start", "decl_end", "decl_start"))
    idx = pickle.loads((TMP / "occ_deps_index.pkl").read_bytes())
    tok = LeanTokenizer.from_artifact("ms16k")
    c = Counter()
    ex = defaultdict(list)
    fo, fd = open(OCC, "rb"), open(DEPS, "rb")
    for o, i in sorted(want.items()):
        d = recs[o]
        mod, name = d.get("module") or d["_line_module"], d["full_name"]
        fo.seek(idx["occ"][(mod, name)])
        occ = json.loads(fo.readline())
        fd.seek(idx["deps"][mod])
        deps = next(x["deps"] for x in json.loads(fd.readline())["decls"] if x["full_name"] == name)
        slots = {dd: k for k, dd in enumerate(deps)}
        ex_ = reader.example(i)
        # target (build.py:554-583)
        tgt = target_text(d)
        skip = set(occ.get("target_cont") or ())
        tocc = []
        for k, (s0, e0, cst) in enumerate(occ.get("target_refs") or ()):
            if k in skip or cst not in slots:
                continue
            if tgt.startswith("_root_.", s0):
                s0 += len("_root_.")
            tocc.append(DepOccurrence(dep=cst, written=tgt[s0:e0], char_start=s0, char_end=e0))
        tids = gold_labels(tgt, tocc, slots, tok, V, base_names=deps)
        c["target_equal" if list(map(int, ex_["target"])) == tids else "target_DIFFERENT"] += 1
        # proof (build.py:592-640)
        proof = d["proof_source"]
        spans = d.get("spans") or ()
        used = {cc for sp in spans for cc in (sp.get("used_constants") or ())} if spans else None
        rr = {(int(a), int(b)): cst for a, b, cst in occ["refs"]}
        flags = {}
        for cls, key in (("label", "proof_label"), ("cont", "proof_cont")):
            for k in occ.get(key) or ():
                a, b, _c = occ["refs"][k]
                flags[(int(a), int(b))] = cls
        al = dep_occurrences(proof, deps, used_constants=used, stmt_source=d.get("stmt_source") or "",
                             uncertain=None, pointer_rules="v3", resolved_refs=rr, ambient=AMB, own=name,
                             ref_flags=flags or None)
        chain = [dict(sp, char_start=int(sp["char_start"]) - proof_offset(d),
                      char_end=int(sp["char_end"]) - proof_offset(d))
                 for sp in antichain(list(spans))] if spans else []
        pids, _ls = gold_labels_with_spans(proof, al.occurrences, slots, tok, V, base_names=deps,
                                           tactic_spans=chain)
        same = list(map(int, ex_["proof"])) == pids
        c["proof_equal" if same else "proof_DIFFERENT"] += 1
        if not same and len(ex["proof_diff"]) < 10:
            ex["proof_diff"].append({"row": i, "decl": name})
        # provenance of every applied proof occurrence
        res_starts = {a for (a, b) in rr}
        for oc in al.occurrences:
            s = oc.char_start
            by_ref = any(x in res_starts for x in (s, s - 7, s - 8, s - 1))
            c["occ_resolved" if by_ref else "occ_textrule"] += 1
        c["non_term"] += len(al.non_term)
        c["n_resolved_pointed"] += al.n_resolved_pointed
        c["n_projection_prefix"] += al.n_projection_prefix
        c["n_root_prefix"] += al.n_root_prefix
        c["rows"] += 1
    out = {"n": n, "seed": seed, "counts": dict(c), "examples": ex, "elapsed_s": round(time.time() - t0, 1)}
    (TMP / f"pass_d_{n}_{seed}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
