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

DESIGN A (`assign_slices_a`, the v6b encode view; maintainer 2026-10-24, pre-registered in
`doc/v6b-holdout-2026-10-24.md` before this code). A THIRD SIDE, `held`: held out of training and
evaluated nowhere, written in EVERY slice of a held row. A row is still trainable iff `train` in every
slice and a slice's population is still its `test` rows, so every reader of a `/2` or `/3` document
reads it exactly as before, and a reader that means "not trainable" says `!= "train"`. The draws:
- `mathlib`: the carry above (evaluated); v5e's held FAMILIES and every row whose write-set names a v5e
  held PREMISE are `held` (the v5e view's `held_out_families` / `held_out_premises`, by name);
- `p2m`: S0's families, CARRIED by name from the spec (a redraw over another candidate set shares
  none of them);
- `ns_euler`, `init`, `std`: whole MODULES in v5e's seeded family-hash order (`module_order`), counted
  over the VIEW's rows (`count_ids`), until the target. No random generator is consumed.
Then the twin rule extended (`assign_slices_a`'s docstring): S0's closure for the row-unit slices,
`held` for everything a module draw or a held row pulls out. Format `scmd-view-splits/4`.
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
#: the three sides. `held` (design A only) is neither of the other two: not trainable, in no population
TRAIN, TEST, HELD = "train", "test", "held"
#: design A's documents (`assign_slices_a`): sides may read `held`
FORMAT_SLICES_HELD = "scmd-view-splits/4"
#: design A's module-drawn slices and their row targets, counted over the view's rows
MODULE_SIZES_A: Mapping[str, int] = {"ns_euler": 250, "init": 1000, "std": 1000}
#: design A's slices evaluated BY TARGET (name, family), where S0's α-closure stays evaluated
ROW_UNIT_A: tuple[str, ...] = ("mathlib", "p2m")


def trainable(sides: Mapping[str, str], names: Iterable[str]) -> bool:
    """A row trains iff it is `train` in every named split (a `held` or `test` side holds it out)."""
    return all(sides[s] == TRAIN for s in names)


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


def _carry_mathlib(rows: Sequence[Mapping[str, Any]], carry: Sequence[Mapping[str, Any]],
                   own: Mapping[int, str | None]) -> tuple[dict[str, Any], list[int]]:
    """The `mathlib` slice's carry (S0's and design A's alike): `(record, const ids test-side)`.
    Each entry resolves BY NAME (`name@module` where the fixture keyed it so) among the Mathlib rows;
    a name two rows share holds both out; `decl_uid` and the statement alpha are compared per entry."""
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
    return car, test_ml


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
    car, test_ml = _carry_mathlib(rows, carry, own)
    alpha_of = {int(r["c"]): str(r["alpha"]) for r in rows}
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


# ══ design A (the v6b encode view; `doc/v6b-holdout-2026-10-24.md`) ══════════════════════════════
def module_order(modules: Iterable[str], seed: int) -> list[str]:
    """The distinct modules in v5e's seeded family-hash order — `assign`'s `file` order: by
    `(_h(seed, "file:" + family_of(m)), family_of(m))`, the module name last (an FLT family of
    several modules keeps them adjacent; an Init/Std/NS module is its own family)."""
    return sorted(set(modules), key=lambda m: (_h(seed, "file:" + family_of(m)), family_of(m), m))


def assign_slices_a(rows: Sequence[Mapping[str, Any]], *, seed: int = SLICE_SEED,
                    carry: Sequence[Mapping[str, Any]] = (), p2m_families: Sequence[str] = (),
                    module_sizes: Mapping[str, int] | None = None, held_families: Iterable[str] = (),
                    held_premise_names: Iterable[str] = (), count_ids: Iterable[int] | None = None,
                    slices: Sequence[str] | None = None) -> dict[str, Any]:
    """Design A over `rows` (`{c, module, name, alpha, uid}`, plus `w_names` — the names the row's
    write-set holds — wherever the premise hold-out must see them, and `proof_key` where present).

    SEEDS. `T` (evaluated, `test` in the row's own slice): the carried `mathlib` names
    (`_carry_mathlib`), every `p2m` row of a carried family (`p2m_families`), and every row of each
    module-drawn slice's taken modules — the slice's modules holding >= 1 COUNTED row
    (`count_ids`, default every row) in `module_order`, taken whole while fewer than
    `module_sizes[slice]` counted rows are taken. `H` (held, not evaluated): every row whose
    `family_of(module)` is in `held_families`, and every row whose `w_names` names one of
    `held_premise_names`. `T` wins over `H` (the row stays evaluated); a `held` row is `held` in
    EVERY slice, whatever its own.

    THE TWIN RULE. Per statement-alpha class with >= 2 rows and a `T` or `H` member: if no member is
    `H`, none is `T` in a module-drawn slice and some member has no slice, S0's drop (every `T`
    member trains, `dropped_for_no_slice_twin`); otherwise every member that is neither `T` nor `H`
    is pulled out — `test` in its own slice when that slice is evaluated by target (`ROW_UNIT_A`) and
    the class has a `T` member in such a slice (S0's closure, `closed_by_alpha_class`), `held`
    otherwise (`held_by_alpha_class`). So a module-drawn population is exactly its taken modules'
    rows. Four guards are re-counted and raise when non-zero: `cross_split_alpha_twins`,
    `test_outside_own_slice`, `same_module_train_siblings`, `held_premise_gold_in_train`."""
    from scmd.common.schemas import V6_SLICES
    slices = tuple(slices or V6_SLICES)
    sizes = {k: int(v) for k, v in (MODULE_SIZES_A if module_sizes is None else module_sizes).items()}
    bad = [s for s in sizes if s not in slices or s in ROW_UNIT_A]
    if bad:
        raise ValueError(f"assign_slices_a: module draw for {bad}, which is not a module-drawn slice of {slices}")
    row_unit = tuple(s for s in slices if s not in sizes)
    ids = [int(r["c"]) for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("assign_slices_a: a const id appears twice")
    by_id = {int(r["c"]): r for r in rows}
    key_of = row_keys(rows)
    own: dict[int, str | None] = {int(r["c"]): slice_of(r["module"]) for r in rows}
    own = {c: (s if s in slices else None) for c, s in own.items()}
    mod_of = {int(r["c"]): str(r["module"]) for r in rows}
    alpha_of = {int(r["c"]): str(r["alpha"]) for r in rows}
    pools: dict[str, list[int]] = {s: [] for s in slices}
    for c in ids:
        if own[c] is not None:
            pools[own[c]].append(c)
    count_set = None if count_ids is None else {int(c) for c in count_ids}
    counted = (lambda c: True) if count_set is None else (lambda c: c in count_set)
    T: set[int] = set()
    # ---- mathlib: the carried names (S0's carry) ----
    car, test_ml = _carry_mathlib(rows, carry, own)
    T.update(test_ml)
    # ---- p2m: S0's families, carried by name ----
    fams = list(dict.fromkeys(str(f) for f in p2m_families))
    famset, present = set(fams), set()
    for c in pools.get("p2m", ()):
        f = family_of(mod_of[c])
        if f in famset:
            T.add(c)
            present.add(f)
    absent = [f for f in fams if f not in present]
    # ---- ns_euler, init, std: whole modules in v5e's family-hash order, counted over the view ----
    taken: dict[str, list[str]] = {}
    n_counted: dict[str, int] = {}
    for sl, target in sizes.items():
        n_of = collections.Counter(mod_of[c] for c in pools[sl] if counted(c))
        take, n = [], 0
        for m in module_order(n_of, seed):
            if n >= target:
                break
            take.append(m)
            n += n_of[m]
        taken[sl], n_counted[sl] = take, n
        tk = set(take)
        T.update(c for c in pools[sl] if mod_of[c] in tk)
    # ---- mathlib's v5e hold-out: held families and held premises' citers ----
    hf, hp = set(held_families), set(held_premise_names)
    H_fam = {int(r["c"]) for r in rows if family_of(r["module"]) in hf}
    H_prem = {int(r["c"]) for r in rows if hp and any(n in hp for n in (r.get("w_names") or ()))}
    H = H_fam | H_prem
    side = {c: {s: TRAIN for s in slices} for c in ids}
    for c in T:
        side[c][own[c]] = TEST
    for c in H - T:
        side[c] = {s: HELD for s in slices}
    # ---- the twin rule ----
    by_alpha: dict[str, list[int]] = collections.defaultdict(list)
    for c in ids:
        by_alpha[alpha_of[c]].append(c)
    closed = {sl: 0 for sl in slices}
    dropped = {sl: 0 for sl in slices}
    dropped_classes = 0
    alpha_held: set[int] = set()
    dropped_rows: set[int] = set()
    for members in by_alpha.values():
        if len(members) < 2:
            continue
        tm = [c for c in members if c in T]
        if not tm and not any(c in H for c in members):
            continue
        has_h = any(c in H for c in members)
        module_t = any(own[c] in sizes for c in tm)
        if not has_h and not module_t and any(own[c] is None for c in members):
            dropped_classes += 1
            for c in tm:
                side[c][own[c]] = TRAIN
                dropped[own[c]] += 1
                dropped_rows.add(c)
            continue
        row_unit_t = any(own[c] in row_unit for c in tm)
        for c in members:
            if c in T or c in H:
                continue
            if own[c] in row_unit and row_unit_t:
                side[c][own[c]] = TEST
                closed[own[c]] += 1
            else:
                side[c] = {s: HELD for s in slices}
                alpha_held.add(c)
    # ---- the guards, re-counted ----
    train_ids = {c for c in ids if trainable(side[c], slices)}
    train_alpha = {alpha_of[c] for c in train_ids}
    twins_vs_train = sum(1 for c in ids if c not in train_ids and alpha_of[c] in train_alpha)
    if twins_vs_train:
        raise ValueError(f"the twin rule failed: {twins_vs_train} held-out rows share a statement alpha class "
                         "with a train row")
    outside = sum(1 for c in ids if any(side[c][sl] == TEST for sl in slices if sl != own[c]))
    if outside:
        raise ValueError(f"{outside} rows are test-side outside their own slice")
    train_mods = {mod_of[c] for c in train_ids}
    siblings = sum(1 for sl in sizes for c in ids if side[c][sl] == TEST and mod_of[c] in train_mods)
    if siblings:
        raise ValueError(f"{siblings} module-drawn evaluated rows have a trainable row in their module")
    gold_in_train = sum(1 for c in train_ids if hp and any(n in hp for n in (by_id[c].get("w_names") or ())))
    if gold_in_train:
        raise ValueError(f"{gold_in_train} trainable rows name a held premise in their write-set")
    seen_keys: set[tuple[str, str]] = set()
    dups_in_train = 0
    for c in sorted(train_ids):
        if "proof_key" in by_id[c]:
            kk = (alpha_of[c], str(by_id[c]["proof_key"]))
            dups_in_train += kk in seen_keys
            seen_keys.add(kk)
    held_ids = {c for c in ids if all(side[c][s] == HELD for s in slices)}
    held_by_own: dict[str, int] = collections.Counter(own[c] or "none" for c in held_ids)
    # ---- what came out ----
    rules = {"mathlib": "[S43f]'s test1000 carried over BY NAME (name@module where the fixture keyed it so) "
                        "AND statement alpha digest, as S0; v5e's held families and held premises' citers "
                        "are `held` (design A)",
             "p2m": "S0's family_of groups, carried by name from the spec (design A)"}
    out_slices: dict[str, Any] = {}
    for sl in slices:
        test = sorted(c for c in ids if side[c][sl] == TEST)
        names = sorted(key_of[c] for c in test)
        e: dict[str, Any] = {"rule": rules.get(sl, f"whole modules in v5e's family-hash order (seed {seed}), "
                                                    f"counted over the view's rows until >= {sizes.get(sl)} "
                                                    "(design A)"),
                             "unit": "module" if sl in sizes else ("name" if sl == "mathlib" else "family"),
                             "n": len(test), "const_ids": test, "names": names, "names_sha256": names_sha(names),
                             "closed_by_alpha_class": closed[sl], "dropped_for_no_slice_twin": dropped[sl],
                             "test_outside_own_slice": 0, "pool": len(pools[sl])}
        if sl == "mathlib":
            e["carry"] = car
        if sl == "p2m":
            e["families"], e["families_absent"] = fams, absent
        if sl in sizes:
            e.update(modules_taken=taken[sl], target=sizes[sl], n_counted=n_counted[sl])
        out_slices[sl] = e
    if "mathlib" in out_slices:
        car["dropped_for_no_slice_twin"] = sum(1 for e in car["entries"]
                                               if not any(side[c]["mathlib"] == TEST for c in e["const_ids"]))
    return {"format": FORMAT_SLICES_HELD, "scheme": "slices", "design": "A", "seed": int(seed),
            "splits": list(slices), "sizes": dict(sizes),
            "assignment_by_id": {str(c): side[c] for c in ids},
            "slices": out_slices,
            "held_out": {"modules": taken, "p2m_families": fams, "p2m_families_absent": absent,
                         "v5e_families": sorted(hf), "n_v5e_premise_names": len(hp)},
            "held_modules": sorted({m for v in taken.values() for m in v}),
            "held_out_premise_names": sorted(hp),
            "stats": {"n_rows": len(ids), "n_per_slice_pool": {sl: len(pools[sl]) for sl in slices},
                      "n_no_slice": sum(1 for c in ids if own[c] is None),
                      "test_rows": {sl: out_slices[sl]["n"] for sl in slices},
                      "held_rows": len(held_ids), "held_by_own_slice": dict(sorted(held_by_own.items())),
                      "held_by_reason": {"v5e_family": len(H_fam & held_ids), "v5e_premise": len(H_prem & held_ids),
                                         "alpha": len(alpha_held)},
                      "train_rows": len(train_ids),
                      "closed_by_alpha_class": sum(closed.values()), "held_by_alpha_class": len(alpha_held),
                      "dropped_for_no_slice_twin": sum(dropped.values()), "dropped_classes": dropped_classes,
                      "cross_split_alpha_twins": twins_vs_train, "test_outside_own_slice": outside,
                      "same_module_train_siblings": siblings, "held_premise_gold_in_train": gold_in_train,
                      "alpha_dups_within_train": dups_in_train,
                      "n_alpha_classes_shared": sum(1 for v in by_alpha.values() if len(v) > 1),
                      "count_over": {"n": len(ids) if count_set is None else len(count_set & set(ids)),
                                     "rule": "every row" if count_set is None else "the view's rows"},
                      "carry": {k: v for k, v in car.items() if k != "entries"}}}


#: the keys a design-A `[splits]` table may carry (`design_a_params`); any other is refused
DESIGN_A_KEYS = frozenset({"scheme", "design", "seed", "carry", "carry_key", "p2m_families", "v5e_view_id",
                           "tokenizer_fit_exception", *MODULE_SIZES_A})


def design_a_params(sp: Mapping[str, Any]) -> dict[str, Any]:
    """A spec's `[splits]` table, validated for design A: `scheme = "slices"`, `design = "A"`, the
    carried `p2m_families` (non-empty, distinct), the pinned `v5e_view_id`, the module targets
    (default `MODULE_SIZES_A`); a `p2m` size is refused (p2m is carried, not drawn), and so is any
    key this design does not read."""
    import re
    if sp.get("scheme") != "slices" or sp.get("design") != "A":
        raise ValueError(f"[splits] is not design A (scheme {sp.get('scheme')!r}, design {sp.get('design')!r})")
    if "p2m" in sp:
        raise ValueError("[splits] p2m: p2m is carried by family under design A (p2m_families), never drawn")
    extra = sorted(set(sp) - DESIGN_A_KEYS)
    if extra:
        raise ValueError(f"[splits] keys {extra} are not read by design A")
    fams = sp.get("p2m_families")
    if not isinstance(fams, (list, tuple)) or not fams or len(set(map(str, fams))) != len(fams):
        raise ValueError("[splits] p2m_families must be a non-empty list of distinct family names")
    vid = str(sp.get("v5e_view_id") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", vid):
        raise ValueError(f"[splits] v5e_view_id must be the v5e view's 64-hex view_id, got {vid!r}")
    sizes = {}
    for sl, d in MODULE_SIZES_A.items():
        v = int(sp.get(sl, d))
        if v < 1:
            raise ValueError(f"[splits] {sl} must be a positive row target, got {v}")
        sizes[sl] = v
    return {"seed": int(sp.get("seed", SLICE_SEED)), "module_sizes": sizes,
            "p2m_families": tuple(str(f) for f in fams), "v5e_view_id": vid,
            "carry": str(sp.get("carry", "tests/fixtures/eval_populations_v5e.json")),
            "carry_key": str(sp.get("carry_key", "test1000")),
            "tokenizer_fit_exception": dict(sp.get("tokenizer_fit_exception") or {})}


def v5e_holdout(view_dir: str | Path) -> dict[str, Any]:
    """The v5e view's hold-out as design A reads it: its `held_out_families` and its
    `held_out_premises` NAMED through its own `consts.jsonl` (a premise the view's consts do not
    hold — gold only in rows the view never emitted — is counted, not chased)."""
    import json
    view_dir = Path(view_dir)
    man = json.loads((view_dir / "manifest.json").read_text(encoding="utf-8"))
    doc = json.loads((view_dir / "splits.json").read_text(encoding="utf-8"))
    want = {int(p) for p in doc.get("held_out_premises") or ()}
    name_of: dict[int, str] = {}
    with open(view_dir / "consts.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            if int(o["c"]) in want:
                name_of[int(o["c"])] = str(o["name"])
    return {"view_id": str((man.get("view") or {}).get("view_id", "")),
            "families": sorted(str(f) for f in doc.get("held_out_families") or ()),
            "premise_names": sorted(set(name_of.values())), "n_premises": len(want),
            "n_premises_unresolved": len(want - set(name_of))}


def overlay_view_rows(over: Sequence[Mapping[str, Any]],
                      view_rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Database candidates with the VIEW's own write-set (`w_names`) and `proof_key` wherever the
    view emitted the row: the view's `W` is what a training row's gold is, so the premise hold-out
    reads it exactly; a candidate the view did not emit keeps its kernel premises. Every view row
    must be a candidate."""
    vr = {int(r["c"]): r for r in view_rows}
    have = {int(r["c"]) for r in over}
    missing = sorted(set(vr) - have)
    if missing:
        raise ValueError(f"{len(missing)} view rows are not database candidates (first {missing[:5]})")
    out = []
    for r in over:
        v = vr.get(int(r["c"]))
        r2 = dict(r)
        if v is not None:
            r2["w_names"] = list(v.get("w_names") or ())
            if "proof_key" in v:
                r2["proof_key"] = v["proof_key"]
        out.append(r2)
    return out


def fit_exposure(doc: Mapping[str, Any], fit_doc: Mapping[str, Any], *, source: str,
                 sha256: str) -> dict[str, Any]:
    """The evaluated rows of `doc` (test-side in their own slice) that were TRAIN in the tokenizer's
    fit split (`fit_doc`, the split its card names: a row is train when train-side in every split),
    by slice; a row the fit split does not hold is counted apart."""
    fit = fit_doc["assignment_by_id"]
    fnames = splits_of(fit_doc)
    by_slice = {sl: 0 for sl in splits_of(doc)}
    n_ev = n_in = n_abs = 0
    for c, v in doc["assignment_by_id"].items():
        sls = [sl for sl, x in v.items() if x == TEST]
        if not sls:
            continue
        n_ev += 1
        f = fit.get(str(c))
        if f is None:
            n_abs += 1
        elif trainable(f, fnames):
            n_in += 1
            by_slice[sls[0]] += 1
    return {"fit_split_source": str(source), "fit_split_sha256": str(sha256), "evaluated_rows": n_ev,
            "evaluated_rows_in_fit": n_in, "evaluated_rows_absent_from_fit_split": n_abs, "by_slice": by_slice}


def audit(rows: Sequence[Mapping[str, Any]], doc: Mapping[str, Any]) -> dict[str, Any]:
    """The split keys re-derived from an assignment: α-duplicates inside train (statement alpha and
    proof both equal), cross-split α-twins (a test row whose statement's alpha digest a train row of
    the same split shares), and the novel-premises effect size. A design-A document (`held` sides)
    also re-counts `v6b.held_premise_gold_in_train` (a trainable row whose `w_names` names a held
    premise) and `v6b.same_module_train_siblings` (a module-drawn evaluated row with a trainable row
    in its module) over `rows`."""
    side = {int(c): s for c, s in doc["assignment_by_id"].items()}
    names = splits_of(doc)
    train_all = [r for r in rows if all(side[int(r["c"])][s] == "train" for s in names)]
    seen, dups = set(), 0
    for r in train_all:
        if "proof_key" not in r:
            continue
        key = (r["alpha"], r["proof_key"])
        dups += key in seen
        seen.add(key)
    twins = 0
    if doc.get("scheme") == "slices":
        # the v6 slices: a row is TRAIN when train-side in every slice (the run's universe), so a
        # held-out row's twins are counted against that set, over every slice at once; a held-out row
        # is one NOT trainable (`test`, or design A's `held`: the same predicate on a /3 document)
        train_alpha = {r["alpha"] for r in train_all}
        twins = sum(1 for r in rows if any(side[int(r["c"])][s] != "train" for s in names)
                    and r["alpha"] in train_alpha)
        if doc.get("format") == FORMAT_SLICES_HELD:
            hp = set(doc.get("held_out_premise_names") or ())
            gold = sum(1 for r in train_all if hp and any(n in hp for n in (r.get("w_names") or ())))
            mods = {sl for sl, e in (doc.get("slices") or {}).items() if e.get("unit") == "module"}
            train_mods = {r["module"] for r in train_all}
            sib = sum(1 for r in rows for sl in mods if side[int(r["c"])].get(sl) == TEST
                      and r["module"] in train_mods)
            st = doc["stats"]
            return {"v5e.alpha_dups_within_train": dups, "v5e.cross_split_alpha_twins": twins,
                    "v6b.held_premise_gold_in_train": gold, "v6b.same_module_train_siblings": sib,
                    "v5e.novel_premises_auc_deviation": st.get("novel_premises_auc_deviation"),
                    "novel_premises_auc": st.get("novel_premises_auc")}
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


def database_candidates(layer: Any, spec: Any, *, log=None, premises: bool = False) -> list[dict[str, Any]]:
    """The rows `assign_slices` is assigned over at the DATABASE level: every row the spec's filters
    pass whose text status the spec serves (`[filters] statuses`), as `{c, module, name, alpha, uid,
    package}` — no proof is read, so a row a tokenizer later refuses, or one view's `duplicate` whose
    first copy another view refuses, still has a side. (`split_rows` over a built view gives that
    view's EMITTED rows only, which is why the base view's `--reuse` found rows with no side.)
    `premises` (design A) adds `w_names`: the printed names of the kernel row's `premises` (premise
    rule v3), the write-set a candidate the view never emitted is judged by (`overlay_view_rows`)."""
    pname: dict[int, str] = {}

    def _names(ps) -> list[str]:
        out = []
        for p in ps or ():
            p = int(p)
            n = pname.get(p)
            if n is None:
                n = pname[p] = layer.name(p)
            out.append(n)
        return out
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
        if premises:
            out[-1]["w_names"] = _names(row.get("premises"))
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
    Both counts are stats, so `cross_split_alpha_twins` stays 0 by construction.

    A design-A reference (`held` sides, `FORMAT_SLICES_HELD`): a newcomer is `held` in every slice —
    never evaluated — when it lies in a taken module (`held_modules`), names a held premise in its
    `w_names` (`held_out_premise_names`) or twins a row that is not trainable; otherwise it trains.
    Counted `missing_held`; nothing is refused, `held` having no slice to be held out in."""
    side = doc["assignment_by_id"]
    names = splits_of(doc)
    missing = [int(r["c"]) for r in rows if str(int(r["c"])) not in side]
    admitted: dict[str, dict[str, str]] = {}
    n_admitted = n_twin = n_held = 0
    design_a = doc.get("format") == FORMAT_SLICES_HELD
    if missing and not admit_missing:
        raise ValueError(f"{len(missing)} rows have no side in {source} (first: {missing[:5]}): "
                         "the reference view must hold every row of this one")
    if missing and design_a:
        held = set(held_alpha)
        held |= {str(r["alpha"]) for r in rows if str(int(r["c"])) in side
                 and not trainable(side[str(int(r["c"]))], names)}
        hmods = set(doc.get("held_modules") or ())
        hp = set(doc.get("held_out_premise_names") or ())
        by_c = {int(r["c"]): r for r in rows}
        for c in missing:
            r = by_c[c]
            if (str(r["module"]) in hmods or str(r["alpha"]) in held
                    or any(n in hp for n in (r.get("w_names") or ()))):
                admitted[str(c)] = {k: HELD for k in names}
                n_held += 1
            else:
                admitted[str(c)] = {k: TRAIN for k in names}
                n_admitted += 1
    elif missing:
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
    if design_a:
        held_ids = [c for c in ids if all(side[str(c)][s] == HELD for s in names)]
        st.update({"held_rows": len(held_ids), "missing_held": n_held,
                   "held_by_own_slice": dict(sorted(collections.Counter(
                       (slice_of(str(r["module"])) or "none") for r in rows
                       if all(side[str(int(r["c"]))][s] == HELD for s in names)).items()))})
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
            "populations": pops, **({"design": str(doc["design"])} if doc.get("design") else {})}


def train_rows(doc: Mapping[str, Any], shard, split_names: Sequence[str]) -> list[int]:
    side = doc["assignment_by_id"]
    return [i for i, c in enumerate(shard.const.tolist()) if all(side[str(c)][s] == "train" for s in split_names)]
