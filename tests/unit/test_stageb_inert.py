"""Stage B (doc/stage-b-prereg-2026-10-24.md): every new `v5e-draw` flag is INERT AT ITS DEFAULT.

The harness runs the real `cmd_v5e_draw` end to end on `test_train_v5e.py`'s hand-built view with
the tiny bidirectional v5e tier, on the CPU — only the seams that need a host are replaced (the
source, the checkpoint load, the release's names, the tokenizer resolver). For seven jobs drawn
with NO Stage-B flag (the [S43f] headline, X-064's l1seq, the WP-J pointer knobs, the
`deps_removed` control, an `--oom-halve` job, and both text controls) it pins:

  * `draws.jsonl` byte for byte (sha256), and
  * the manifest, less the fields that name the host or the clock, byte for byte (sha256 of its
    sorted JSON) — EXCEPT `code_git_sha` / `code_git_dirty`, the one deliberate manifest change
    (STAGE-B-SCOPE §2.5: the drawing tree's commit, recorded in every job's `common` block).

`GOLDEN` was recorded on the tree BEFORE any Stage-B code existed (`b41309a`, node1, torch
2.10.0+cu128, CPU) by `python tests/unit/test_stageb_inert.py --print-golden`; the run is logged at
`/data/scmd/scratch/v6/science/stageb-impl/logs/golden_pre.txt`. A draw that moves under a default
is therefore a red test here, not a footnote.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

pytestmark = pytest.mark.cpu_int

NAMES = lambda c: (("s", f"C{c}"),)  # noqa: E731
#: what names the host or the clock (and so cannot be pinned), plus the deliberate new keys
VOLATILE = ("wall_s", "s_per_candidate", "identity", "draw_identity")
NEW_COMMON = ("code_git_sha", "code_git_dirty")
BASE = ["--n", "4", "--batch", "2", "--steps", "4", "--temperature", "1.0", "--draw-seed", "5",
        "--run", "r"]
#: X-064's l1seq at this tier's Ly (32). `--shared-memory` is left out: on this CPU tier two rows of
#: one replicated example are not always bitwise one encoding, and `SharedMemDecoder` refuses that.
L1SEQ = ["--syntax", "l1", "--max-take-per-step", "1", "--steps", "32", "--early-exit", "--compact"]
JOBS = {
    "headline": [],
    "l1seq": L1SEQ,
    "ptr": ["--ptr-first", "--ptr-slots-min", "1"],
    "deps_removed": ["--ablation", "deps_removed"],
    "oom_halve": ["--oom-halve"],
    "gold": ["--gold"],
    "gold_corrupt": ["--gold-corrupt", "2"],
}


def install_tiers(mp) -> None:
    mp.setitem(TIERS, "t_v5e", TV.T_NONE)
    mp.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)


def held(src) -> list[tuple[str, int]]:
    side = src.splits_doc["assignment_by_id"]
    return [(src.shard.consts[int(c)]["name"], i) for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]


def make_source(root: Path, *, ablation: str = "", view=None):
    if not (root / "v").exists():
        (view or TV.build_view)(root / "v")
        TV.write_cores(root / "cores")
    abl = None
    if ablation:
        from scmd.data.ablate import DepsRemoved
        abl = DepsRemoved(acknowledged=True)
    return V.V5eSource.from_host(TV._Host(root), TV._Spec(), cores_root=root / "cores", ablation=abl)


def install_seams(mp, root: Path, *, eos_terminator: bool = True, view=None,
                  causal: bool = False, ckpt_eos_terminator: bool | None = None) -> dict:
    """Replace the host-bound seams of `cmd_v5e_draw`; everything else is the shipped code.
    `eos_terminator` is the --config's `objective.eos_terminator`; `ckpt_eos_terminator` the
    checkpoint's own resolved config's (default: the same)."""
    from scmd.model.scmd import build
    from scmd.train.ema import Ema

    resolved = {"seed": 3, "run": {"tier": "t-pilot"}, "objective": {"eos_terminator": eos_terminator}}
    spec = SimpleNamespace(seed=3, model_tier="t_v5e", tier="t-pilot", arm="ar" if causal else "scmd",
                           resolved=resolved, eos_terminator=eos_terminator)
    box: dict = {}

    def _source(args):
        src = make_source(root, ablation=str(getattr(args, "ablation", "") or ""), view=view)
        box["src"] = src
        return SimpleNamespace(name="test"), spec, src

    def _checkpoint(cfg, args, spec_, device, tree_vocab=None):
        torch.manual_seed(0)
        model = build("t_v5e").eval()
        ck_eos = eos_terminator if ckpt_eos_terminator is None else ckpt_eos_terminator
        meta = SimpleNamespace(config_resolved={**resolved, "objective": {"eos_terminator": ck_eos}},
                               step=10)
        ck = {"run": args.run, "step": 10, "corpus_id": TV.VID, "init_seed": 0,
              "model_tier": "t_v5e"}
        box["model"] = model
        return model, Ema(model, decay=0.9), meta, ck

    def _keys(args, src):
        keys = [k for k, _ in held(src)]
        return keys, {"population": "test", "population_sha": "0" * 64, "population_key": "test1000",
                      "population_final": False, "development": False}

    mp.setattr(C, "_source", _source)
    mp.setattr(C, "_checkpoint", _checkpoint)
    mp.setattr(C, "_keys", _keys)
    mp.setattr(C, "_layer", lambda release, dbid: SimpleNamespace(parts=NAMES))
    mp.setattr(C, "check_checkpoint_view", lambda args, ck, vman: None)
    mp.setattr(D, "view_tokenizer", lambda shard: (TV._Tok(), "stand-in"))
    mp.setattr(D, "bare_resolvers", lambda layer: (lambda c: None))
    return box


def parse(out: Path, extra) -> object:
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-draw", "--config", "c.toml", "--release", "r",
                                      "--out", str(out), *BASE, *extra])


def run_job(mp, root: Path, out: Path, extra, **seams) -> tuple[bytes, dict]:
    install_seams(mp, root, **seams)
    mp.setattr(sys, "argv", ["v5e-draw", *BASE, *extra])          # the manifest's `argv`
    assert C.cmd_v5e_draw(parse(out, extra)) == 0
    return (out / "draws.jsonl").read_bytes(), json.loads((out / "manifest.json").read_text("utf-8"))


def pinned(raw: bytes, man: dict) -> dict:
    m = {k: v for k, v in man.items() if k not in VOLATILE and k not in NEW_COMMON}
    return {"draws": hashlib.sha256(raw).hexdigest(),
            "manifest": hashlib.sha256(json.dumps(m, sort_keys=True).encode("utf-8")).hexdigest(),
            "keys": sorted(m)}


#: the manifest keys a model job writes ([S43f]'s shape at b41309a); `deps_removed` adds `ablation`
_MODEL_KEYS = [
    'argv', 'arm', 'checkpoint', 'core_sha256', 'database_id', 'decode_errors', 'development', 'draw',
    'draws_sha256', 'ema', 'emitted_pointer_share', 'format', 'init_seed', 'init_seed_source',
    'n_candidates', 'n_targets', 'population', 'population_final', 'population_key', 'population_sha',
    'run_tier', 'sampler', 'seed', 'tokenizer', 'view_id', 'view_stage'
]
_GOLD_KEYS = [
    'argv', 'arm', 'core_sha256', 'database_id', 'development', 'draw', 'format', 'gold', 'init_seed',
    'init_seed_source', 'n_excluded_no_pointer', 'n_targets', 'population', 'population_final',
    'population_key', 'population_sha', 'run_tier', 'seed', 'tokenizer', 'view_id', 'view_stage'
]
#: recorded at b41309a (before any Stage-B code), node1, torch 2.10.0+cu128, CPU: logs/golden_pre.txt
GOLDEN: dict[str, dict] = {
    "deps_removed": {"draws": "e3d7e15b6a2cad7ca7ee4831b87614d67ef4deb44505e442c2d2abcea95d4dd6",
                     "manifest": "0efd33986d4ffae51d30147b8ac2b0593aefccdacd013fd1986e7915c079d22c",
                     "keys": sorted(_MODEL_KEYS + ["ablation"])},
    "gold": {"draws": "5d1b5b595d1e17161e324467265998eee89b83c13be46a24d6341bbc92f68508",
             "manifest": "68a80bb58f9e6d326bcb35304a8174cb410ff74006cbaed282689c4c53d41788",
             "keys": _GOLD_KEYS},
    "gold_corrupt": {"draws": "2afe6a983ffbda1deaadeeaf4a62088fe25dd073ee3d9830e68872ca4945387b",
                     "manifest": "0d50c2b666c986ac7dd6e458a28d8975e66665f6a92dc727da96f51f7f60ae78",
                     "keys": _GOLD_KEYS},
    "headline": {"draws": "052aab8c4229fa297dc02cef174271e1771207517bed35e4680ae46de5e269c6",
                 "manifest": "f99bd64ac070b0fb4cf7795ef2109497c73fc497f710a533fd0d56fa2ed2a0b3",
                 "keys": _MODEL_KEYS},
    "l1seq": {"draws": "7579471af2697a4b6fa424d1fea1796e30b570db8df953276e7b882d4ec3ac77",
              "manifest": "ec720065fb600e8caea83a8fece7cf7cfa8271d1609dbbcf5c8f466eb7571183",
              "keys": _MODEL_KEYS},
    "oom_halve": {"draws": "37d631736e8b1b60e488c348f639cc527f9ab0477806018584fb6b7e27650956",
                  "manifest": "c03e8be02cba61274dc49957c04b6765e1c2317d40dcac2136d88f3b2d49a427",
                  "keys": _MODEL_KEYS},
    "ptr": {"draws": "8cf932ace52c15c208436f784866cb96e4dcf7bd957d7e4146b14ea562547bd8",
            "manifest": "7731e8a673ae096a261e8ec78ededbd43cd7e055dbc83cc4dc466b7e2d401e6c",
            "keys": _MODEL_KEYS},
}


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    install_tiers(monkeypatch)


@pytest.mark.parametrize("job", sorted(JOBS))
def test_a_job_with_no_stage_b_flag_draws_and_records_what_it_did_before(job, tmp_path, monkeypatch):
    raw, man = run_job(monkeypatch, tmp_path, tmp_path / "job", JOBS[job])
    assert pinned(raw, man) == GOLDEN[job], (
        f"{job}: a default draw moved — the records or the manifest differ from b41309a's")


@pytest.mark.parametrize("job", ["headline", "gold"])
def test_the_one_deliberate_manifest_change_is_the_drawing_tree_s_commit(job, tmp_path, monkeypatch):
    """STAGE-B-SCOPE §2.5: `code_git_sha` (HEAD of the tree that drew, hex or `unknown`) and
    `code_git_dirty` in every job's common block — model draws and text controls alike."""
    from scmd.common.ids import git_dirty, git_sha
    from scmd.common.paths import repo_root

    _raw, man = run_job(monkeypatch, tmp_path, tmp_path / "job", JOBS[job])
    assert man["code_git_sha"] == git_sha(repo_root())
    assert man["code_git_dirty"] is git_dirty(repo_root())
    assert set(man) - set(VOLATILE) - set(NEW_COMMON) == set(GOLDEN[job]["keys"])


if __name__ == "__main__" and "--print-golden" in sys.argv:
    import tempfile

    out = {}
    for name, extra in sorted(JOBS.items()):
        with pytest.MonkeyPatch.context() as mp, tempfile.TemporaryDirectory() as td:
            install_tiers(mp)
            raw, man = run_job(mp, Path(td), Path(td) / "job", extra)
            out[name] = pinned(raw, man)
    print(json.dumps({"torch": torch.__version__, "golden": out}, indent=1, sort_keys=True))
