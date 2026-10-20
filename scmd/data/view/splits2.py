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

THE v6 SLICES (`assign_slices`, corpus v6a, option C; `doc/v6-gen1-briefs/M2-view-port.md` §4). Five
named splits, `schemas.V6_SLICES` = (mathlib, p2m, ns_euler, init, std), assigned at the DATABASE
level by const id over every filtered ok row, so every later view of the database `restrict`s to
them. A row is test-side in ITS OWN slice only (the slice its module belongs to: `slice_of`), and
train-side in every other; a `Definitions.**` row belongs to no slice and is train-only. The draws:
- `mathlib`: `[S43f]`'s test1000 carried over BY NAME (`name@module` where the fixture keyed it so;
  a name two v6 rows share holds BOTH out, counted `ambiguous`), with whether the carried row's
  `decl_uid` still matches recorded per entry (const ids are not stable across databases);
- `p2m`: whole `family_of` GROUPS (an FLT solution's sibling modules are one family), drawn in a
  seeded order until at least `sizes["p2m"]` rows are test-side;
- `ns_euler`, `init`, `std`: `random.Random(seed).sample(sorted(keys), n)` over each slice's rows.
One `random.Random(seed)`, consumed in that order. Then THE TWIN RULE (review F1, binding): a
held-out row's statement α-class has NO train-side member in any family — every member of a class
with a test member is held out in its own slice, so none of them is train-side in every slice, and `[S43e]`'s two guards are emitted as `stats` (`cross_split_alpha_twins`, which the rule
makes 0 by construction and which is re-counted rather than assumed, and `alpha_dups_within_train`).
A twin is pulled test-side in ITS OWN slice (never another: the evaluation side pools a
slice's rows by module root), counted per slice (`closed_by_alpha_class`); a class with a member of
no slice (`Definitions.**`) is dropped from the hold-out whole (`dropped_for_no_slice_twin`). The `mathlib` carry is by name AND statement alpha
digest (review F6: v5e is Lean v4.33.1, v6a v4.34.0 / mathlib 5ed29652): each entry records
`stmt_identical`, and the three counts name present / statement identical / statement changed are
reported.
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
#: the v6 five-slice assignment's format and its default draw sizes (the carried `mathlib` slice has
#: no size: it is whatever of test1000 resolves)
FORMAT_SLICES = "scmd-view-splits/3"
SLICE_SIZES: Mapping[str, int] = {"p2m": 500, "ns_euler": 250, "init": 1000, "std": 1000}
SLICE_SEED = 20261019


def slice_of(module: str) -> str | None:
    """The v6 slice a module's rows belong to, or None (`Definitions.**`: train-only)."""
    if module.startswith("Mathlib."):
        return "mathlib"
    if module.startswith("P2M.Sol."):
        return "p2m"
    if module in ("NavierStokes", "Euler") or module.startswith(("NavierStokes.", "Euler.")):
        return "ns_euler"
    if module.startswith("Init."):
        return "init"
    if module.startswith("Std."):
        return "std"
    return None


def splits_of(doc: Mapping[str, Any]) -> tuple[str, ...]:
    """The split names a splits document carries (`SPLITS` for a document written before the key)."""
    return tuple(doc.get("splits") or SPLITS)


def row_keys(rows: Sequence[Mapping[str, Any]]) -> dict[int, str]:
    """`c -> key`: the row's name, or `name@module` where two rows share a name (the evaluation
    population's keying, `scmd.eval.v5e_population.view_rows`)."""
    dup = collections.Counter(r["name"] for r in rows)
    return {int(r["c"]): (r["name"] if dup[r["name"]] == 1 else f"{r['name']}@{r['module']}") for r in rows}


def names_sha(names: Iterable[str]) -> str:
    return hashlib.sha256("\n".join(sorted(names)).encode("utf-8")).hexdigest()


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


def assign_slices(rows: Sequence[Mapping[str, Any]], *, seed: int = SLICE_SEED,
                  carry: Sequence[Mapping[str, Any]] = (), sizes: Mapping[str, int] | None = None,
                  slices: Sequence[str] | None = None) -> dict[str, Any]:
    """The v6 five-slice assignment (module docstring). `rows`: one per candidate row, `{c, module,
    name, alpha (hex), uid}`. `carry`: the fixture's entries for the `mathlib` slice, each
    `{key, decl_uid}` (`decl_uid` may be empty when unknown). `sizes`: the draw per drawn slice."""
    import random
    from scmd.common.schemas import V6_SLICES
    slices = tuple(slices or V6_SLICES)
    sizes = dict(SLICE_SIZES if sizes is None else sizes)
    ids = [int(r["c"]) for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("assign_slices: a const id appears twice")
    by_id = {int(r["c"]): r for r in rows}
    key_of = row_keys(rows)
    side = {c: {s: "train" for s in slices} for c in ids}
    own: dict[int, str | None] = {int(r["c"]): slice_of(r["module"]) for r in rows}
    pools: dict[str, list[int]] = {s: [] for s in slices}
    for r in rows:
        sl = own[int(r["c"])]
        if sl is not None:
            pools[sl].append(int(r["c"]))
    report: dict[str, dict[str, Any]] = {}
    # ---- mathlib: the carried population, by name ----
    by_name: dict[str, list[int]] = collections.defaultdict(list)
    by_name_mod: dict[tuple[str, str], list[int]] = collections.defaultdict(list)
    uid_of = {int(r["c"]): str(r.get("uid") or "") for r in rows}
    for r in rows:
        by_name[r["name"]].append(int(r["c"]))
        by_name_mod[(r["name"], r["module"])].append(int(r["c"]))
    car = {"n_entries": len(carry), "resolved": 0, "unresolved": [], "ambiguous": 0,
           "decl_uid_matched": 0, "decl_uid_known": 0, "outside_mathlib": 0,
           # review F6: name present / statement identical (alpha digest equal) / statement changed
           "name_present": 0, "statement_identical": 0, "statement_changed": 0, "alpha_known": 0,
           "entries": []}
    alpha_of = {int(r["c"]): str(r["alpha"]) for r in rows}
    test_ml: list[int] = []
    for e in carry:
        key = str(e["key"])
        if "@" in key:
            nm, mod = key.split("@", 1)
            cands = by_name_mod.get((nm, mod), [])
        else:
            cands = by_name.get(key, [])
        cands = [c for c in cands if own[c] == "mathlib"] if cands else []
        if not cands:
            car["unresolved"].append(key)
            car["outside_mathlib"] += bool(by_name.get(key.split("@", 1)[0]))
            continue
        car["resolved"] += 1
        car["name_present"] += 1
        car["ambiguous"] += len(cands) > 1
        want = str(e.get("decl_uid") or "")
        car["decl_uid_known"] += bool(want)
        matched = bool(want) and any(uid_of[c] == want for c in cands)
        car["decl_uid_matched"] += matched
        a_want = str(e.get("alpha") or "")
        car["alpha_known"] += bool(a_want)
        identical = bool(a_want) and any(alpha_of[c] == a_want for c in cands)
        car["statement_identical"] += identical
        car["statement_changed"] += bool(a_want) and not identical
        car["entries"].append({"key": key, "const_ids": sorted(cands), "decl_uid_matched": matched,
                               "stmt_identical": identical if a_want else None})
        test_ml.extend(cands)
    for c in test_ml:
        side[c]["mathlib"] = "test"
    report["mathlib"] = {"rule": "[S43f]'s test1000 carried over BY NAME (name@module where the fixture "
                                 "keyed it so) AND statement alpha digest (stmt_identical per entry; "
                                 "review F6); a name two v6 rows share holds both out", "carry": car,
                         "pool": len(pools["mathlib"])}
    rng = random.Random(int(seed))
    # ---- p2m: whole family_of groups ----
    groups: dict[str, list[int]] = collections.defaultdict(list)
    mod_of = {int(r["c"]): r["module"] for r in rows}
    for c in pools["p2m"]:
        groups[family_of(mod_of[c])].append(c)
    order = rng.sample(sorted(groups), len(groups)) if groups else []
    taken: list[str] = []
    n_p2m = 0
    for g in order:
        if n_p2m >= sizes.get("p2m", 0):
            break
        taken.append(g)
        for c in groups[g]:
            side[c]["p2m"] = "test"
        n_p2m += len(groups[g])
    report["p2m"] = {"rule": f"whole family_of groups in random.Random({seed})'s sample order of the sorted "
                             f"group names, until >= {sizes.get('p2m', 0)} rows", "groups_taken": taken,
                     "n_groups": len(groups), "pool": len(pools["p2m"]), "target": sizes.get("p2m", 0)}
    # ---- ns_euler, init, std: a seeded sample of keys ----
    for sl in ("ns_euler", "init", "std"):
        keys = sorted(key_of[c] for c in pools[sl])
        n = min(int(sizes.get(sl, 0)), len(keys))
        drawn = set(rng.sample(keys, n)) if n else set()
        c_of = {key_of[c]: c for c in pools[sl]}
        for k in drawn:
            side[c_of[k]][sl] = "test"
        report[sl] = {"rule": f"random.Random({seed}).sample(sorted(keys), {sizes.get(sl, 0)}) over the slice's "
                              "rows, after the slices before it consumed the same generator",
                      "pool": len(keys), "target": int(sizes.get(sl, 0)), "short": n < int(sizes.get(sl, 0))}
    # ---- THE TWIN RULE (F1): a held-out row's statement α-class has no train-side member ----
    # Every member of a class with a test member is held out in ITS OWN slice (never in another:
    # the evaluation side pools a slice's test rows by module root, WP-C's `slice_pools`), so none of
    # them is train-side in every slice. A class with a member of NO slice (`Definitions.**`) cannot
    # be held out that way: its test marks are dropped (the whole class trains) and counted.
    by_alpha: dict[str, list[int]] = collections.defaultdict(list)
    for r in rows:
        by_alpha[r["alpha"]].append(int(r["c"]))
    closed = {sl: 0 for sl in slices}
    dropped = {sl: 0 for sl in slices}
    dropped_classes = 0
    for members in by_alpha.values():
        if len(members) < 2 or not any(side[c][sl] == "test" for c in members for sl in slices):
            continue
        if any(own[c] is None for c in members):
            dropped_classes += 1
            for c in members:
                for sl in slices:
                    if side[c][sl] == "test":
                        side[c][sl] = "train"
                        dropped[sl] += 1
            continue
        for c in members:
            if side[c][own[c]] != "test":
                side[c][own[c]] = "test"
                closed[own[c]] += 1
    # re-counted, never assumed: a test row of any slice whose class has a TRAIN row (train-side in
    # every slice) anywhere; the rule above makes it 0, and the number is a pre-registered row
    trainable = {c for c in ids if all(side[c][sl] == "train" for sl in slices)}
    train_alpha = {alpha_of[c] for c in trainable}
    twins_vs_train = sum(1 for c in ids if c not in trainable and any(side[c][sl] == "test" for sl in slices)
                         and alpha_of[c] in train_alpha)
    if twins_vs_train:
        raise ValueError(f"the twin rule failed: {twins_vs_train} held-out rows share a statement alpha class "
                         "with a train row")
    for c in ids:
        if any(side[c][sl] == "test" for sl in slices if sl != own[c]):
            raise ValueError(f"row {c} is test-side outside its own slice")
    seen_keys: set[tuple[str, str]] = set()
    dups_in_train = 0
    for c in sorted(trainable):
        r = by_id[c]
        if "proof_key" in r:
            kk = (alpha_of[c], str(r["proof_key"]))
            dups_in_train += kk in seen_keys
            seen_keys.add(kk)
    # ---- what came out ----
    out_slices: dict[str, Any] = {}
    for sl in slices:
        test = sorted(c for c in ids if side[c][sl] == "test")
        names = sorted(key_of[c] for c in test)
        outside = sum(1 for c in test if own[c] != sl)
        out_slices[sl] = {**report.get(sl, {}), "n": len(test), "const_ids": test, "names": names,
                          "names_sha256": names_sha(names), "closed_by_alpha_class": closed[sl],
                          "dropped_for_no_slice_twin": dropped[sl], "test_outside_own_slice": outside}
    car["dropped_for_no_slice_twin"] = sum(1 for e in car["entries"]
                                           if not any(side[c]["mathlib"] == "test" for c in e["const_ids"]))
    twins = sum(1 for c in ids if sum(side[c][sl] == "test" for sl in slices) > 1)
    multi = sum(1 for c in ids if any(side[c][sl] == "test" for sl in slices if sl != own[c]))
    return {"format": FORMAT_SLICES, "scheme": "slices", "seed": int(seed), "splits": list(slices),
            "sizes": {k: int(v) for k, v in sizes.items()},
            "assignment_by_id": {str(c): side[c] for c in ids},
            "slices": out_slices,
            "stats": {"n_rows": len(rows), "n_per_slice_pool": {sl: len(pools[sl]) for sl in slices},
                      "n_no_slice": sum(1 for c in ids if own[c] is None),
                      "test_rows": {sl: out_slices[sl]["n"] for sl in slices},
                      "train_rows": sum(1 for c in ids if all(side[c][sl] == "train" for sl in slices)),
                      "closed_by_alpha_class": sum(closed.values()),
                      "dropped_for_no_slice_twin": sum(dropped.values()), "dropped_classes": dropped_classes,
                      "cross_slice_alpha_twins": twins, "test_outside_own_slice": multi,
                      # [S43e]'s two split guards, carried over as pre-registered rows (review F1)
                      "cross_split_alpha_twins": twins_vs_train,
                      "alpha_dups_within_train": dups_in_train,
                      "n_alpha_classes_shared": sum(1 for v in by_alpha.values() if len(v) > 1),
                      "carry": {k: v for k, v in car.items() if k != "entries"}}}


def audit(rows: Sequence[Mapping[str, Any]], doc: Mapping[str, Any]) -> dict[str, Any]:
    """The split keys re-derived from an assignment: α-duplicates inside train (statement alpha and
    proof both equal), cross-split α-twins (a test row whose statement's alpha digest a train row of
    the same split shares), and the novel-premises effect size."""
    side = {int(c): s for c, s in doc["assignment_by_id"].items()}
    names = splits_of(doc)
    train_all = [r for r in rows if all(side[int(r["c"])][s] == "train" for s in names)]
    seen, dups = set(), 0
    for r in train_all:
        key = (r["alpha"], r["proof_key"])
        dups += key in seen
        seen.add(key)
    twins = 0
    if doc.get("scheme") == "slices":
        # the v6 slices: a row is TRAIN when train-side in every slice (the run's universe), so a
        # held-out row's twins are counted against that set, over every slice at once
        train_alpha = {r["alpha"] for r in train_all}
        twins = sum(1 for r in rows if any(side[int(r["c"])][s] == "test" for s in names)
                    and r["alpha"] in train_alpha)
    else:
        for s in names:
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
                    "uid": str(consts[c].get("uid") or ""), "package": str(consts[c].get("package") or ""),
                    "alpha": bytes(shard.alpha[i]).hex(), "w": w,
                    "w_premise": [consts[x]["role"] == RL.THEOREM for x in w],
                    "w_names": [consts[x]["name"] for x in w], "proof_key": h.hexdigest()})
    return out


def database_candidates(layer: Any, spec: Any, *, log=None) -> list[dict[str, Any]]:
    """The rows `assign_slices` is assigned over at the DATABASE level: every row the spec's filters
    pass whose text status the spec serves (`[filters] statuses`), as `{c, module, name, alpha, uid,
    package}` — no proof is read, so a row a tokenizer later refuses, or one view's `duplicate` whose
    first copy another view refuses, still has a side. (`split_rows` over a built view gives that
    view's EMITTED rows only, which is why the base view's `--reuse` found rows with no side.)"""
    from scmd.data.view.source2 import RowFilters
    filters = RowFilters.from_spec(spec, repo_root=Path(__file__).resolve().parents[3])
    k = layer.consts
    unjudged: frozenset[str] = frozenset()
    if filters is not None and filters.exclude_unjudged:
        unjudged, _n = layer.unjudged_names()
    texts = layer.db.text_rows()
    out: list[dict[str, Any]] = []
    for i, row in enumerate(layer.db.rows()):
        t = next(texts)
        if t["row"] != i or t["c"] != row["const"]:
            raise ValueError(f"text row {i} is not aligned with its kernel row")
        if filters is not None and filters.refusal(row, t, str(row["name"]) in unjudged) is not None:
            continue
        if t["status"] not in spec.statuses or not t.get("proof"):
            continue
        c = int(row["const"])
        root = int(k.type_root[c])
        out.append({"c": c, "module": str(t["module"]), "name": layer.name(c),
                    "alpha": layer.dag.alpha_of(root).hex() if root >= 0 else f"noalpha:{c}",
                    "uid": bytes(k.decl_uid[c]).hex(), "package": layer.package_of(c)})
        if log is not None and (i + 1) % 200000 == 0:
            log(f"candidates: {i + 1} rows read, {len(out)} kept")
    return out


def write(shard_dir: str | Path, doc: Mapping[str, Any]) -> Path:
    import json
    p = Path(shard_dir) / "splits.json"
    p.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return p


def restrict(doc: Mapping[str, Any], rows: Sequence[Mapping[str, Any]], *, source: str,
             admit_missing: bool = False, held_alpha: Iterable[str] = ()) -> dict[str, Any]:
    """Another view's assignment, restricted to `rows`: a split is the database's, not a tokenizer's.

    Two views of one database differ only in the rows their tokenizers refuse (cst2k's base cuts what
    it cannot symbolise, which the stand-in serves). Assigned per view, `file` would hold out the
    first 5% of the families PRESENT, so one family refused whole would shift which families are
    test, and a row test-side in one view could be train-side, and so in the fit text, in another.
    So a view whose rows are a subset of a reference view's takes the reference's sides. Every row
    must have one, or this raises; the statistics are recounted over `rows`; `held_out_*` and the
    novel-premises effect size stay the reference's, which drew them.

    `admit_missing` (v6): a row the reference does NOT hold — two tokenizer stages refuse different
    rows, and `duplicate` keys on the ENCODED proof, so a view can emit a row another view's dedup
    cut — is admitted TRAIN-side in every slice, AFTER the twin check: a newcomer whose statement
    alpha class holds a held-out row (`held_alpha`: the alphas of the reference view's test rows,
    which the caller reads off that view) must not train, so it is held out in its OWN slice
    (counted `missing_twin_refused`) — a newcomer with no slice of its own is refused outright.
    Both counts are stats, so `cross_split_alpha_twins` stays 0 by construction."""
    side = doc["assignment_by_id"]
    names = splits_of(doc)
    missing = [int(r["c"]) for r in rows if str(int(r["c"])) not in side]
    admitted: dict[str, dict[str, str]] = {}
    n_admitted = n_twin = 0
    if missing and not admit_missing:
        raise ValueError(f"{len(missing)} rows have no side in {source} (first: {missing[:5]}): "
                         "the reference view must hold every row of this one")
    if missing:
        held = set(held_alpha)
        alpha_of = {int(r["c"]): str(r["alpha"]) for r in rows}
        mod_of = {int(r["c"]): str(r["module"]) for r in rows}
        # the twin check also reads the view's OWN rows that are held out in the reference
        held |= {alpha_of[int(r["c"])] for r in rows if str(int(r["c"])) in side
                 and any(side[str(int(r["c"]))][k] == "test" for k in names)}
        for c in missing:
            sides = {k: "train" for k in names}
            if alpha_of[c] in held:
                own = slice_of(mod_of[c])
                if own is None or own not in sides:
                    raise ValueError(f"row {c} ({mod_of[c]}) is absent from {source}, shares a statement "
                                     "alpha class with a held-out row and has no slice of its own to be "
                                     "held out in: refusing the split")
                sides[own] = "test"
                n_twin += 1
            else:
                n_admitted += 1
            admitted[str(c)] = sides
    ids = [int(r["c"]) for r in rows]
    out = {k: v for k, v in doc.items() if k not in ("assignment_by_id", "audit", "stats", "slices")}
    out["assignment_by_id"] = {str(c): dict(side[str(c)]) if str(c) in side else admitted[str(c)] for c in ids}
    out["assigned_on"] = source
    side = out["assignment_by_id"]
    st = dict(doc["stats"])
    st.update({"n_rows": len(ids),
               "test_rows": {s: sum(1 for c in ids if side[str(c)][s] == "test") for s in names},
               "train_rows": sum(1 for c in ids if all(side[str(c)][s] == "train" for s in names)),
               "reference_n_rows": doc["stats"]["n_rows"],
               "admitted_missing": n_admitted, "missing_twin_refused": n_twin})
    out["stats"] = st
    if "slices" in doc:
        # the v6 slices' membership, restricted to the rows present (a row the tokenizer refused
        # leaves its slice); the reference's count is kept beside
        have = set(ids)
        key_of = row_keys(rows)
        out["slices"] = {}
        for sl, e in doc["slices"].items():
            test = sorted({int(c) for c in e["const_ids"] if int(c) in have}
                          | {int(c) for c, v in admitted.items() if v.get(sl) == "test"})
            nm = sorted(key_of[c] for c in test)
            out["slices"][sl] = {**e, "n": len(test), "const_ids": test, "names": nm, "names_sha256": names_sha(nm),
                                 "reference_n": int(e["n"])}
    return out


def population_fixture(doc: Mapping[str, Any], manifest: Mapping[str, Any], *, splits_sha256: str) -> dict[str, Any]:
    """`tests/fixtures/eval_populations_v6.json`: one evaluation population per v6 slice, keyed by
    the view's row keys, with the view it was read on (M7 brief, Part 1(a))."""
    if "slices" not in doc:
        raise ValueError("population_fixture reads a five-slice assignment (`assign_slices`)")
    pops = {}
    for sl, e in doc["slices"].items():
        pops[sl] = {"n": int(e["n"]), "rule": e.get("rule"), "names": list(e["names"]),
                    "names_sha256": e["names_sha256"], "const_ids": [int(c) for c in e["const_ids"]],
                    "view_id": manifest["view"]["view_id"], "database_id": manifest["view"]["database_id"],
                    "view_stage": manifest.get("stage"), "splits_sha256": splits_sha256,
                    "tokenizer_id": (manifest.get("tokenizer") or {}).get("tokenizer_id")}
        # WP-H (X-080's bridge): the carried slice's PER-ENTRY record — which carried keys kept an
        # identical statement (alpha digest) and decl_uid across the pin change. The bridge check
        # reads `stmt_identical` from here and refuses when it is absent; the counts alone cannot
        # say WHICH rows are identical.
        car = e.get("carry") or {}
        if car.get("entries") is not None:
            pops[sl]["carry_entries"] = [{"key": str(x["key"]), "stmt_identical": x.get("stmt_identical"),
                                          "decl_uid_matched": bool(x.get("decl_uid_matched"))}
                                         for x in sorted(car["entries"], key=lambda x: str(x["key"]))]
    return {"_doc": ("The v6 held-out populations: every row test-side in each of the five database-level "
                     "slices (scmd.data.view.splits2.assign_slices), keyed by the view's row keys (name, "
                     "or name@module where two rows share a name). Written by `cli2 splits "
                     "--population-fixture` on the view named in each entry; re-derivable from "
                     "splits.json. The mathlib slice is [S43f]'s test1000 carried over by name."),
            "format": "scmd-v6-population/1", "seed": int(doc["seed"]), "slices": list(doc["splits"]),
            "populations": pops}


def train_rows(doc: Mapping[str, Any], shard, split_names: Sequence[str]) -> list[int]:
    side = doc["assignment_by_id"]
    return [i for i, c in enumerate(shard.const.tolist()) if all(side[str(c)][s] == "train" for s in split_names)]
