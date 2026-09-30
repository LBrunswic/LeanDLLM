"""Re-derive corpus_v5c's corpus_id from its own manifest, and show which inputs are load-bearing:
ambient_version 1/2/3, the ambient_sha, the binary digest (stock vs skeleton), and the source order."""
import json, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.common.ids import corpus_id  # noqa: E402

m = json.load(open("/data/scmd/shards/corpus_v5c/manifest.json"))
e = m["extra"]
g = m["geometry"]
cfg = {"lp": g["lp"], "lt": g["lt"], "ly": g["ly"], "k_max": g["k_max"], "premise_style": e["premise_style"],
       "labels": e["labels"], "hyp_bank_sha": e["hyp_bank_sha"], "deps_sha": e["deps_sha"],
       "records_sha": e["records_sha"], "require_deps_record": True, "resolved_refs_sha": e["resolved_refs_sha"],
       "ambient_sha": e["ambient_sha"], "refuse_unrecorded_tactic_args": True, "deps_by_module": True}
src = [tuple(x) for x in e["sources"]]
base = dict(mathlib_rev="db584cd6d46c92f209a44c0f1c829460d327499d", repl_commit="bbeedf3",
            tokenizer_id_=m["tokenizer_id"], build_config=cfg, sources=src,
            repl_binary_sha256=e["repl_binary_sha256"])
out = {"manifest": m["corpus_id"]}
for av in (1, 2, 3):
    out[f"ambient_version={av}"] = corpus_id(ambient_version=av, **base)
skel = dict(base, repl_binary_sha256="c0e00824f299c7067565ad1cbd1949c5a25d7934db9d51c43a517b5c15bcb523")
out["ambient_version=2, skeleton binary"] = corpus_id(ambient_version=2, **skel)
sw = dict(base, sources=[src[0], src[2], src[1], src[3]])
out["ambient_version=2, flt sources reordered"] = corpus_id(ambient_version=2, **sw)
nb = dict(base, build_config={k: v for k, v in cfg.items() if k != "ambient_sha"})
out["ambient_version=2, no ambient_sha"] = corpus_id(ambient_version=2, **nb)
out["rederives_at_ambient_version"] = [k for k, v in out.items() if k != "manifest" and v == m["corpus_id"]]
print(json.dumps(out, indent=1))
