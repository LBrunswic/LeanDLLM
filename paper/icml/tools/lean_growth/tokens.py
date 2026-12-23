"""Bytes per token of Lean source under several tokenizers.

Draws whole `.lean` files at random (seed 0) from the HEAD snapshot of each source clone until
~BUDGET bytes per source, encodes each file with every tokenizer, and reports bytes/token per
source and pooled. Run with the `scmd-hf` interpreter (needs `tokenizers`).
Output: WORK/tokens.json.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from snapshot import DATES, WORK, blobs_at, load, read_blobs  # noqa: E402

HUB = Path("/data/scmd/data/x097/hub")
TOKENIZERS = {
    "qwen3": HUB / "Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218/tokenizer.json",
    "deepseek_prover_v2": next((HUB / "deepseek-ai").glob("DeepSeek-Prover-V2-7B@*/tokenizer.json")),
    "gpt2": Path("/data/scmd/tokbench/external/gpt2/tokenizer.json"),
    "cl100k": Path("/data/scmd/tokbench/external/cl100k/tokenizer.json"),
    "o200k": Path("/data/scmd/tokbench/external/o200k/tokenizer.json"),
}
SOURCES = [  # (repo, branch) — clones under WORK/clones
    ("leanprover-community/mathlib4", "master"),
    ("anthropics/fermats-last-theorem", "main"),
    ("leanprover-community/riemann-hypothesis", "original"),
    ("openai/math", "main"),
    ("AxiomMath/Stacks", "main"),
]
BUDGET = 1_000_000


def main():
    from tokenizers import Tokenizer
    toks = {k: Tokenizer.from_file(str(p)) for k, p in TOKENIZERS.items()}
    res = {"budget_bytes_per_source": BUDGET, "tokenizers": {k: str(p) for k, p in TOKENIZERS.items()},
           "per_source": {}}
    pooled = {k: 0 for k in toks}
    pooled_bytes = 0
    for repo, branch in SOURCES:
        rec = load(repo, branch)
        if rec is None:
            print("no snapshot for", repo, branch)
            continue
        blobs = blobs_at(rec, DATES[-1])
        shas = sorted(blobs)
        random.Random(0).shuffle(shas)
        pick, tot = [], 0
        for s in shas:
            if tot >= BUDGET:
                break
            if blobs[s] > 200_000:
                continue
            pick.append(s)
            tot += blobs[s]
        counts = {k: 0 for k in toks}
        nbytes = 0
        for s, data in read_blobs(repo, pick):
            text = data.decode("utf-8", "replace")
            nbytes += len(data)
            for k, t in toks.items():
                counts[k] += len(t.encode(text, add_special_tokens=False).ids)
        res["per_source"][f"{repo}@{branch}"] = {
            "files": len(pick), "bytes": nbytes,
            "bytes_per_token": {k: nbytes / v for k, v in counts.items()}}
        for k in toks:
            pooled[k] += counts[k]
        pooled_bytes += nbytes
        print(repo, branch, len(pick), nbytes, {k: round(nbytes / v, 3) for k, v in counts.items()},
              flush=True)
    res["pooled"] = {"bytes": pooled_bytes,
                     "bytes_per_token": {k: pooled_bytes / v for k, v in pooled.items()}}
    (WORK / "tokens.json").write_text(json.dumps(res, indent=1))
    print("pooled", {k: round(v, 3) for k, v in res["pooled"]["bytes_per_token"].items()})


if __name__ == "__main__":
    main()
