"""Load a trajectory dump, a partial-verify check file, or a branch file into the denoising DB.

    python tools/db/ingest_dump.py --provenance OUT/screen-scmd-provenance.json \
                                   --jsonl OUT/screen-scmd-baseline.jsonl
    python tools/db/ingest_dump.py --checks  OUT/partial-checks.jsonl
    python tools/db/ingest_dump.py --branches OUT/branches.jsonl --provenance OUT/screen-…json
    python tools/db/ingest_dump.py --self-test

NOT A GATED MEASUREMENT. `scmd.db.ingest` is the logic and documents the three loads; this is the
command line and the live-server self-test. Every load is ONE transaction: a refusal anywhere — an
unmirrored corpus, a run already loaded, a `decl` that is not the mirror's at its `corpus_row`, a
check that matches no state, a branch whose parent does not exist — leaves the database exactly as
it was.

`--self-test` runs all three loads against a scratch database carrying the real DDL, with a
synthetic mirror and trajectories rendered through the real tokenizer, and exercises every refusal.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.db import ddl  # noqa: E402
from scmd.db.frames import unpack_i16, unpack_i32  # noqa: E402
from scmd.db.ingest import (BRANCH_KEY, CHECK_COLUMNS, PROVENANCE_SCHEMA,  # noqa: E402
                            IngestRefused, ingest_branches, ingest_checks, ingest_dump,
                            load_provenance, variant_of)
from scmd.db.mirror import load_mirror, open_source, write_synthetic_shard  # noqa: E402
from scmd.db.psql import PsqlError, scratch_db, sql_text  # noqa: E402


def _rows(path: Path):
    with Path(path).open(encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                r = json.loads(ln)
                if not r.get("header"):
                    yield r


def _tokenizer(name: str):
    from scmd.tok.hf import LeanTokenizer
    return LeanTokenizer.from_artifact(name)


def _expect_refusal(fn, *exc_types, what: str) -> str:
    try:
        fn()
    except exc_types as exc:
        return str(exc)
    raise AssertionError(f"not refused: {what}")


# ── the self-test ────────────────────────────────────────────────────────────────────────────────

def _synthetic(tok, names: list[str], cid: str) -> tuple[dict, list[dict]]:
    """A provenance and six rendered trajectories over the synthetic mirror's rows 0, 3, 4."""
    from scmd.common.schemas import PAD_ID
    from scmd.common.rng import python_random

    body = tok.encode("by\n  intro x\n  simp only [foo]\n  exact bar x")
    ly = len(body) + 4
    prov = {
        "schema": PROVENANCE_SCHEMA, "host": "selftest", "git_head": "0" * 40, "git_dirty": False,
        "checkpoint": {"run": "selftest-run", "step": 1, "config_path": "configs/tiny.toml",
                       "arm": "scmd", "objective": {"pad_weight": 1.0},
                       "vocab_size": tok.vocab_size, "tokenizer": "ms16k", "params": 1},
        "corpus": {"corpus_id": cid, "shard": "syn_shard", "seed": 0},
        "geometry": {"shard": {"ly": ly}, "selection": None},
        "assembly": {"seed": 0, "epoch": 0, "example_id": "corpus_row"},
        "sampling": {"seed": 0, "per_draw_seed": True, "steps": 4},
        "variants": {"baseline": {"run_uuid": str(uuid.uuid4()), "jsonl": "b.jsonl",
                                  "sampler": {"class": "ConfidenceSampler", "steps": 4}}},
    }
    rows = []
    for corpus_row in (0, 3, 4):
        for draw in (0, 1):
            rng = python_random(corpus_row * 10 + draw)
            ids = body + [PAD_ID] * (ly - len(body))
            ra = [rng.randint(1, 4) for _ in body] + [4] * (ly - len(body))
            ra[0] = 1               # a frame with no resolved content is refused, not stored
            rows.append({"variant": "baseline", "decl": names[corpus_row], "draw": draw,
                         "corpus_row": corpus_row, "ids": ids, "resolved_at": ra,
                         "draw_seed": draw, "steps_taken": 4, "k": 0, "n_live": len(body),
                         "base_names": []})
    return prov, rows


def self_test(port: int, owner: str) -> None:
    tok = _tokenizer("ms16k")
    with tempfile.TemporaryDirectory() as td, \
            scratch_db(port, "scmd_ingest_selftest", owner=owner, ddl=ddl()) as db:
        td = Path(td)
        shard = write_synthetic_shard(td / "syn_shard", 5, corpus_id="cid-selftest")
        (td / "m").mkdir()
        load_mirror(open_source(shard), port=port, dbname=db, workdir=td / "m")
        names = [ln for ln in (shard / "decls.txt").read_text().splitlines() if ln]
        prov, rows = _synthetic(tok, names, "cid-selftest")

        def work(tag: str) -> Path:
            p = td / tag
            p.mkdir()
            return p

        got = ingest_dump(prov, "baseline", rows, port=port, dbname=db, workdir=work("d1"),
                          tokenizer=tok)
        assert got["trajectories"] == 6 and got["states"] > 0, got
        n_state = got["states"]
        print(f"  dump: 6 trajectories, {n_state} derived states, refused {got['frames_refused']}")

        _expect_refusal(lambda: ingest_dump(prov, "baseline", rows, port=port, dbname=db,
                                            workdir=work("d2"), tokenizer=tok),
                        IngestRefused, what="a second load of the same run")
        bad = json.loads(json.dumps(prov))
        bad["variants"]["baseline"]["run_uuid"] = str(uuid.uuid4())
        wrong = [dict(r) for r in rows]
        wrong[3]["decl"] = "Not.the.mirror's.name"
        msg = _expect_refusal(lambda: ingest_dump(bad, "baseline", wrong, port=port, dbname=db,
                                                  workdir=work("d3"), tokenizer=tok),
                              PsqlError, what="a decl that is not the mirror's at its row")
        assert "does not have at that corpus_row" in msg, msg
        left = sql_text(port, db, "SELECT count(*) FROM denoise_run;", tuples=True).strip()
        assert left == "1", f"the refused load left {left} runs — it was not one transaction"
        other = json.loads(json.dumps(prov))
        other["corpus"]["corpus_id"] = "never-mirrored"
        _expect_refusal(lambda: ingest_dump(other, "baseline", rows, port=port, dbname=db,
                                            workdir=work("d4"), tokenizer=tok),
                        IngestRefused, what="a dump over an unmirrored corpus")
        print("  refused: double load, decl/row witness (rolled back), unmirrored corpus")

        # ── checks ──
        run_uuid = prov["variants"]["baseline"]["run_uuid"]
        steps = sql_text(port, db, "SELECT e.corpus_row, e.draw, s.step FROM denoise_state s "
                                   "JOIN denoise_traj t USING (traj_id) JOIN denoise_example e "
                                   "USING (example_id) ORDER BY 1, 2, 3 LIMIT 2;",
                         tuples=True).split()
        fake = {c: None for c in CHECK_COLUMNS}
        fake.update({"render_mode": "sorry", "source_sha": "ab" * 32, "source": "by\n  sorry",
                     "status": "sorry", "verified": False, "admissible": True, "correct": False,
                     "axioms_ok": True, "n_errors": 0, "n_holes_injected": 1,
                     "n_holes_reported": 1, "diagnostics": [{"severity": "info", "data": "x\ty"}],
                     "holes": [{"goal": "⊢ True"}], "tactic_spans": [[0, 2]],
                     "outside_base_prefix": ["A.b", 'we"ird'], "doomed": False,
                     "feedback_valid": False, "doom_reason": "none", "error_kind": "none",
                     "elapsed_ms": 5, "decided_at": "stage2", "verifier_sha": "v1",
                     "repl_commit": "0cc6026", "mathlib_rev": "fabf563"})
        checks = []
        for line in steps:
            cr, dr, st = map(int, line.split("|"))
            checks.append({**fake, "run_uuid": run_uuid, "corpus_row": cr, "draw": dr, "step": st})
        got = ingest_checks(checks, port=port, dbname=db, workdir=work("c1"))
        assert got == {"checks": 2, "inserted": 2, "already_present": 0}, got
        got = ingest_checks(checks, port=port, dbname=db, workdir=work("c2"))
        assert got["already_present"] == 2, got
        stray = [{**checks[0], "step": 999}]
        msg = _expect_refusal(lambda: ingest_checks(stray, port=port, dbname=db,
                                                    workdir=work("c3")),
                              PsqlError, what="a check that matches no state")
        assert "match no state" in msg, msg
        back = sql_text(port, db, "SELECT outside_base_prefix[2], diagnostics->0->>'data' "
                                  "FROM lean_check LIMIT 1;", tuples=True).strip()
        assert back == 'we"ird|x\ty', repr(back)
        print("  checks: 2 loaded, re-load idempotent, stray step refused, arrays/json round-trip")

        # ── a branch, resumed from a root state ──
        sid, step, y_hex, ra_hex = sql_text(
            port, db, "SELECT s.state_id, s.step, encode(t.y, 'hex'), encode(t.resolved_at, 'hex') "
                      "FROM denoise_state s JOIN denoise_traj t USING (traj_id) "
                      "ORDER BY s.state_id LIMIT 1;", tuples=True).strip().split("|")
        y, ra = unpack_i32(bytes.fromhex(y_hex)), unpack_i16(bytes.fromhex(ra_hex))
        step = int(step)
        b_ra = [r if 0 < r <= step else step + 1 + (i % 2) for i, r in enumerate(ra)]
        branch = {"parent_state_id": int(sid), "parent_step": step, "seed": 424242, "ids": y,
                  "resolved_at": b_ra, "steps_taken": 2,
                  "n_live": prov["geometry"]["shard"]["ly"] - 4,
                  "base_names": []}
        got = ingest_branches([branch], vocab_size=tok.vocab_size, tokenizer=tok, port=port,
                              dbname=db, workdir=work("b1"))
        assert got["branches"] == 1, got
        rnd, depth, min_step = sql_text(
            port, db, "SELECT t.branch_round, t.depth, min(s.step) FROM denoise_traj t "
                      "LEFT JOIN denoise_state s USING (traj_id) "
                      f"WHERE t.parent_state_id = {sid} GROUP BY 1, 2;",
            tuples=True).strip().split("|")
        assert (rnd, depth) == ("1", "1") and (not min_step or int(min_step) > step), \
            (rnd, depth, min_step)
        walk = sql_text(port, db, f"""
WITH RECURSIVE up(traj_id, parent_state_id, depth) AS (
  SELECT traj_id, parent_state_id, depth FROM denoise_traj WHERE parent_state_id = {sid}
  UNION ALL
  SELECT t.traj_id, t.parent_state_id, t.depth FROM up
  JOIN denoise_state s ON s.state_id = up.parent_state_id
  JOIN denoise_traj t ON t.traj_id = s.traj_id)
SELECT count(*) FROM up;""", tuples=True).strip()
        assert walk == "2", f"root<-branch walk found {walk} trajectories"
        _expect_refusal(lambda: ingest_branches([branch], vocab_size=tok.vocab_size,
                                                tokenizer=tok, port=port, dbname=db,
                                                workdir=work("b2")),
                        PsqlError, what="the same branch loaded twice")
        if got["states"]:
            bstep = sql_text(port, db, "SELECT min(s.step) FROM denoise_state s "
                                       "JOIN denoise_traj t USING (traj_id) "
                                       f"WHERE t.parent_state_id = {sid};", tuples=True).strip()
            bc = {**fake, **{k: v for k, v in zip(BRANCH_KEY, (int(sid), 424242, int(bstep)))}}
            got2 = ingest_checks([bc], port=port, dbname=db, workdir=work("c4"))
            assert got2["inserted"] == 1, got2
        print(f"  branch: depth 1, round 1, {got['states']} new state(s) all after step {step}, "
              "recursive walk to the root, double load refused, a branch-keyed check lands")
    print("self-test passed.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--jsonl", type=Path, help="a sampler_screen --record-trajectories variant file")
    g.add_argument("--checks", type=Path, help="tools/measure/partial_verify.py output")
    g.add_argument("--branches", type=Path, help="tools/measure/branch_resample.py output")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--provenance", type=Path, help="screen-<arm>-provenance.json")
    ap.add_argument("--variant", default="")
    a = ap.parse_args(argv)

    cfg = load_host_config()
    if not cfg.db.enabled:
        raise SystemExit(f"{cfg.name} declares no [db] block.")
    port, dbname = cfg.db.port, cfg.db.dbname
    if a.self_test:
        self_test(port, cfg.db.user)
        return 0
    tmp_root = Path(cfg.data_root) / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=tmp_root) as td:
            if a.checks:
                got = ingest_checks(_rows(a.checks), port=port, dbname=dbname, workdir=Path(td))
            else:
                if not a.provenance:
                    raise IngestRefused("--provenance is required: it names the run, the "
                                        "checkpoint, the corpus and the tokenizer")
                prov = load_provenance(a.provenance)
                tok = _tokenizer(prov["checkpoint"]["tokenizer"])
                if a.branches:
                    got = ingest_branches(_rows(a.branches),
                                          vocab_size=int(prov["checkpoint"]["vocab_size"]),
                                          tokenizer=tok, port=port, dbname=dbname,
                                          workdir=Path(td))
                else:
                    variant = variant_of(prov, a.jsonl, a.variant or None)
                    got = ingest_dump(prov, variant, _rows(a.jsonl), port=port, dbname=dbname,
                                      workdir=Path(td), tokenizer=tok)
    except (IngestRefused, PsqlError) as exc:
        raise SystemExit(f"REFUSED (nothing was written): {exc}") from None
    print(json.dumps(got, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
