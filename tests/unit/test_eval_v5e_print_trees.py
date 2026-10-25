"""`v5e-print-trees` (V6 generation 1, WP-I, X-082): a code-tree draw job's text layer, written once,
then verified and scored end to end through `v5e-score` on a synthetic campaign. No Lean: the oracle is
faked as WP-D's verifier tests fake it (`test_lean_v6_verify.py`), answering `tree_print` requests with
a print and kernel requests with a verdict; the renderer is faked (the real one is
`v5e_tree_print.tree_renderer`, exercised by `tools/smoke/tree_micro.py` on a trained checkpoint)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.eval import v5e_cli as CLI
from scmd.eval import v5e_tree_print as VTP
from scmd.eval.cli import main
from scmd.eval.v5e_score import TEXT_LAYER_KEY, ScoreError, require_text_layer
from scmd.lean import tree_print as TP
from scmd.lean import v5e_verify as VV
from scmd.report.queries import load_gates, thresholds

GATE = dict(thresholds(load_gates(), "S43f"))
ARMS, SEEDS = list(GATE["arms"]), list(GATE["seeds"])
NAMES = [f"t{i:03d}" for i in range(12)]
FLOOR = NAMES[:2]
SHA = "b" * 64
IDENT = "node1|cuda:0|NVIDIA GeForce RTX 4090"
VIEW = "v" * 64
MODULE = "Mathlib.Data.Nat.Basic"


def _tree(text: str) -> list:
    """A stand-in tree in `tree_print`'s encoding: one atom holding the text the fake oracle prints."""
    return ["node", [["s", "Lean"], ["s", "Parser"], ["s", "Command"], ["s", "declValSimple"]],
            [["atom", text]]]


class FakeOracle:
    """`tree_print`: prints the tree's atom (a `BAD` atom is `bad_tree`); `kernel`: `alpha` for a proof
    containing `good`, else `error`, with the axioms the oracle audit asks for."""

    def __init__(self):
        self.calls: list[list[dict]] = []

    def __call__(self, reqs):
        self.calls.append(list(reqs))
        out = []
        for r in reqs:
            o = {"id": r["id"], "module": r["module"]}
            if r.get("mode") == "tree_print":
                text = r["tree"][2][0][1]
                o.update({"status": "bad_tree", "printed": None, "eq_p": None, "guards": 0}
                         if text == "BAD" else
                         {"status": "printed", "printed": text, "eq_p": True, "guards": 0, "print_ms": 1})
            else:
                o.update({"status": "alpha" if "good" in r["proof"] else "error", "detail": ""})
                if r.get("audit"):
                    o["axioms"] = ["propext"]
            out.append(o)
        return out, {"n_requests": len(reqs), "n_modules": len({r["module"] for r in reqs}),
                     "scmd_bench_commit": "c" * 40, "spec": "s"}


def _target(key: str, c: int):
    return VV.Target(key, int(c), MODULE, (("s", "Nat"), ("s", key)))


def _render(r, man):
    if r["tree"].get("fail"):
        raise ValueError("the renderer refuses this tree")
    return _tree(r["tree"]["text"])


def _raw_job(d: Path, arm: str, seed: int, *, good: int, n: int = 8, extra_records=()) -> Path:
    """A RAW tree job: `n` draws per target, the first `good` of them print a text the kernel accepts;
    draw `n-1` of t000 did not finish (`step_cap`)."""
    d.mkdir(parents=True)
    rows = []
    for k, t in enumerate(NAMES):
        for j in range(n):
            status = "step_cap" if (t == "t000" and j == n - 1) else "ok"
            txt = f":= {'good' if j < good else 'bad'} {arm} {t} {j % 4}"
            rows.append({"target": t, "row": k, "c": 1000 + k, "draw": j, "tree_status": status,
                         "tree": {"text": txt}, "text": None, "proof_sha": None,
                         "decode_error": None if status == "ok" else status})
    rows.extend(extra_records)
    (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "manifest.json").write_text(json.dumps({
        "arm": arm, "seed": seed, "draw_identity": IDENT, "population_sha": SHA, "view_id": VIEW,
        "sampler": {"class": "TreeSampler", "policy": "sequential", "vocab_sha": "w" * 16},
        "draw": {"load_seed": 20261004, "load_epoch": 0},
        "checkpoint": {"epochs_completed": 100, "run_epochs": 100}}))
    return d


def _distinct(*jobs: Path) -> int:
    """Distinct (target, tree) among the jobs' printable records: what ONE pass sends."""
    seen = set()
    for j in jobs:
        for line in (j / "draws.jsonl").read_text().splitlines():
            r = json.loads(line)
            if r["tree_status"] == "ok" and not r["tree"].get("fail"):
                seen.add((r["target"], r["tree"]["text"]))
    return len(seen)


@pytest.fixture()
def fake(monkeypatch):
    oracle = FakeOracle()
    monkeypatch.setattr(CLI, "_tree_render", lambda args, jobs: (_render, _target, {"view_id": VIEW}))
    monkeypatch.setattr(CLI, "_tree_print_check",
                        lambda args: (oracle, {"commit": "c" * 40, "binary": "scmd-oracle", "sha256": "x"},
                                      {"scmd_bench": "bench", "spec": "spec"}))
    return oracle


ORC = ["--release", "rel", "--scmd-bench", "bench", "--spec", "spec.toml", "--config", "cfg.toml",
       "--tree-sidecar", "sidecar"]


def test_a_tree_job_is_printed_once_into_a_scorable_layer(fake, tmp_path):
    bad = [{"target": "t001", "row": 1, "c": 1001, "draw": 8, "tree_status": "ok", "tree": {"text": "BAD"},
            "text": None, "proof_sha": None, "decode_error": None},
           {"target": "t002", "row": 2, "c": 1002, "draw": 8, "tree_status": "ok", "tree": {"fail": True},
            "text": None, "proof_sha": None, "decode_error": None}]
    raw = _raw_job(tmp_path / "trees" / "a" / "seed1", "none", 1, good=2, extra_records=bad)
    out = tmp_path / "draws" / "a" / "seed1"
    assert main(["v5e-print-trees", *ORC, "--draws", str(raw), "--out", str(out)]) == 0
    man = json.loads((out / "manifest.json").read_text())
    recs = [json.loads(x) for x in (out / "draws.jsonl").read_text().splitlines()]
    assert man[TEXT_LAYER_KEY]["by"] == CLI.PRINTED_BY and man[TEXT_LAYER_KEY]["oracle"]["commit"] == "c" * 40
    assert man["printed_from"]["job"] == str(raw)
    assert man["printed_from"]["draws_sha256"] == VTP.file_sha256(raw / "draws.jsonl")
    # #23: the printed layer's files carry write-time sha256 sidecars, as a flat job's do
    from scmd.common.sidecar import SIDECAR_VERIFIED, sidecar_status
    assert all(sidecar_status(out / f)[1] == SIDECAR_VERIFIED for f in ("draws.jsonl", "manifest.json"))
    assert man["sampler"]["class"] == "TreeSampler" and man["arm"] == "none"
    pc = man["print_counts"]
    assert pc["n_records"] == len(recs) == 12 * 8 + 2 and pc["n_trees_ok"] == 12 * 8 - 1 + 2
    assert pc["printed"] == 12 * 8 - 1 and pc["eq_p_true"] == pc["printed"]
    assert pc["failures"] == {"render_error": 1, "tree_print_failed:bad_tree": 1}
    by = {(r["target"], r["draw"]): r for r in recs}
    ok = by[("t003", 0)]
    assert ok["text"] == ":= good none t003 0" and ok["proof_sha"] == VV.proof_sha(ok["text"])
    assert ok["tree_print"] == "printed" and ok["eq_p"] is True and ok["decode_error"] is None
    assert by[("t000", 7)]["decode_error"] == "step_cap" and "tree_print" not in by[("t000", 7)]
    assert by[("t001", 8)]["decode_error"] == "tree_print_failed:bad_tree" and by[("t001", 8)]["text"] is None
    assert by[("t002", 8)]["decode_error"].startswith("render_error:ValueError")
    require_text_layer(man, recs)                          # the scorer accepts it
    # one print pass, identical (target, tree) sent once: 6 distinct texts per target, plus BAD
    sent = [r for call in fake.calls for r in call if r["mode"] == "tree_print"]
    assert len(sent) == _distinct(raw) == 12 * 6 + 1
    prints = [json.loads(x) for x in (out / "prints.jsonl").read_text().splitlines()]
    assert len(prints) == len(sent)
    # the raw job is untouched, and the printed layer is write-once
    assert json.loads((raw / "draws.jsonl").read_text().splitlines()[0])["text"] is None
    with pytest.raises(SystemExit, match="write-once"):
        main(["v5e-print-trees", *ORC, "--draws", str(raw), "--out", str(out)])


def test_what_the_step_refuses(fake, tmp_path):
    raw = _raw_job(tmp_path / "raw", "none", 1, good=1)
    printed = tmp_path / "p"
    assert main(["v5e-print-trees", *ORC, "--draws", str(raw), "--out", str(printed)]) == 0
    with pytest.raises(SystemExit, match="already a printed layer"):
        main(["v5e-print-trees", *ORC, "--draws", str(printed), "--out", str(tmp_path / "p2")])
    flat = tmp_path / "flat"
    flat.mkdir()
    (flat / "manifest.json").write_text(json.dumps({"sampler": {"class": "ConfidenceSampler"}}))
    (flat / "draws.jsonl").write_text("")
    with pytest.raises(SystemExit, match="not a TreeSampler"):
        main(["v5e-print-trees", *ORC, "--draws", str(flat), "--out", str(tmp_path / "f2")])
    with pytest.raises(SystemExit, match="one output per job"):
        main(["v5e-print-trees", *ORC, "--draws", str(raw), str(raw), "--out", str(tmp_path / "x")])
    with pytest.raises(SystemExit, match="NEW directory"):
        main(["v5e-print-trees", *ORC, "--draws", str(raw), "--out", str(raw)])
    # a renderer that cannot NAME a record's pointers refuses the pass (never a counted failure)
    from scmd.eval.v5e_draw import DrawError

    def refuse(r, man):
        raise DrawError("no slot_consts")
    job = VTP.load_job(raw)
    with pytest.raises(DrawError):
        VTP.print_jobs([job], render=refuse, target_of=_target, check=FakeOracle())


def test_the_real_cli_binds_the_tree_print_checkout_and_refuses_one_without_the_mode(tmp_path, monkeypatch):
    """`_tree_print_check` pins the checkout (`check_pins`) and binds `tree_print.bound_tree_rowcheck`,
    which refuses a checkout without `ScmdOracle/TreePrint.lean`; K10 is passed only when asked for."""
    seen = {}
    pins = VV.OraclePins(scmd_bench=str(tmp_path), scmd_bench_commit="c" * 40, spec="s", spec_sha256="h",
                         workspace="w", toolchain="leanprover/lean4:v4.34.0", mathlib_rev="m", release="r",
                         database_id="d")

    monkeypatch.setattr(VV, "check_pins", lambda *a, **k: pins)
    args = CLI.argparse.Namespace(scmd_bench=str(tmp_path), spec="s", release="r", database_id="", jobs=2,
                                  cap_gb=8, heavy_cap_gb=16, slice_cap_gb=24, reserve_gb=12, python="",
                                  request_timeout_s=None)
    with pytest.raises(TP.TreePrintError, match="v6/wp-d"):
        CLI._tree_print_check(args)
    (tmp_path / TP.MODE_SOURCE).parent.mkdir(parents=True)
    (tmp_path / TP.MODE_SOURCE).write_text("-- stub")

    def bound(p, **kw):
        seen.update(kw)
        return "check"
    monkeypatch.setattr(TP, "bound_tree_rowcheck", bound)
    monkeypatch.setattr(TP, "oracle_binary", lambda b: {"scmd_bench": str(b), "commit": "c" * 40})
    check, binary, pdict = CLI._tree_print_check(args)
    assert check == "check" and seen["request_timeout_s"] is None and binary["scmd_bench"] == str(tmp_path)
    # R22 (WP-P3): the print is bound under the verifier's per-family memory policy, the CLI's caps
    # its maxima (`_memory`), so a P2M tree is never printed by a worker the run cannot size
    m = seen["memory"]
    assert isinstance(m, VV.MemoryPolicy) and (m.cap_gb, m.heavy_cap_gb, m.slice_cap_gb) == (8, 16, 24)


def test_a_printed_tree_campaign_is_verified_and_scored_end_to_end(fake, tmp_path):
    """Raw tree jobs drawn under `trees/`, printed into `draws/`, their texts kernel-checked by the
    verifier (`v5e_verify.verify`, the fake oracle), and `v5e-score` reads the campaign: every job is
    scored through its printed layer, the unfinished and unprintable draws count as failures, and an
    arm that prints more accepted proofs gains."""
    camp = tmp_path / "c"
    raws, outs = [], []
    for arm in ARMS:
        for s in SEEDS:
            raws.append(_raw_job(camp / "trees" / arm / f"seed{s}" / "epoch100", arm, s,
                                 good=3 if arm == "lean_core" else 1, n=40))
            outs.append(camp / "draws" / arm / f"seed{s}" / "epoch100")
    # ONE print pass over all six jobs
    assert main(["v5e-print-trees", *ORC, "--draws", *map(str, raws), "--out", *map(str, outs)]) == 0
    assert len(fake.calls) == 1
    assert sum(1 for r in fake.calls[0] if r["mode"] == "tree_print") == _distinct(*raws)
    # the verifier on the printed texts
    from scmd.eval.v5e_draw import read_draws
    cands = []
    for o in outs:
        for d in read_draws(o / "draws.jsonl"):
            if d.get("text") is not None:
                cands.append((_target(d["target"], d["c"]), d["text"]))
    res = VV.verify(cands, check=FakeOracle(), audit_mode="oracle")
    VV.write_verdicts(camp / "verdicts" / "tree.jsonl", res, {"scmd_bench": "bench"})
    (camp / "floor").mkdir()
    (camp / "floor" / "floor.json").write_text(json.dumps({"reachable": FLOOR, "battery": [], "n_unverified": 0}))
    (camp / "ptr").mkdir()
    for a in ARMS:
        for s in SEEDS:
            (camp / "ptr" / f"{a}.seed{s}.json").write_text(json.dumps(
                {"arm": a, "seed": s, "ratio": 0.8, "checkpoint": {"epochs_completed": 16}}))
    # a RAW tree job left under draws/ would be refused; the printed layer is what is read
    assert main(["v5e-score", "--campaign", str(camp), "--out", str(tmp_path / "o")]) == 1
    rows = {r["key"]: r for r in json.loads((tmp_path / "o" / "measurements.json").read_text())}
    assert rows["eval.s43f_runs_complete"]["measured"] == len(ARMS) * len(SEEDS)
    assert rows["eval.s43f_draws_min"]["measured"] == 40
    assert rows["eval.s43f_verdict_conflicts"]["measured"] == 0
    assert rows["eval.s43f_paired_gain.lean_core.seed1"]["measured"] > 0
    per = {json.loads(x)["target"]: json.loads(x) for x in (tmp_path / "o" / "per_target.jsonl").read_text().splitlines()}
    # t000's step_cap draw is a failure, not a dropped draw: 40 draws, 1 (none) or 3 (lean_core) accepted
    assert per["t000"]["none.seed1.e100"] == [40, 1] and per["t000"]["lean_core.seed1.e100"] == [40, 3]
    # and the raw jobs, had they been put under draws/, are refused rather than scored as decode errors
    with pytest.raises(ScoreError, match="no rendered text layer"):
        require_text_layer(json.loads((raws[0] / "manifest.json").read_text()), [])


def test_the_smoke_prints_through_the_library():
    """`tools/smoke/tree_micro.py`'s print step is the library's, not a copy of it (WP-I moved it)."""
    import ast
    src = (Path(__file__).resolve().parents[2] / "tools" / "smoke" / "tree_micro.py").read_text()
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "print_tree_jobs")
    body = ast.get_source_segment(src, fn)
    assert "VTP.print_jobs(" in body and "VTP.tree_renderer(" in body and "VTP.write_printed_job(" in body
    assert "to_plain" not in body and "print_trees(" not in body
