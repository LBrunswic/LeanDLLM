"""CPU smoke on the rebuilt training view (22d64a79…): contract, batches, a short training loop.
No run store, no lease — the source and the objective only."""
import sys, time, json, math
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5e-train")
import torch
from scmd.train import v5e as V
from scmd.model.scmd import build
from scmd.model.objective import MdlmObjective

VIEW_ROOT = "/data/scmd/scratch/v5e/view"; SHARD = "v5e-ml-b5-cst2k-encode3"
VID = "545a1e673ea1b6fbf3cba6a522b9341627db8cf2fd2f6f44d4f4c518377b38b3"
class Host:
    shard_root = VIEW_ROOT
class Spec:
    def __init__(self, tier):
        self.shard, self.model_tier, self.tokenizer = SHARD, tier, "cst2k"
        self.view_id, self.seed, self.k_bucket, self.k_choices = VID, 0, True, ""
        self.split, self.n_examples, self.effective_batch = "file,novel_premises", 161461, 16
        self.len_bucket = True
    @property
    def split_names(self):
        return tuple(p for p in self.split.split(",") if p)
torch.manual_seed(0); torch.set_num_threads(8)
tier = sys.argv[1] if len(sys.argv) > 1 else "small_v5e"
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 30
t0 = time.time()
src = V.V5eSource.from_host(Host(), Spec(tier))
print("source ok", f"{time.time()-t0:.1f}s", "n_examples", src.n_examples, json.dumps({k: src.info[k] for k in src.info if k in ("arm","n_core","view_code_same")}))
model = build(tier)
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
obj = MdlmObjective(p_tac=0.0, seed=0, eos_terminator=True, pad_weight=0.1)
rows = list(src.universe)
import random; random.Random(0).shuffle(rows)
losses, gold, shapes = [], [], []
for s in range(steps):
    b = src(rows[s*8:(s+1)*8])
    shapes.append((tuple(b["target"].shape), tuple(b["proof"].shape), tuple(b["premise"].shape)))
    out = obj(model, b)
    loss = out.loss_sum / max(1, out.n_examples) if hasattr(out, "n_examples") else out.loss_sum
    opt.zero_grad(); loss.backward(); opt.step()
    losses.append(float(loss)); gold.append(out.ptr_gold_n)
print("shapes (first 5):", shapes[:5])
print("loss first5", [round(x,3) for x in losses[:5]], "last5", [round(x,3) for x in losses[-5:]])
print("gold pointer positions per step (min/mean):", min(gold), sum(gold)/len(gold))
print("stats:", dict(src.stats))
print(f"total {time.time()-t0:.1f}s")

# gold decode with and without bare-name resolution (the eval harness's path), on 300 seeded rows
from scmd.data.view.source2 import Scmdb5Layer
from scmd.eval.v5e_draw import bare_resolvers, DrawConfig, gold_text
layer = Scmdb5Layer("/data/scmd/scratch/v5e/ml/release-b5", expect_database_id=src.shard.manifest["view"]["database_id"])
tok = src.shard.tokenizer(); bare_of = bare_resolvers(layer); dcfg = DrawConfig(n=1)
n = root_plain = root_bare = err = 0
for r in rows[:300]:
    try:
        a = gold_text(src, r, dcfg, tok=tok, name_parts=layer.parts)
        b = gold_text(src, r, dcfg, tok=tok, name_parts=layer.parts, bare_of=bare_of)
    except Exception as e:
        err += 1; continue
    n += 1; root_plain += a.count("_root_."); root_bare += b.count("_root_.")
print(f"gold decode on {n} rows ({err} errors): `_root_.` occurrences plain {root_plain}, with bare resolver {root_bare}")
