"""The v5e view's splits, keyed by database const_id (plan Phase 5, "splits.py"; Q5).

What changed from v5d's (`scmd.data.view.splits`, kept as it is for the v5d builder):
- **α-classes on the ALPHA digest.** Two rows whose statements are the same kernel term up to binder
  names (`dag/alpha.b16` of the statement) are one class, and a class never straddles a split: any
  member test-side takes every member test-side, in both splits. v5d keyed classes on the statement's
  print and its spans, which two α-equal statements printed differently escape.
- **The novel-premises bound is an effect size** (Q5, adopted 2026-10-04 and disclosed as set after
  v5d's measurement): the held-out premises' names must not be a lexicographic slice, measured as the
  Mann-Whitney AUC of their name ranks against the other candidates', with `|AUC − 0.5| ≤ 0.05`.
  v5d's p-value test (`novel_premises_lexicographic_p`) rejects any effect at 101,323 candidates.

Unchanged: `file` holds out 5% of module families by a seeded hash (`splits.family_of`);
`novel_premises` takes premises (gold theorems) rarest first, ties by a seeded hash, until 5% of the
rows are test-side; the frozen evaluation populations are forced test-side.
"""
from __future__ import annotations

import collections
import hashlib
import math
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from scmd.data.view.splits import family_of, frozen_names  # noqa: F401  (re-exported)

SPLITS = ("file", "novel_premises")
FORMAT = "scmd-view-splits/2"


def _h(seed: int, key: str) -> int:
    return int.from_bytes(hashlib.blake2b(f"{seed}\0{key}".encode(), digest_size=8).digest(), "big")


def rank_auc(held: Sequence[str], rest: Sequence[str]) -> float | None:
    """P(a held-out name sorts after a candidate's), ties half: 0.5 for a draw blind to the name."""
    n1, n2 = len(held), len(rest)
    if not n1 or not n2:
        return None
    allv = sorted([(s, 1) for s in held] + [(s, 0) for s in rest])
    r1, i = 0.0, 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        r1 += (i + 1 + j) / 2.0 * sum(1 for k in range(i, j) if allv[k][1])
        i = j
    return (r1 - n1 * (n1 + 1) / 2.0) / (n1 * n2)


def assign(rows: Sequence[Mapping[str, Any]], *, seed: int, frac_file: float = 0.05,
           frac_novel: float = 0.05, frozen: Iterable[str] = (), novel_auc_max: float = 0.05) -> dict[str, Any]:
    """`rows`: one per example, `{c, module, name, alpha (hex), w, w_premise (bools), w_names}`."""
    ids = [int(r["c"]) for r in rows]
    by_id = {int(r["c"]): r for r in rows}
    side = {c: {"file": "train", "novel_premises": "train"} for c in ids}
    fams = sorted({family_of(r["module"]) for r in rows}, key=lambda f: (_h(seed, "file:" + f), f))
    held_fams = set(fams[:math.ceil(frac_file * len(fams))])
    for r in rows:
        if family_of(r["module"]) in held_fams:
            side[int(r["c"])]["file"] = "test"
    cites: dict[int, list[int]] = collections.defaultdict(list)
    names: dict[int, str] = {}
    for r in rows:
        for g, is_p, nm in zip(r["w"], r["w_premise"], r["w_names"]):
            if is_p:
                cites[int(g)].append(int(r["c"]))
                names[int(g)] = nm
    order = sorted(cites, key=lambda p: (len(cites[p]), _h(seed, f"premise:{p}"), p))
    want = math.ceil(frac_novel * len(rows))
    held_prem: list[int] = []
    test_rows: set[int] = set()
    for p in order:
        if len(test_rows) >= want:
            break
        held_prem.append(p)
        test_rows.update(cites[p])
    for c in test_rows:
        side[c]["novel_premises"] = "test"
    frozen = set(frozen)
    frozen_rows = {int(r["c"]) for r in rows if r["module"].startswith("Mathlib.") and r["name"] in frozen}
    for c in frozen_rows:
        side[c] = {"file": "test", "novel_premises": "test"}
    by_alpha: dict[str, list[int]] = collections.defaultdict(list)
    for r in rows:
        by_alpha[r["alpha"]].append(int(r["c"]))
    n_closed = 0
    for members in by_alpha.values():
        if len(members) < 2:
            continue
        for s in SPLITS:
            if any(side[c][s] == "test" for c in members):
                for c in members:
                    if side[c][s] != "test":
                        side[c][s] = "test"
                        n_closed += 1
    held_set = set(held_prem)
    auc = rank_auc(sorted(names[p] for p in held_prem), sorted(names[p] for p in cites if p not in held_set))
    return {"format": FORMAT, "seed": seed, "splits": list(SPLITS),
            "frac": {"file": frac_file, "novel_premises": frac_novel},
            "assignment_by_id": {str(c): side[c] for c in ids},
            "held_out_families": sorted(held_fams), "held_out_premises": held_prem,
            "frozen_rows": sorted(frozen_rows),
            "stats": {"n_rows": len(rows), "n_families": len(fams), "n_held_families": len(held_fams),
                      "n_candidate_premises": len(cites), "n_held_premises": len(held_prem),
                      "test_rows": {s: sum(1 for c in ids if side[c][s] == "test") for s in SPLITS},
                      "train_rows": sum(1 for c in ids if all(side[c][s] == "train" for s in SPLITS)),
                      "closed_by_alpha_class": n_closed, "frozen_rows": len(frozen_rows),
                      "n_alpha_classes_shared": sum(1 for v in by_alpha.values() if len(v) > 1),
                      "novel_premises_auc": None if auc is None else round(auc, 6),
                      "novel_premises_auc_deviation": None if auc is None else round(abs(auc - 0.5), 6),
                      "novel_premises_auc_max": novel_auc_max,
                      "novel_premises_passes": None if auc is None else abs(auc - 0.5) <= novel_auc_max}}


def audit(rows: Sequence[Mapping[str, Any]], doc: Mapping[str, Any]) -> dict[str, Any]:
    """The split keys re-derived from an assignment: α-duplicates inside train (statement alpha and
    proof both equal), cross-split α-twins (a test row whose statement's alpha digest a train row of
    the same split shares), and the novel-premises effect size."""
    side = {int(c): s for c, s in doc["assignment_by_id"].items()}
    train_all = [r for r in rows if all(side[int(r["c"])][s] == "train" for s in SPLITS)]
    seen, dups = set(), 0
    for r in train_all:
        key = (r["alpha"], r["proof_key"])
        dups += key in seen
        seen.add(key)
    twins = 0
    for s in SPLITS:
        train_alpha = {r["alpha"] for r in rows if side[int(r["c"])][s] == "train"}
        twins += sum(1 for r in rows if side[int(r["c"])][s] == "test" and r["alpha"] in train_alpha)
    st = doc["stats"]
    return {"v5e.alpha_dups_within_train": dups, "v5e.cross_split_alpha_twins": twins,
            "v5e.novel_premises_auc_deviation": st.get("novel_premises_auc_deviation"),
            "novel_premises_auc": st.get("novel_premises_auc")}


def split_rows(shard) -> list[dict[str, Any]]:
    """The rows `assign`/`audit` read, from a built `scmd-view/2` shard."""
    from scmd.data.view import roles as RL
    consts = shard.consts
    out = []
    for i in range(len(shard)):
        c = int(shard.const[i])
        w = [int(x) for x in shard.ex("w", i)]
        h = hashlib.blake2b(digest_size=16)
        h.update(shard.ex("proof", i).tobytes())
        h.update(shard.ex("proof_holes", i).tobytes())
        out.append({"c": c, "module": shard.modules[int(shard.module[i])], "name": consts[c]["name"],
                    "alpha": bytes(shard.alpha[i]).hex(), "w": w,
                    "w_premise": [consts[x]["role"] == RL.THEOREM for x in w],
                    "w_names": [consts[x]["name"] for x in w], "proof_key": h.hexdigest()})
    return out


def write(shard_dir: str | Path, doc: Mapping[str, Any]) -> Path:
    import json
    p = Path(shard_dir) / "splits.json"
    p.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return p


def restrict(doc: Mapping[str, Any], rows: Sequence[Mapping[str, Any]], *, source: str) -> dict[str, Any]:
    """Another view's assignment, restricted to `rows`: a split is the database's, not a tokenizer's.

    Two views of one database differ only in the rows their tokenizers refuse (cst2k's base cuts what
    it cannot symbolise, which the stand-in serves). Assigned per view, `file` would hold out the
    first 5% of the families PRESENT, so one family refused whole would shift which families are
    test, and a row test-side in one view could be train-side, and so in the fit text, in another.
    So a view whose rows are a subset of a reference view's takes the reference's sides. Every row
    must have one, or this raises; the statistics are recounted over `rows`; `held_out_*` and the
    novel-premises effect size stay the reference's, which drew them."""
    side = doc["assignment_by_id"]
    missing = [int(r["c"]) for r in rows if str(int(r["c"])) not in side]
    if missing:
        raise ValueError(f"{len(missing)} rows have no side in {source} (first: {missing[:5]}): "
                         "the reference view must hold every row of this one")
    ids = [int(r["c"]) for r in rows]
    out = {k: v for k, v in doc.items() if k not in ("assignment_by_id", "audit", "stats")}
    out["assignment_by_id"] = {str(c): dict(side[str(c)]) for c in ids}
    out["assigned_on"] = source
    st = dict(doc["stats"])
    st.update({"n_rows": len(ids),
               "test_rows": {s: sum(1 for c in ids if side[str(c)][s] == "test") for s in SPLITS},
               "train_rows": sum(1 for c in ids if all(side[str(c)][s] == "train" for s in SPLITS)),
               "reference_n_rows": doc["stats"]["n_rows"]})
    out["stats"] = st
    return out


def train_rows(doc: Mapping[str, Any], shard, split_names: Sequence[str]) -> list[int]:
    side = doc["assignment_by_id"]
    return [i for i, c in enumerate(shard.const.tolist()) if all(side[str(c)][s] == "train" for s in split_names)]
