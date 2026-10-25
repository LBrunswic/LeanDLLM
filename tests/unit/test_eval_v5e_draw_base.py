"""S50 #20 / #23 on the draw side and the `v5e-verify` plumbing, on `test_train_v5e.py`'s hand-built
v5e view (the core arm, so slots AND core tokens are exercised), CPU, with a fake oracle.

  * a FLAT draw record carries the BASE it was drawn under — `slot_consts` (the assembly's),
    `core_consts` (the core rows it used), `load` and `base` (`v5e_verify.base_digest` of target,
    slots and the arm's whole core) — and the gold control's records the same;
  * the job manifest carries the arm's whole `core`, and `draws.jsonl` / `manifest.json` get their
    write-time `.sha256` sidecars (the manifest's `draws_sha256` is the sidecar's digest);
  * `v5e-verify --citations on` reads the BASE off the records: a decoded draw citing only its slots,
    its core and itself is accepted, a text naming a constant outside BASE is `refused_citation`;
  * a job drawn before S50 (no `slot_consts`, no manifest `core`) is REFUSED without
    `--reassemble-base`, and with it is re-assembled from the job's own `--config` to the SAME base
    the new draw path records; a re-assembly on another view or another core list is refused;
  * the verdict file and its meta get sidecars, and the meta names the accept rule and the inputs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.lean import v5e_verify as VV  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

pytestmark = pytest.mark.cpu_int

NAMES = lambda c: (("s", f"C{c}"),)  # noqa: E731
SAMPLER = ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0))


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    monkeypatch.setitem(TIERS, "t_v5e_core", TV.T_CORE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e_core", "top100")
    torch.set_num_threads(1)


@pytest.fixture
def box(tmp_path):
    from scmd.model.scmd import build
    from scmd.train.ema import Ema

    TV.build_view(tmp_path / "v")
    TV.write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(TV._Host(tmp_path), TV._Spec(model_tier="t_v5e_core"),
                                cores_root=tmp_path / "cores")
    torch.manual_seed(0)
    model = build("t_v5e_core").eval()
    return src, model, Ema(model, decay=0.9)


def _held(src):
    side = src.splits_doc["assignment_by_id"]
    return [(src.shard.consts[int(c)]["name"], i) for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]


def test_a_flat_draw_record_carries_its_base(box):
    src, model, _ema = box
    assert src.asm.arm.core == (1, 2, 3)
    key, row = _held(src)[0]
    cfg = D.DrawConfig(n=4, batch=4, steps=4, temperature=1.0)
    recs = D.draw_target(model, src, key, row, cfg, sampler=SAMPLER, tok=TV._Tok(), name_parts=NAMES,
                         device="cpu")
    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
    V_tok = src.layout.vocab_size
    for r in recs:
        assert r["slot_consts"] == [int(x) for x in a.slot_consts]
        assert r["load"] == [cfg.load_seed, cfg.load_epoch]
        assert r["base"] == VV.base_digest(a.const_id, a.slot_consts, (1, 2, 3))
        assert all(int(k) - V_tok in (0, 1, 2) and v == src.asm.arm.core[int(k) - V_tok]
                   for k, v in r["core_consts"].items())
        assert len(r["core_consts"]) <= r["n_core"]
    assert any(r["core_consts"] for r in recs), "the draws use a core row"
    # the base fields in isolation: an unused core row is not recorded, a None core entry is None
    bf = D.base_fields(7, [4, 5], [None, 9], layout=src.layout, used=[V_tok, V_tok + 1, 3], load=(1, 0))
    assert bf == {"slot_consts": [4, 5], "core_consts": {str(V_tok): None, str(V_tok + 1): 9},
                  "load": [1, 0], "base": VV.base_digest(7, [4, 5], [9])}


def test_run_draws_records_the_core_and_writes_sidecars(box, tmp_path):
    src, model, ema = box
    targets = _held(src)[:2]
    man = D.run_draws(model, ema, src, targets, D.DrawConfig(n=2, batch=2, steps=2, temperature=1.0),
                      sampler=SAMPLER, tok=TV._Tok(), name_parts=NAMES, device="cpu",
                      out=tmp_path / "job", manifest={"arm": "top100"})
    job = tmp_path / "job"
    assert man["core"] == [1, 2, 3]
    side = (job / "draws.jsonl.sha256").read_text().split()
    assert side == [man["draws_sha256"], "draws.jsonl"] == [VV.file_sha256(job / "draws.jsonl"), "draws.jsonl"]
    assert VV.check_sha256_sidecar(job / "manifest.json") == VV.file_sha256(job / "manifest.json")
    assert json.loads((job / "manifest.json").read_text())["core"] == [1, 2, 3]


# ══ v5e-verify --citations on, end to end on a fake oracle ══════════════════════════════════════
_NAME = re.compile(r"(?:_root_\.)?C\d+")


class RefOracle:
    """Accepts every candidate (`alpha`), with an `R` record for every `C<n>` name its proof writes."""

    def __init__(self):
        self.calls = []

    def __call__(self, reqs):
        self.calls.append(list(reqs))
        out = []
        for r in reqs:
            head = "theorem X : P"
            src = head + r["sep"] + r["proof"]
            po = len((head + r["sep"]).encode())
            refs = []
            for m in _NAME.finditer(r["proof"]):
                n = m.group(0).split("C")[-1]
                s = po + len(r["proof"][:m.start()].encode())
                refs.append(["R", 0, s, s + len(m.group(0).encode()), "term", [["s", f"C{n}"]], False,
                             "original", "ident", "", ""])
            out.append({"id": r["id"], "module": r["module"], "status": "alpha", "detail": "", "src": src,
                        "stmt_off": 8, "proof_off": po, "refs": refs, "tactics": []})
        return out, {"n_requests": len(reqs), "status": {}, "scmd_bench_commit": "x"}


class Layer:
    database_id = "d" * 64

    def module_of(self, c):
        return "Mathlib.Box"

    def parts(self, c):
        return NAMES(int(c))


def _args(tmp_path, draws, **kw):
    a = dict(release=str(tmp_path / "rel"), scmd_bench="b", spec="s", database_id="", jobs=1, cap_gb=4,
             heavy_cap_gb=8, slice_cap_gb=8, reserve_gb=4, python="", draws=[str(d) for d in draws],
             out=str(tmp_path / "verdicts.jsonl"), no_audit=False, no_guard=False,
             timeout_verdict="unverified", max_requests=20000, max_per_module=256, audit_mode="auto",
             dense_names="reject", no_served_check=False, citations="on", reassemble_base=False,
             base_config="", base_set=[], host="")
    a.update(kw)
    return argparse.Namespace(**a)


@pytest.fixture
def wired(monkeypatch, tmp_path):
    pins = VV.OraclePins("b", "c0ffee", "s", "sha", "ws", "tc", "rev", "rel", "d" * 64)
    oracle = RefOracle()
    monkeypatch.setattr(C, "_oracle", lambda args: (pins, oracle))
    monkeypatch.setattr(C, "_layer", lambda release, db: Layer())
    (tmp_path / "rel").mkdir()
    return oracle


def _job(box, tmp_path, name="job"):
    src, model, ema = box
    targets = _held(src)[:2]
    D.run_draws(model, ema, src, targets, D.DrawConfig(n=3, batch=3, steps=4, temperature=1.0),
                sampler=SAMPLER, tok=TV._Tok(), name_parts=NAMES, device="cpu", out=tmp_path / name,
                manifest={"arm": "top100", "view_id": src.shard.manifest["view"]["view_id"],
                          "core_sha256": src.info.get("core_sha256"),
                          "argv": ["v5e-draw", "--config", "box.toml", "--set", "seed=3"]})
    return tmp_path / name


def _outside_record(job):
    """One more record of the job's first target, naming a constant in no BASE (`C999`)."""
    recs = [json.loads(x) for x in (job / "draws.jsonl").read_text().splitlines()]
    r = dict(recs[0])
    r.update(draw=99, text=":= _root_.C999", proof_sha=VV.proof_sha(":= _root_.C999"))
    return recs + [r]


def _rewrite(job, recs):
    (job / "draws.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in recs))
    VV.write_sha256_sidecar(job / "draws.jsonl")


def test_verify_reads_each_records_base_and_refuses_an_outside_citation(box, tmp_path, wired):
    job = _job(box, tmp_path)
    recs = _outside_record(job)
    _rewrite(job, recs)
    assert C.cmd_v5e_verify(_args(tmp_path, [job])) == 0
    out = tmp_path / "verdicts.jsonl"
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    texts = {r["proof_sha"]: r for r in recs if r.get("text")}
    for ln in lines:
        assert ln["base"] == texts[ln["proof_sha"]]["base"]
        if ln["proof_sha"] == VV.proof_sha(":= _root_.C999"):
            assert ln["verdict"] == "refused_citation" and ln["cites_outside"] == ["C999"]
        else:
            # a decoded draw names only its slots, its core and itself: in BASE by construction
            assert ln["verdict"] == "accepted", ln
    meta = json.loads(Path(str(out) + ".meta.json").read_text())
    assert meta["citations"] == "on" and meta["citation_base"]["n_reassembled"] == 0
    assert meta["inputs"][0]["draws_sidecar"] is True
    assert VV.check_sha256_sidecar(out) is not None and VV.check_sha256_sidecar(Path(str(out) + ".meta.json"))


def test_an_old_job_is_refused_without_reassembly_and_reassembles_to_the_same_base(
        box, tmp_path, wired, monkeypatch):
    src = box[0]
    job = _job(box, tmp_path)
    recs = [json.loads(x) for x in (job / "draws.jsonl").read_text().splitlines()]
    new_bases = {(r["target"], r["draw"]): r["base"] for r in recs}
    old = [{k: v for k, v in r.items() if k not in D.BASE_FIELDS} for r in recs]
    _rewrite(job, old)
    man = json.loads((job / "manifest.json").read_text())
    del man["core"]
    (job / "manifest.json").write_text(json.dumps(man))
    with pytest.raises(SystemExit, match="--reassemble-base"):
        C.cmd_v5e_verify(_args(tmp_path, [job]))
    seen = []

    def fake_source(ns):
        seen.append((ns.config, list(ns.set), ns.ablation))
        return None, None, src
    monkeypatch.setattr(C, "_source", fake_source)
    assert C.cmd_v5e_verify(_args(tmp_path, [job], reassemble_base=True)) == 0
    assert seen == [("box.toml", ["seed=3"], "")]
    lines = [json.loads(x) for x in (tmp_path / "verdicts.jsonl").read_text().splitlines()]
    by_sha = {r["proof_sha"]: (r["target"], r["draw"]) for r in old if r.get("text")}
    assert lines and all(ln["base"] == new_bases[by_sha[ln["proof_sha"]]] for ln in lines)
    meta = json.loads((tmp_path / "verdicts.jsonl.meta.json").read_text())
    assert meta["citation_base"]["n_reassembled"] == sum(1 for r in old if r.get("text"))
    # --citations off: the old rule, no BASE read, the old line shape
    assert C.cmd_v5e_verify(_args(tmp_path, [job], citations="off",
                                  out=str(tmp_path / "off.jsonl"))) == 0
    assert all("base" not in json.loads(x) for x in (tmp_path / "off.jsonl").read_text().splitlines())


@pytest.mark.parametrize("field,value,match", [("view_id", "f" * 64, "another view|loads view"),
                                               ("core_sha256", "e" * 64, "another arm")])
def test_a_reassembly_on_another_view_or_arm_is_refused(box, tmp_path, wired, monkeypatch, field, value,
                                                        match):
    src = box[0]
    job = _job(box, tmp_path)
    recs = [json.loads(x) for x in (job / "draws.jsonl").read_text().splitlines()]
    _rewrite(job, [{k: v for k, v in r.items() if k not in D.BASE_FIELDS} for r in recs])
    man = json.loads((job / "manifest.json").read_text())
    man[field] = value
    (job / "manifest.json").write_text(json.dumps(man))
    monkeypatch.setattr(C, "_source", lambda ns: (None, None, src))
    with pytest.raises(SystemExit, match=match):
        C.cmd_v5e_verify(_args(tmp_path, [job], reassemble_base=True))


def test_a_draws_file_whose_bytes_moved_after_writing_is_refused(box, tmp_path, wired):
    job = _job(box, tmp_path)
    (job / "draws.jsonl").write_text((job / "draws.jsonl").read_text() + "\n")
    with pytest.raises(VV.VerifyError, match="is not the"):
        C.cmd_v5e_verify(_args(tmp_path, [job]))
