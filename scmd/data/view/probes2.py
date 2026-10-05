"""The `[S43e]` tell probes on a built v5e view: can a gold slot be told from a distractor without
reading it as Lean? (`v5e.surface_probe_auc_folded_max`; draft gate `doc/v5e-S43e-draft-2026-10-04.md`.)

Measured on ASSEMBLED examples (`assemble2.V5eAssembler`, the training path), the default draw, the
`none` arm, epoch 99, seed 0, over the first `n_rows` train rows of the `file` split. For every
example with both gold and distractor slots, each probe's within-example AUC (gold above distractor,
ties half) is taken, and the mean over examples is FOLDED, `max(a, 1 − a)`: a ranking that puts gold
below distractors tells as much as one above. Context slots are not compared (they are neither).

The probes:
- `[S43d]`'s four, re-read over views: `bank_regex` (the v5c review's regex on the decoded view),
  `rest_begins_colon` (the view starts `: `), `slot_len` (tokens), `n_reference_tokens` (index, core
  and `⟨c⟩` tokens in the slot);
- the one the DRAFT row 12 adds: `carries_equations` (NC-21), with `n_companions`;
- E3's relational tell: `n_shown_relations`, the shown rows (slots and target) the slot's type
  mentions or whose type mentions it — what a target-first context leaks (E3: 0.88 at c_max 16);
- `family` (print or term) and `role` (each role's gold rate, cross-fitted);
- `combined`: a cross-fitted logistic regression on all of them (E3b's instrument).
`v5e.surface_probe_auc_folded_max` is the largest folded AUC of a single probe ([S43d]'s definition);
`combined` is reported beside it (stricter). Each draw is measured, and F twice more with strata
refined by constant-mention density and by family (`assemble2.STRATA`).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

#: verbatim from the v5c review (`scmd.data.view.probes.BANK_REGEX`)
BANK_REGEX = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')
SINGLE = ("bank_regex", "rest_begins_colon", "slot_len", "n_reference_tokens", "carries_equations",
          "n_companions", "n_shown_relations", "family", "role")


def within_auc(groups: Sequence[tuple[list[float], list[float]]]) -> float | None:
    """Mean over groups of P(gold > distractor) with ties half; groups lacking a side are skipped."""
    vals = []
    for pos, neg in groups:
        if not pos or not neg:
            continue
        if any(v != v for v in pos) or any(v != v for v in neg):
            raise ValueError("a NaN probe value: within-example AUC is undefined")
        allv = sorted([(v, 1) for v in pos] + [(v, 0) for v in neg])
        r, i = 0.0, 0
        while i < len(allv):
            j = i + 1
            while j < len(allv) and allv[j][0] == allv[i][0]:
                j += 1
            r += (i + 1 + j) / 2.0 * sum(1 for k in range(i, j) if allv[k][1])
            i = j
        n1, n2 = len(pos), len(neg)
        vals.append((r - n1 * (n1 + 1) / 2.0) / (n1 * n2))
    return sum(vals) / len(vals) if vals else None


def _logit_fit(X, y, l2=1e-2, iters=30):
    import numpy as np
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(Z @ w, -30, 30)))
        g = Z.T @ (y - p) - l2 * w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + l2 * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w += step
        if np.abs(step).max() < 1e-7:
            break
    return w, mu, sd


def _logit_score(m, X):
    import numpy as np
    w, mu, sd = m
    return np.column_stack([np.ones(len(X)), (X - mu) / sd]) @ w


def slot_text(tok, ids, V: int, family: int) -> str:
    """A slot's stream after its handle, as text, every name `⟨·⟩`: what `bank_regex` reads. The
    stand-in joins its symbols (a print's are its text, a term's are spaced); cst2k decodes its merged
    ids to base symbols and renders them (a print byte for byte, a term's symbols spaced)."""
    ids = [int(t) for t in ids]
    if not hasattr(tok, "alphabet"):
        sym = [tok.id_to_symbol(t) if t < V else "⟨·⟩" for t in ids]
        return "".join(sym) if family == 0 else " ".join(sym)
    from scmd.tok.cst.decode import ids_to_symbols
    from scmd.tok.cst.symbols import render
    keys, slots = ids_to_symbols(ids, tok.alphabet, tok.token_view, tok.self_id)
    if family == 0:
        return render(keys, ["⟨·⟩"] * len(slots))
    out = []
    for k in keys:
        if k == "P":
            out.append("⟨·⟩")
        elif k[0] == "n" and out and out[-1].isdigit():
            out[-1] += k[1:]
        else:
            out.append(k[1:] if len(k) > 1 else k)
    return " ".join(out)


def slot_rows(a, asm, shard, tok) -> list[dict[str, Any]]:
    """One feature row per gold or distractor slot of assembled example `a`."""
    V = asm.V
    shown = set(a.slot_consts) | {a.const_id}
    trefs = {c: set(int(x) for x in shard.u("trefs", c)) for c in a.slot_consts}
    trefs[a.const_id] = set(int(x) for x in shard.ex("trefs", a.i))
    out = []
    for j, c in enumerate(a.slot_consts):
        tier = a.tiers[j]
        if tier == "context":
            continue
        pos = shard.u_pos[c]
        toks = a.premises[j]
        rest = [t for t in toks[1:]]
        text = slot_text(tok, rest, V, int(shard.u_family[pos]))
        n_rel = sum(1 for x in trefs[c] if x in shown and x != c) + \
            sum(1 for y in shown if y != c and c in trefs.get(y, ()))
        out.append({"ex": a.i, "gold": tier == "gold", "bank_regex": float(bool(BANK_REGEX.search(" " + text))),
                    "rest_begins_colon": float(text.startswith(": ")), "slot_len": float(len(toks)),
                    "n_reference_tokens": float(sum(1 for t in toks if t >= V)),
                    "carries_equations": float(int(shard.u_comp[pos]) & 1),
                    "n_companions": float(shard.u_ncomp[pos]), "n_shown_relations": float(n_rel),
                    "family": float(shard.u_family[pos]), "role_id": int(shard.u_role[pos])})
    return out


def measure(rows: list[dict[str, Any]]) -> dict[str, Any]:
    import numpy as np
    by_ex: dict[int, list[dict]] = {}
    for r in rows:
        by_ex.setdefault(r["ex"], []).append(r)
    ex_ids = sorted(by_ex)
    half = {e: (k % 2 == 0) for k, e in enumerate(ex_ids)}
    # role: each role's gold rate, fitted on the other half (cross-fitted)
    rate = {True: Counter(), False: Counter()}
    tot = {True: Counter(), False: Counter()}
    for r in rows:
        h = half[r["ex"]]
        rate[h][r["role_id"]] += r["gold"]
        tot[h][r["role_id"]] += 1
    for r in rows:
        o = not half[r["ex"]]
        r["role"] = rate[o][r["role_id"]] / tot[o][r["role_id"]] if tot[o][r["role_id"]] else 0.5
    out: dict[str, Any] = {"n_examples": len(ex_ids), "n_slots": len(rows),
                           "n_gold": sum(r["gold"] for r in rows), "probes": {}}
    for p in SINGLE:
        groups = [([r[p] for r in by_ex[e] if r["gold"]], [r[p] for r in by_ex[e] if not r["gold"]])
                  for e in ex_ids]
        a = within_auc(groups)
        out["probes"][p] = {"auc_within": None if a is None else round(a, 4),
                            "folded": None if a is None else round(max(a, 1 - a), 4)}
    feats = ["slot_len", "n_reference_tokens", "carries_equations", "n_companions", "n_shown_relations",
             "family", "bank_regex", "rest_begins_colon"]
    X = np.array([[np.log1p(max(0.0, r[f])) if f in ("slot_len", "n_reference_tokens", "n_shown_relations",
                                                     "n_companions") else r[f] for f in feats]
                  + [float(r["role_id"] == k) for k in range(11)] for r in rows], dtype=float)
    y = np.array([float(r["gold"]) for r in rows])
    hm = np.array([half[r["ex"]] for r in rows])
    sc = np.zeros(len(rows))
    if len(rows) and hm.any() and (~hm).any():
        for tr in (hm, ~hm):
            sc[~tr] = _logit_score(_logit_fit(X[tr], y[tr]), X[~tr])
    for r, s in zip(rows, sc):
        r["combined"] = float(s)
    groups = [([r["combined"] for r in by_ex[e] if r["gold"]], [r["combined"] for r in by_ex[e] if not r["gold"]])
              for e in ex_ids]
    a = within_auc(groups)
    out["probes"]["combined"] = {"auc_within": None if a is None else round(a, 4),
                                 "folded": None if a is None else round(max(a, 1 - a), 4)}
    folded = [v["folded"] for v in out["probes"].values() if v["folded"] is not None]
    out["max_folded"] = max(folded) if folded else None
    out["max_folded_s43d_four_and_equations"] = max(
        (out["probes"][p]["folded"] for p in ("bank_regex", "rest_begins_colon", "slot_len",
                                              "n_reference_tokens", "carries_equations")
         if out["probes"][p]["folded"] is not None), default=None)
    return out


def run(spec_path: str, view: str, *, n_rows: int = 20000, cores_dir: str | None = None, log=print,
        draws: Sequence[str] | None = None, epoch: int = 99, seed: int = 0, h_rows: int = 5000) -> dict[str, Any]:
    from scmd.data.view import splits2 as S
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(spec_path)
    shard = Shard2(view)
    tok = shard.tokenizer()
    doc = json.loads((Path(view) / "splits.json").read_text(encoding="utf-8"))
    train = S.train_rows(doc, shard, ["file"])
    # a SEEDED sample of the train rows: the shard is in database order, so its first rows are a few
    # neighbouring modules, and their tells are those modules' (on 4A the first 6,000 and the first
    # 20,000 train rows gave bank_regex 0.542 and 0.591)
    import random
    sample = sorted(random.Random(seed).sample(list(train), min(n_rows, len(train))))
    out: dict[str, Any] = {"view_id": shard.manifest["view"]["view_id"], "epoch": epoch, "seed": seed,
                           "arm": "none", "n_rows": len(sample), "h_rows": min(h_rows, len(sample)),
                           "sample": "seeded (seed) sample of the file split's train rows",
                           "split": "file/train", "draws": {}}
    variants = [(how, how, "role_len") for how in (draws or (spec.draw, *spec.report_draws))]
    if not draws:
        variants.append((f"{spec.draw}+refs", spec.draw, "role_len_refs"))
        variants.append((f"{spec.draw}+family", spec.draw, "role_family_len"))
    for label, how, strata in variants:
        # the BM25 tier is slow: a seeded subset of the sample, not its first rows (database order)
        rows_here = sample if not how.startswith("H") else \
            sorted(random.Random(seed + 1).sample(sample, min(h_rows, len(sample))))
        from scmd.data.view.build2 import vocab_size
        asm = V5eAssembler(shard, Arm("none", ()), vocab_size=vocab_size(tok), self_id=tok.self_id,
                           pool_rows=train, H=spec.index_pool, k_max=spec.k_max, buckets=spec.k_buckets,
                           c_max=spec.c_max, draw=how, strict=False, strata=strata, cutoff=spec.cutoff)
        rows: list[dict] = []
        for n, i in enumerate(rows_here):
            a = asm.assemble(i, seed=seed, epoch=epoch)
            rows.extend(slot_rows(a, asm, shard, tok))
            if (n + 1) % 5000 == 0:
                log(f"probes {label}: {n + 1}/{len(rows_here)}")
        m = measure(rows)
        m["fallbacks"] = dict(asm.pool.fallbacks)
        m["draw"], m["strata"], m["n_rows"] = how, strata, len(rows_here)
        out["draws"][label] = m
        log(f"probes {label}: max folded {m['max_folded']}", json.dumps(m["probes"]))
    d = out["draws"].get(spec.draw, {})
    # [S43d]'s definition: the largest folded AUC of a single pre-registered probe; `combined`
    # (a logistic over all of them, E3b's instrument) is reported beside it, and is stricter
    singles = [v["folded"] for k_, v in d.get("probes", {}).items() if k_ != "combined" and v["folded"] is not None]
    out["v5e.surface_probe_auc_folded_max"] = max(singles) if singles else None
    out["surface_probe_combined_folded"] = (d.get("probes", {}).get("combined") or {}).get("folded")
    h = out["draws"].get("H_match") or out["draws"].get("H_top")
    out["v5e.retrieval_hard_tier_tell"] = None if h is None else h.get("max_folded")
    return out
