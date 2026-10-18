"""D5 — are the two none_deep epoch-16 checkpoints the same weights? (the S43h ptr reader gave identical counts)."""
import json, sys, hashlib
import torch
out = {}
sd = {}
for s in (1, 2):
    p = f"/data/scmd/runs/s43h-nonedeep-s{s}/ckpt-archive/step_00040368.pt"
    t = torch.load(p, map_location="cpu", weights_only=False)
    tens = t["tensors"] if isinstance(t, dict) and "tensors" in t else t
    if not isinstance(tens, dict):
        tens = getattr(t, "tensors", None) or t
    keys = sorted(k for k in tens if isinstance(tens[k], torch.Tensor))
    sd[s] = {k: tens[k] for k in keys}
    out[f"seed{s}"] = {"path": p, "n_tensors": len(keys),
                       "sha256_file": hashlib.sha256(open(p, "rb").read()).hexdigest()[:16],
                       "meta_git": str((t.get("meta") or {}).get("git_sha", ""))[:12] if isinstance(t, dict) else ""}
    print(s, out[f"seed{s}"], file=sys.stderr)
common = sorted(set(sd[1]) & set(sd[2]))
n_eq = sum(torch.equal(sd[1][k], sd[2][k]) for k in common)
maxabs = max(float((sd[1][k].float() - sd[2][k].float()).abs().max()) for k in common if sd[1][k].shape == sd[2][k].shape)
ema_keys = [k for k in common if "ema" in k.lower()]
out["compare"] = {"common_tensors": len(common), "bitwise_equal_tensors": n_eq, "max_abs_diff": maxabs,
                  "ema_keys_sample": ema_keys[:5], "example_keys": common[:5]}
print(json.dumps(out, indent=1))
