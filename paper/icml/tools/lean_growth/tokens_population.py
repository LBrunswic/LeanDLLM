"""Population-weighted bytes/token: a BYTE-weighted random sample (seed 0) of distinct blobs from
the head's deduplicated set at the last date, so the estimate is unbiased for the total the
figure reports (which is dominated by large, often generated, files). Each drawn blob contributes
the tokens/byte of its first 256 KB; the estimate is the mean over draws (draws are already
byte-weighted). Run with the scmd-hf interpreter. Output: WORK/tokens_population.json.
"""
from __future__ import annotations

import base64
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ghapi import WORK, get  # noqa: E402
from measure import head_records  # noqa: E402
from snapshot import DATES, blobs_at, read_blobs  # noqa: E402
from tokens import TOKENIZERS  # noqa: E402

N_DRAWS = 150
PREFIX = 256 * 1024


def live_set(recs, hist, date):
    from measure import ts
    from snapshot import end_of
    t = ts(end_of(date))
    owner = {}
    firsts = {v[1] for v in hist.values()}
    for h, b, r in sorted(recs, key=lambda x: x[0]["full_name"] not in firsts):
        for sha, sz in blobs_at(r, date).items():
            if sha in owner:
                continue
            hv = hist.get(sha)
            if hv is not None and hv[0] <= t and hv[1] != h["full_name"]:
                owner[sha] = None
                continue
            owner[sha] = (h["full_name"], r["backend"], sz)
    return {k: v for k, v in owner.items() if v is not None}


def measure_draws(toks, owner, n, seed, cache):
    keys = sorted(owner)
    rng = random.Random(seed)
    draws = rng.choices(keys, weights=[owner[k][2] for k in keys], k=n)
    per = []
    for sha in draws:
        if sha in cache:
            per.append(cache[sha])
            continue
        name, backend, sz = owner[sha]
        data = None
        if backend == "clone":
            data = next(read_blobs(name, [sha]))[1]
        elif sz <= 90_000_000:
            bl = get(f"/repos/{name}/git/blobs/{sha}")
            if bl and bl.get("encoding") == "base64":
                data = base64.b64decode(bl["content"])
        if not data:
            continue
        text = data[:PREFIX].decode("utf-8", "ignore")
        nb = len(text.encode()) or 1
        cache[sha] = {"sha": sha, "repo": name, "size": sz, "prefix_bytes": nb,
                      "tokens_per_byte": {k: len(t.encode(text, add_special_tokens=False).ids) / nb
                                          for k, t in toks.items()}}
        per.append(cache[sha])
    return per


def main():
    from tokenizers import Tokenizer
    toks = {k: Tokenizer.from_file(str(p)) for k, p in TOKENIZERS.items()}
    hist = json.loads((WORK / "history.json").read_text())
    _, recs = head_records()
    cache = {}
    old = WORK / "tokens_population.json"
    if old.exists():
        for d in json.loads(old.read_text()).get("draws", []):
            cache[d["sha"]] = d
    res = {"n_draws_per_date": N_DRAWS, "prefix_bytes": PREFIX, "by_date": {}}
    for i, date in enumerate(DATES):
        owner = live_set(recs, hist, date)
        per = measure_draws(toks, owner, N_DRAWS, i, cache)
        bpt = {k: 1 / (sum(p["tokens_per_byte"][k] for p in per) / len(per)) for k in toks}
        res["by_date"][date] = {"n_used": len(per), "bytes_per_token": bpt,
                                "draw_repos_top": sorted({p["repo"] for p in per})[:30]}
        print(date, len(per), {k: round(v, 3) for k, v in bpt.items()}, flush=True)
    res["draws"] = list(cache.values())
    old.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
