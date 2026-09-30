"""T10 — on T3's 20,000-row sample: how many proof pointers the ELABORATOR decided (.ilean, v3) vs the
text rules, and how many text-decided ones rewrite an abbreviated form (the [S15] uncertain-rule
exposure, since the build ran without it: SUMMARY deps_carry_uncertain = False). Analysis only."""
import collections, json, pickle, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd())); sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/tokenization")
import numpy as np
from common import OCC, AMB, OUT, ROLE, SHARD
from scmd.data import ilean_deps
from scmd.tok.align import dep_occurrences
P = pickle.load(open(Path(OUT) / "t2_for_t3.pkl", "rb"))
sd, deps_of = P["sample_decls"], P["deps"]
keys = {(str(d.get("module") or ""), d["full_name"]) for d in sd.values()}
refs, flags = {}, {}
with open(OCC) as fh:
    for line in fh:
        o = json.loads(line); k = (o["mod"], o["n"])
        if k in keys:
            rr = o["refs"]; refs[k] = {(int(a), int(b)): c for a, b, c in rr}
            fl = {}
            for cls, kk in (("label", "proof_label"), ("cont", "proof_cont")):
                for ix in o.get(kk) or ():
                    a, b, _c = rr[ix]; fl[(int(a), int(b))] = cls
            if fl: flags[k] = fl
amb = frozenset(ilean_deps.load_ambient(AMB)[0])
role = np.load(Path(SHARD) / "atlas.npz")["role"]
C = {rn: collections.Counter() for rn in ROLE.values()}
for i, d in sd.items():
    rn = ROLE[int(role[i])]; k = (str(d.get("module") or ""), d["full_name"]); deps = list(deps_of[k])
    spans = d.get("spans") or ()
    used = {c for sp in spans for c in (sp.get("used_constants") or ())} if spans else None
    al = dep_occurrences(d["proof_source"], deps, used_constants=used, stmt_source=d.get("stmt_source") or "",
                         uncertain=None, pointer_rules="v3", resolved_refs=refs.get(k, {}), ambient=amb,
                         own=d["full_name"], ref_flags=flags.get(k))
    rset = set(refs.get(k, {}))
    c = C[rn]
    for o in al.occurrences:
        c["occ"] += 1
        byref = (o.char_start, o.char_end) in rset
        c["by_ilean" if byref else "by_text_rule"] += 1
        if not byref and o.written != o.dep:
            c["text_rule_abbreviated"] += 1
    c["n_resolved_pointed"] += al.n_resolved_pointed
    c["ambiguous_atoms"] += len(al.ambiguous)
print(json.dumps({k: dict(v) for k, v in C.items()}, indent=1))
(Path(OUT) / "t10_ptr_origin.json").write_text(json.dumps({k: dict(v) for k, v in C.items()}, indent=1))
