"""Arm 3's gates beyond `[S43e]`'s rows, and its report-only rows (plan cozy-humming-stardust §B
"Gates before training"). Reads the deep view and the training view it must pair with (545a1e67);
writes one JSON. CPU only.

GATED (each `{measured, bound, pass}`):
  * shared data: every `examples/*` file of the reference byte-identical in the deep view (manifest
    sha AND re-hashed from disk), `splits.json` sha 50e6e397…, the rows train-side in both splits
    (161,461), the tokenizer (e0e67e4c…, V 2,560);
  * the population carries: the test1000 rule re-drawn on the deep view gives names sha 6d09b412…;
  * `universe_unk_tokens = 0`: no `<unk>` in any universe slot stream;
  * target-D1 coverage: the share of examples whose every showable target-D1 row is shown,
    >= 0.95 (print family) and >= 0.85 (term family), E3b's rule;
  * the tell: the probes' `v5e.surface_probe_auc_folded_max` <= 0.60 AND <= comparator + 0.03;
  * index overflow (the audit's `v5e.index_overflow_frac` <= 0.001 at H 1,024).
REPORT-ONLY (deep beside the reference, same rows, same loads): unanchored target constants per
example by role, companion coverage, the `premise_cut` share, Lp-capped slot tokens per example, the K
mix, and the phase-1 / phase-2 context split.

    python tools/measure/v5e_deep/deep_gates.py --view <deep> --ref <545a1e67 view> --out <json>
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import statistics as st
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

SPLITS_SHA = "50e6e397c5d225923b85b68afe7b611cfb31571cdbb20b1eca31a182d0288abd"
POP_SHA = "6d09b412fe4ad3ac2a2317cc31de2eb6dc1abf0f33c8d30e84d4c7b10b5c4fc5"
TOKENIZER_ID = "e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d"
BOTH_TRAIN = 161461


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _g(measured, bound, ok) -> dict:
    return {"measured": measured, "bound": bound, "pass": bool(ok)}


def _mean(xs):
    return round(st.mean(xs), 4) if xs else None


def assembler(view: Path, pool):
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    s = Shard2(view)
    spec = ViewSpec2.from_dict(s.manifest["view"]["spec"])
    # The manifest names the cst2k artifact by the ABSOLUTE path of the build's worktree, which is gone
    # (on node1 as on third); `view_tokenizer` falls back to this repo's card only when its re-derived
    # tokenizer_id is the one the view was encoded with, and refuses otherwise.
    from scmd.eval.v5e_draw import view_tokenizer
    tok, _where = view_tokenizer(s)
    return s, V5eAssembler.from_spec(s, Arm("none", ()), spec, vocab_size=int(tok.V), self_id=int(tok.self_id),
                                     pool_rows=pool, strict=True), spec


def presentation(s, asm, spec, rows, seed, epoch, role_name):
    """Per example: the target's distinct constants not shown in any slot (unanchored), by role;
    slot tokens capped at Lp; slots cut at Lp; K; the phase split; target-D1 coverage."""
    from scmd.data.view import roles as RL
    un_by_role: collections.Counter = collections.Counter()
    un, capped, full, cut, nslots, ks, ph1, ph2 = [], [], [], [], [], collections.Counter(), [], []
    cov = {0: [0, 0], 1: [0, 0]}
    for i in rows:
        p = asm.plan(i, seed=seed, epoch=epoch)
        shown = set(p.slots)
        tset = {int(x) for x in s.ex("target_holes", i)} - {p.const_id}
        miss = [x for x in tset if x not in shown]
        un.append(len(miss))
        for x in miss:
            un_by_role[role_name(x)] += 1
        lens = [len(s.u("view", c)) for c in p.slots]
        capped.append(sum(min(n, spec.lp) for n in lens))
        full.append(sum(lens))
        cut.append(sum(n > spec.lp for n in lens))
        nslots.append(len(lens))
        ks[p.k] += 1
        ph2.append(p.n_context_deep)
        ph1.append(p.n_context - p.n_context_deep)
        d1 = [int(x) for x in s.ex("d1", i) if int(x) in s.u_pos]
        fam = int(s.family[i])
        cov[fam][0] += 1
        cov[fam][1] += all(x in shown for x in d1)
    n = len(rows)
    return {
        "n": n, "load": [seed, epoch],
        "unanchored_target_consts_per_example": _mean(un),
        "unanchored_by_role_per_example": {k: round(v / n, 4) for k, v in un_by_role.most_common()},
        "slot_tokens_lp_capped_per_example": _mean(capped), "slot_tokens_full_per_example": _mean(full),
        "slots_per_example": _mean(nslots), "premise_cut_share": round(sum(cut) / max(1, sum(nslots)), 6),
        "k_mix": {str(k): round(v / n, 4) for k, v in sorted(ks.items())},
        "context_phase1_per_example": _mean(ph1), "context_phase2_per_example": _mean(ph2),
        "target_d1_coverage": {"print": round(cov[0][1] / cov[0][0], 6) if cov[0][0] else None,
                               "term": round(cov[1][1] / cov[1][0], 6) if cov[1][0] else None,
                               "n": {"print": cov[0][0], "term": cov[1][0]}},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", required=True)
    ap.add_argument("--ref", default="/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3")
    ap.add_argument("--population", default=str(REPO / "tests/fixtures/eval_populations_v5e.json"))
    ap.add_argument("--comparator", type=float, default=0.5602)
    ap.add_argument("--rows", type=int, default=20000)
    ap.add_argument("--train-n", type=int, default=3000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    t0 = time.time()
    from scmd.data.view import roles as RL
    from scmd.data.view import splits2 as S
    from scmd.data.view.shard2 import Shard2
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P
    view, ref = Path(args.view), Path(args.ref)
    out: dict = {"view": str(view), "ref": str(ref), "gates": {}, "report_only": {}}
    mv = json.loads((view / "manifest.json").read_text())
    mr = json.loads((ref / "manifest.json").read_text())
    out["view_id"], out["ref_view_id"] = mv["view"]["view_id"], mr["view"]["view_id"]
    # ---- shared data --------------------------------------------------------------------------
    ex = sorted(f for f in mr["files"] if f.startswith("examples/"))
    ex_v = sorted(f for f in mv["files"] if f.startswith("examples/"))
    bad = [f for f in ex if mv["files"].get(f) != mr["files"][f] or _sha(view / f) != mr["files"][f]]
    G = out["gates"]
    G["examples_files_identical"] = _g({"files": len(ex), "differ": bad, "same_file_set": ex == ex_v}, "all equal",
                                       not bad and ex == ex_v)
    ssha = _sha(view / "splits.json")
    G["splits_sha"] = _g(ssha, SPLITS_SHA, ssha == SPLITS_SHA)
    sv = Shard2(view)
    doc = json.loads((view / "splits.json").read_text())
    both = S.train_rows(doc, sv, ["file", "novel_premises"])
    G["both_train_rows"] = _g(len(both), BOTH_TRAIN, len(both) == BOTH_TRAIN)
    tk = mv["tokenizer"]
    G["tokenizer"] = _g({"tokenizer_id": tk["tokenizer_id"], "V": tk["vocab_size"]}, {"tokenizer_id": TOKENIZER_ID, "V": 2560},
                        tk["tokenizer_id"] == TOKENIZER_ID == mr["tokenizer"]["tokenizer_id"] and tk["vocab_size"] == 2560)
    # ---- population ----------------------------------------------------------------------------
    e = P.load_fixture(args.population)["populations"]["test1000"]
    d = P.draw_population(view, n=int(e["n"]), seed=int(e["seed"]))["test1000"]
    G["population_carried"] = _g({"names_sha256": d["names_sha256"], "database_id": d["database_id"]},
                                 {"names_sha256": POP_SHA, "database_id": e["database_id"]},
                                 d["names_sha256"] == e["names_sha256"] == POP_SHA and d["database_id"] == e["database_id"])
    # ---- unk in the universe -------------------------------------------------------------------
    import numpy as np
    from scmd.eval.v5e_draw import view_tokenizer
    tok, _where = view_tokenizer(sv)   # the manifest's artifact path may be another host's
    from scmd.common.schemas import SPECIAL_TOKENS
    unk = int(getattr(tok, "unk_id", SPECIAL_TOKENS.index("<unk>")))
    n_unk = int(np.count_nonzero(np.asarray(sv._u["view"][0]) == unk))
    G["universe_unk_tokens"] = _g(n_unk, 0, n_unk == 0)
    # ---- the tell and the overflow (from the view's probes and audit) ---------------------------
    pr = json.loads((view / "probes.json").read_text()) if (view / "probes.json").is_file() else {}
    tell = pr.get("v5e.surface_probe_auc_folded_max")
    bound = round(min(0.60, args.comparator + 0.03), 6)
    G["surface_probe_auc_folded_max"] = _g(tell, {"max": 0.60, "comparator_plus_0.03": round(args.comparator + 0.03, 6)},
                                           tell is not None and tell <= bound)
    au = json.loads((view / "audit.json").read_text()) if (view / "audit.json").is_file() else {}
    ovf = au.get("v5e.index_overflow_frac")
    G["index_overflow_frac"] = _g({"frac": ovf, "H": mv["view"]["spec"]["geometry"]["index_pool"],
                                   "share_by_H": au.get("index_overflow_share_by_H")}, 0.001,
                                  ovf is not None and ovf <= 0.001)
    # ---- assembled: coverage (gated) and the report-only rows, both views ------------------------
    consts = sv.consts
    role_name = lambda c: RL.NAMES[int(consts[int(c)]["role"])] if int(c) in consts else "?"
    sample = sorted(random.Random(20261004).sample(list(both), min(args.rows, len(both))))
    train_n = sorted(random.Random(20261012).sample(list(both), min(args.train_n, len(both))))
    keys = list(e["names"])
    per = {}
    for name, path in (("deep", view), ("ref", ref)):
        s, asm, spec = assembler(path, both)
        targets = [int(r) for _, r in D.rows_for(s, json.loads((path / "splits.json").read_text()), keys)]
        per[name] = {"coverage_sample_seed0_epoch0": presentation(s, asm, spec, sample, 0, 0, role_name),
                     "train_sample_seed1_epoch0": presentation(s, asm, spec, train_n, 1, 0, role_name),
                     "test1000_eval_load": presentation(s, asm, spec, targets, D.LOAD_SEED, D.LOAD_EPOCH, role_name),
                     "pool_fallbacks": dict(asm.pool.fallbacks)}
        print(name, "assembled", round(time.time() - t0), "s", file=sys.stderr, flush=True)
    cv = per["deep"]["coverage_sample_seed0_epoch0"]["target_d1_coverage"]
    G["target_d1_coverage"] = _g(cv, {"print": 0.95, "term": 0.85},
                                 cv["print"] is not None and cv["print"] >= 0.95 and cv["term"] >= 0.85)
    R = out["report_only"]
    R["presentation"] = per
    ext = mv["stats"].get("extensions") or {}
    u_role = np.asarray(sv.u_role)
    comp = np.asarray(sv.u_comp)
    R["companion_coverage"] = {
        "structures_carrying_fields": int(((comp & 4) > 0).sum()),
        "projections_carrying_owner": {"carrying": int(((comp & 8) > 0).sum()),
                                       "projections_in_universe": int((u_role == RL.PROJECTION).sum())},
        "instances_carrying_equations": {"carrying": int((((comp & 1) > 0) & (u_role == RL.INSTANCE)).sum()),
                                         "instances_in_universe": int((u_role == RL.INSTANCE).sum())},
        "build_counters": mv["stats"].get("deep"), "universe_extensions": ext,
        "n_universe": [mv["n_universe"], mr["n_universe"]]}
    d_, r_ = per["deep"]["train_sample_seed1_epoch0"], per["ref"]["train_sample_seed1_epoch0"]
    R["slot_tokens_ratio_lp_capped_train"] = round(d_["slot_tokens_lp_capped_per_example"]
                                                   / r_["slot_tokens_lp_capped_per_example"], 4)
    R["slot_tokens_ratio_full_train"] = round(d_["slot_tokens_full_per_example"] / r_["slot_tokens_full_per_example"], 4)
    out["all_gates_pass"] = all(g["pass"] for g in G.values())
    out["seconds"] = round(time.time() - t0, 1)
    Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v["pass"] for k, v in G.items()}), out["all_gates_pass"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
