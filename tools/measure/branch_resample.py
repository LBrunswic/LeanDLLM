"""Resample from the PARENT of every doomed frame — the branching tree's producer.

    python tools/measure/branch_resample.py --run-uuid <uuid> --out OUT/branches.jsonl
    python tools/db/ingest_dump.py --branches OUT/branches.jsonl --provenance OUT/screen-…json
    python tools/measure/branch_resample.py --self-test      # scratch DB, tiny CPU model

NOT A GATED MEASUREMENT. For each state Lean labelled `doomed ∧ feedback_valid` in a loaded run, it
takes the state BEFORE it on the same trajectory — the last frame the path could still have been
saved from — and resamples the rest with a fresh seed, starting from that frame. The result is a
new trajectory whose `parent_state_id` is that earlier state: the tree edge `denoise_traj` was
designed around. It writes branch rows; `ingest_dump.py --branches` loads them, computing
`branch_round` and `depth` from the parent in SQL.

HOW A BRANCH IS DRAWN WITHOUT TOUCHING `sample.py`. `ConfidenceSampler.sample(..., y_init=)` starts
from a partially resolved canvas and keeps every carried token BITWISE
(`test_a_partially_resolved_start_keeps_every_surviving_token_bitwise`); `scmd.model.repair` and
`scmd.rl.env` already use it. Its step counter restarts at 1, so a parent at step `p` of an `S`-step
schedule resumes with `steps = S - p`, and the branch's own `resolved_at` is offset by `p` so every
step in the database is on the ROOT's clock. Inherited positions keep the parent trajectory's steps.

REFUSED, rather than approximated:
  * the AR arm — `ArSampler` has no `y_init`;
  * a `seq_prefix_*` variant (E1–E4) — it counts inherited non-pad tokens as ITS OWN committed
    prefix (`content_done`), so a resumed branch would not be that variant's trajectory;
  * a model or shard that is not the run's — the checkpoint is loaded by the run's own
    `(run_id, step)`, and the shard's corpus_id and the assembly seed must match the run's, or
    BASE would be a different set and every pointer would name the wrong premise.

A doomed FIRST frame spawns nothing: its parent is the all-mask canvas, and resampling from that is
just another root draw.

BOUNDED: `--branches-per-node` (counting branches already in the database), `--max-depth` (a
branch of a branch of …), and `--max-states-per-example` (all trajectories of one example).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.db.frames import live_len, unpack_i16, unpack_i32  # noqa: E402
from scmd.db.psql import q, sql_text  # noqa: E402

#: A branch's seed is `parent_state_id * STRIDE + k` for its k-th branch: a pure function of where
#: it came from, distinct per branch, and `(parent_state_id, seed)` is the key the ingest joins on.
BRANCH_SEED_STRIDE = 1_000_003


class BranchRefused(ValueError):
    pass


# ── the database side ────────────────────────────────────────────────────────────────────────────

def run_info(port: int, dbname: str, run_uuid: str) -> dict[str, Any]:
    out = sql_text(port, dbname, f"""
SELECT json_build_object('variant', r.variant, 'sampler', r.sampler_json, 'corpus_id', r.corpus_id,
  'run_id', c.run_id, 'step', c.step, 'config_path', c.config_path, 'arm', c.arm,
  'vocab_size', c.vocab_size)
FROM denoise_run r JOIN checkpoint c USING (checkpoint_id) WHERE r.run_uuid = {q(run_uuid)};""",
                   tuples=True).strip()
    if not out:
        raise BranchRefused(f"run {run_uuid} is not in the database")
    return json.loads(out)


def select_parents(port: int, dbname: str, run_uuid: str, *, max_depth: int,
                   branches_per_node: int, max_states_per_example: int,
                   verifier_sha: str | None = None) -> list[dict[str, Any]]:
    """Every state that is the predecessor of a `doomed ∧ feedback_valid` state of this run, with
    the frame to resume from and how many branches it may still take.

    The predecessor is the previous distinct step ON THE SAME TRAJECTORY; a branch trajectory's
    first own state has none there, and its predecessor is the state it branched from."""
    vs = f"AND c.verifier_sha = {q(verifier_sha)}" if verifier_sha else ""
    rows = sql_text(port, dbname, f"""
WITH doomed AS (
  SELECT DISTINCT s.state_id, s.traj_id, s.step
  FROM lean_check c JOIN denoise_state s USING (state_id) JOIN denoise_traj t USING (traj_id)
  JOIN denoise_example e USING (example_id)
  WHERE c.doomed AND c.feedback_valid AND e.run_uuid = {q(run_uuid)}
    AND t.depth < {int(max_depth)} {vs}),
parent AS (
  SELECT d.state_id AS doomed_id,
    coalesce((SELECT p.state_id FROM denoise_state p
              WHERE p.traj_id = d.traj_id AND p.step < d.step ORDER BY p.step DESC LIMIT 1),
             (SELECT t.parent_state_id FROM denoise_traj t WHERE t.traj_id = d.traj_id)) AS pid
  FROM doomed d)
SELECT json_build_object(
  'parent_state_id', ps.state_id, 'parent_step', ps.step, 'depth', pt.depth,
  'y', encode(pt.y, 'hex'), 'resolved_at', encode(pt.resolved_at, 'hex'),
  'corpus_row', e.corpus_row, 'draw', e.draw, 'seed', e.seed, 'epoch', e.epoch,
  'example_id', e.example_id,
  'n_branches', (SELECT count(*) FROM denoise_traj b WHERE b.parent_state_id = ps.state_id),
  'n_states_example', (SELECT count(*) FROM denoise_state s2 JOIN denoise_traj t2
                       USING (traj_id) WHERE t2.example_id = e.example_id),
  'n_doomed_children', count(*))
FROM parent p JOIN denoise_state ps ON ps.state_id = p.pid
JOIN denoise_traj pt ON pt.traj_id = ps.traj_id
JOIN denoise_example e ON e.example_id = pt.example_id
WHERE p.pid IS NOT NULL
GROUP BY ps.state_id, ps.step, pt.depth, pt.y, pt.resolved_at, e.corpus_row, e.draw, e.seed,
         e.epoch, e.example_id
ORDER BY ps.state_id;""", tuples=True)
    out = []
    for ln in rows.splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        r["y"], r["resolved_at"] = (unpack_i32(bytes.fromhex(r["y"])),
                                    unpack_i16(bytes.fromhex(r["resolved_at"])))
        r["todo"] = max(0, int(branches_per_node) - int(r["n_branches"]))
        if r["todo"] and r["n_states_example"] < max_states_per_example:
            out.append(r)
    return out


# ── the model side ───────────────────────────────────────────────────────────────────────────────

def parent_frame(ids: list[int], resolved_at: list[int], step: int) -> list[int]:
    from scmd.common.schemas import MASK_ID
    return [t if 0 < r <= step else MASK_ID for t, r in zip(ids, resolved_at)]


def resume_branch(model: Any, batch: dict[str, Any], sampler: Any, *, ids: list[int],
                  resolved_at: list[int], parent_step: int, seed: int,
                  device: str = "cpu") -> dict[str, Any]:
    """One branch from one parent frame. Every step it returns is on the ROOT's clock."""
    import torch

    frame = parent_frame(ids, resolved_at, parent_step)
    gen = torch.Generator(device=torch.device(device))
    gen.manual_seed(int(seed))
    y_init = torch.tensor([frame], dtype=torch.long, device=device)
    with torch.no_grad():
        out = sampler.sample(model, batch, y_init=y_init, generator=gen)
    y = [int(t) for t in out.y[0].tolist()]
    ra = [int(t) for t in out.resolved_at[0].tolist()]
    inherited = [0 < r <= parent_step for r in resolved_at]
    bad = [i for i, keep in enumerate(inherited) if keep and (y[i] != frame[i] or ra[i] != 0)]
    if bad:
        raise BranchRefused(f"positions {bad[:5]} were inherited and did not come back bitwise — "
                            "the carry-over contract `sample.py` states is broken")
    abs_ra = [resolved_at[i] if inherited[i] else parent_step + ra[i] for i in range(len(y))]
    return {"ids": y, "resolved_at": abs_ra, "steps_taken": parent_step + int(out.steps_taken)}


def check_sampler(variant: str | None, arm: str, *, steps: int, temperature: float) -> None:
    from scmd.eval.variants import resolve

    if arm != "scmd":
        raise BranchRefused(f"arm {arm!r}: `ArSampler` has no y_init, so an AR run cannot branch")
    cfg = resolve(variant or "baseline", steps=steps, temperature=temperature)
    if getattr(cfg, "seq_prefix_frac", 0.0) > 0:
        raise BranchRefused(
            f"{variant}: a seq_prefix variant counts the inherited tokens as its own committed "
            "prefix, so a resumed branch would not be a trajectory of that variant")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run-uuid")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--force-local-gpu", action="store_true")
    ap.add_argument("--branches-per-node", type=int, default=2)
    ap.add_argument("--max-depth", type=int, default=2)
    ap.add_argument("--max-states-per-example", type=int, default=256)
    ap.add_argument("--verifier-sha", default="", help="only labels from this verifier")
    ap.add_argument("--limit", type=int, default=0, help="0 = every parent")
    a = ap.parse_args(argv)

    cfg = load_host_config()
    if not cfg.db.enabled:
        raise SystemExit(f"{cfg.name} declares no [db] block.")
    port, dbname = cfg.db.port, cfg.db.dbname
    if a.self_test:
        self_test(port, cfg.db.user)
        return 0
    if not a.out:
        raise SystemExit("--out is required")
    if a.device.startswith("cuda") and not cfg.is_gpu_host() and not a.force_local_gpu:
        raise SystemExit(f"refusing --device {a.device} on {cfg.name!r}: role {cfg.role!r} is "
                         "not a GPU host (or pass --force-local-gpu)")

    from scmd.eval.smoke import load_eval_model
    from scmd.eval.variants import sampler_for
    from scmd.train.run import RunSpec, ShardSource

    run = run_info(port, dbname, a.run_uuid)
    smp = (run["sampler"] or {}).get("sampler") or {}
    samp = (run["sampler"] or {}).get("sampling") or {}
    S, temp = int(smp.get("steps") or samp.get("steps")), float(smp.get("temperature",
                                                                    samp.get("temperature")))
    check_sampler(run["variant"], run["arm"], steps=S, temperature=temp)
    parents = select_parents(port, dbname, a.run_uuid, max_depth=a.max_depth,
                             branches_per_node=a.branches_per_node,
                             max_states_per_example=a.max_states_per_example,
                             verifier_sha=a.verifier_sha or None)
    if a.limit:
        parents = parents[:a.limit]
    print(f"{len(parents)} parent state(s) to branch from", file=sys.stderr)
    if not parents:
        return 0

    spec = RunSpec.load(Path(run["config_path"]))
    src = ShardSource.from_host(cfg, spec, device=a.device)
    man = src.base.reader.manifest
    if man.corpus_id != run["corpus_id"]:
        raise BranchRefused(f"the config's shard is {man.corpus_id[:16]}, the run sampled "
                            f"{run['corpus_id'][:16]}")
    model, ema, meta = load_eval_model(cfg, run["run_id"], model_tier=spec.model_tier,
                                       step=int(run["step"]), device=a.device)
    if int(model.cfg.vocab_size) != int(run["vocab_size"]):
        raise BranchRefused("the loaded model's vocab is not the run's")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    datasets: dict[int, Any] = {}
    with ema.average_parameters(model), a.out.open("a", encoding="utf-8") as fh:
        for p in parents:
            if int(p["seed"]) != int(spec.seed):
                raise BranchRefused(f"example {p['example_id']} was assembled with seed {p['seed']}"
                                    f" and the config's is {spec.seed}: BASE would differ")
            ds = datasets.setdefault(int(p["epoch"]), src.base.epoch(int(p["epoch"])))
            row = ds[int(p["corpus_row"])]
            ly = len(p["y"])
            sampler = sampler_for(run["variant"] or "baseline", "scmd",
                                  steps=max(1, S - int(p["parent_step"])), temperature=temp, ly=ly)
            batch = src([int(p["corpus_row"])])
            for k in range(p["n_branches"], p["n_branches"] + p["todo"]):
                seed = int(p["parent_state_id"]) * BRANCH_SEED_STRIDE + k
                got = resume_branch(model, batch, sampler, ids=p["y"],
                                    resolved_at=p["resolved_at"], parent_step=int(p["parent_step"]),
                                    seed=seed, device=a.device)
                fh.write(json.dumps({
                    "parent_state_id": int(p["parent_state_id"]),
                    "parent_step": int(p["parent_step"]), "seed": seed, "decl": row.decl,
                    "corpus_row": int(p["corpus_row"]), "draw": int(p["draw"]),
                    "base_names": list(row.names), "n_live": live_len(got["ids"]), **got},
                    sort_keys=True) + "\n")
                n += 1
            fh.flush()
    print(f"{n} branch(es) -> {a.out}", file=sys.stderr)
    return 0


# ── the self-test: scratch DB, the real SQL, a tiny random model on the CPU ─────────────────────

def self_test(port: int, owner: str) -> None:
    import importlib.util
    import tempfile

    import torch

    from scmd.db import ddl
    from scmd.db.ingest import CHECK_COLUMNS, ingest_branches, ingest_checks, ingest_dump
    from scmd.db.mirror import load_mirror, open_source, write_synthetic_shard
    from scmd.db.psql import scratch_db
    from scmd.eval.variants import sampler_for
    from scmd.model.scmd import Scmd, ScmdConfig
    from scmd.tok.hf import LeanTokenizer

    spec = importlib.util.spec_from_file_location(
        "_ingest_dump_selftest", Path(__file__).resolve().parents[2] / "tools/db/ingest_dump.py")
    idump = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = idump
    spec.loader.exec_module(idump)

    tok = LeanTokenizer.from_artifact("ms16k")
    with tempfile.TemporaryDirectory() as td, \
            scratch_db(port, "scmd_branch_selftest", owner=owner, ddl=ddl()) as db:
        td = Path(td)
        shard = write_synthetic_shard(td / "syn", 5, corpus_id="cid-branch")
        (td / "m").mkdir()
        load_mirror(open_source(shard), port=port, dbname=db, workdir=td / "m")
        names = [ln for ln in (shard / "decls.txt").read_text().splitlines() if ln]
        prov, rows = idump._synthetic(tok, names, "cid-branch")
        (td / "d").mkdir()
        ingest_dump(prov, "baseline", rows, port=port, dbname=db, workdir=td / "d", tokenizer=tok)
        run_uuid = prov["variants"]["baseline"]["run_uuid"]

        # Label the LATEST state of every root trajectory doomed, so each has a predecessor.
        last = sql_text(port, db, """
SELECT DISTINCT ON (t.traj_id) e.corpus_row || '|' || e.draw || '|' || s.step
FROM denoise_state s JOIN denoise_traj t USING (traj_id) JOIN denoise_example e USING (example_id)
ORDER BY t.traj_id, s.step DESC;""", tuples=True).split()
        fake = {c: None for c in CHECK_COLUMNS}
        fake.update({"render_mode": "sorry", "source_sha": "00" * 32, "source": "x",
                     "status": "sorry", "verified": False, "admissible": False, "correct": False,
                     "axioms_ok": True, "n_errors": 1, "n_holes_injected": 1,
                     "n_holes_reported": 1, "diagnostics": [], "holes": [], "tactic_spans": [],
                     "outside_base_prefix": ["X.y"], "doomed": True, "feedback_valid": True,
                     "doom_reason": "inadmissible-prefix", "error_kind": "none",
                     "elapsed_ms": 1, "decided_at": "stage2", "verifier_sha": "v",
                     "repl_commit": "r", "mathlib_rev": "m"})
        checks = []
        for ln in last:
            cr, dr, st = map(int, ln.split("|"))
            checks.append({**fake, "run_uuid": run_uuid, "corpus_row": cr, "draw": dr, "step": st})
        (td / "c").mkdir()
        ingest_checks(checks, port=port, dbname=db, workdir=td / "c")

        parents = select_parents(port, db, run_uuid, max_depth=2, branches_per_node=2,
                                 max_states_per_example=10_000)
        n_multi = len(last)
        assert parents, "no parent selected"
        assert all(p["todo"] == 2 and p["depth"] == 0 for p in parents), parents[:1]
        print(f"  select: {len(parents)} parent(s) for {n_multi} doomed state(s)")

        ly = len(rows[0]["ids"])
        model = Scmd(ScmdConfig(vocab_size=tok.vocab_size, d=16, h=2, n_enc=1, n_dec=1, lt=8,
                                ly=ly, lp=6, k_max=4, init_seed=0)).eval()
        g = torch.Generator().manual_seed(0)
        batch = {"target": torch.randint(8, 200, (1, 8), generator=g),
                 "target_mask": torch.ones(1, 8, dtype=torch.bool),
                 "premise": torch.randint(8, 200, (1, 4, 6), generator=g),
                 "premise_len": torch.full((1, 4), 6),
                 "premise_mask": torch.ones(1, 4, dtype=torch.bool),
                 "proof": torch.tensor([rows[0]["ids"]])}
        branch_rows = []
        for p in parents:
            smp = sampler_for("baseline", "scmd", steps=max(1, 4 - p["parent_step"]),
                              temperature=0.7, ly=ly)
            for k in range(p["todo"]):
                seed = p["parent_state_id"] * BRANCH_SEED_STRIDE + k
                got = resume_branch(model, batch, smp, ids=p["y"], resolved_at=p["resolved_at"],
                                    parent_step=p["parent_step"], seed=seed)
                keep = [0 < r <= p["parent_step"] for r in p["resolved_at"]]
                assert all(got["ids"][i] == p["y"][i] for i, kp in enumerate(keep) if kp)
                assert all(got["resolved_at"][i] > p["parent_step"]
                           for i, kp in enumerate(keep) if not kp)
                branch_rows.append({"parent_state_id": p["parent_state_id"],
                                    "parent_step": p["parent_step"], "seed": seed,
                                    "base_names": [], "n_live": live_len(got["ids"]), **got})
        (td / "b").mkdir()
        got = ingest_branches(branch_rows, vocab_size=tok.vocab_size, tokenizer=tok, port=port,
                              dbname=db, workdir=td / "b")
        assert got["branches"] == len(branch_rows), got
        depth = sql_text(port, db, "SELECT DISTINCT depth || '|' || branch_round FROM denoise_traj "
                                   "WHERE parent_state_id IS NOT NULL;", tuples=True).split()
        assert depth == ["1|1"], depth
        again = select_parents(port, db, run_uuid, max_depth=2, branches_per_node=2,
                               max_states_per_example=10_000)
        assert not again, "a parent with its quota of branches was selected again"
        print(f"  branches: {got['branches']} loaded at depth 1 / round 1, inherited tokens "
              f"bitwise, new steps on the root's clock, {got['states']} new state(s); quota holds")
    print("self-test passed.")


if __name__ == "__main__":
    raise SystemExit(main())
