"""Stage B / WP-S1 (doc/stage-b-prereg-2026-10-24.md; the measurement contract): every new `v5e-draw`
flag is INERT AT ITS DEFAULT.

The harness runs the real `cmd_v5e_draw` end to end on `test_train_v5e.py`'s hand-built view with
the tiny bidirectional v5e tier, on the CPU — only the seams that need a host are replaced (the
source, the checkpoint load, the release's names, the tokenizer resolver). For seven jobs drawn
with NO Stage-B flag (the [S43f] headline, X-064's l1seq, the WP-J pointer knobs, the
`deps_removed` control, an `--oom-halve` job, and both text controls) it pins:

  * `draws.jsonl` byte for byte (sha256), and
  * the manifest, less the fields that name the host or the clock, byte for byte (sha256 of its
    sorted JSON) — EXCEPT `code_git_sha` / `code_git_dirty`, the one deliberate manifest change
    (STAGE-B-SCOPE §2.5: the drawing tree's commit, recorded in every job's `common` block).

`GOLDEN` was RE-RECORDED for v6/gen1 (WP-S1, 2026-10-26) on this branch's base `40ee9ec` BEFORE any
WP-S1 code landed (node1, torch 2.10.0+cu128, CPU) by `python tests/unit/test_stageb_inert.py
--print-golden`, twice, identical; the runs are logged at
`/data/scmd/scratch/v6/science/wp-s1/logs/golden_pre_{1,2}.txt` (the base HEAD beside them). The
Stage-B branch's own goldens (`b41309a`) do not transfer: gen1's records carry S50 #20's BASE fields
and its manifests the arm's `core`. On gen1 the l1seq job runs at `--steps Ly` (R22 / V10-02:
`check_l1seq_budget` refuses less), and that check's --config parse is the one extra seam. A draw that
moves under a default is therefore a red test here, not a footnote.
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

    # R22 / V10-02: `check_l1seq_budget` reads the --config's model tier (its Ly) before anything
    # loads; the harness's --config is this tier, so that parse is the one extra seam on v6/gen1
    from scmd.train import run as R
    mp.setattr(R.RunSpec, "load", staticmethod(lambda p, sets=(): SimpleNamespace(model_tier="t_v5e")))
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


#: the manifest keys a model job writes (v6/gen1's shape at 40ee9ec: [S43f]'s plus S50 #20's `core`);
#: `deps_removed` adds `ablation`
_MODEL_KEYS = [
    'argv', 'arm', 'checkpoint', 'core', 'core_sha256', 'database_id', 'decode_errors',
    'development', 'draw', 'draws_sha256', 'ema', 'emitted_pointer_share', 'format', 'init_seed',
    'init_seed_source', 'n_candidates', 'n_targets', 'population', 'population_final',
    'population_key', 'population_sha', 'run_tier', 'sampler', 'seed', 'tokenizer', 'view_id',
    'view_stage'
]
_GOLD_KEYS = [
    'argv', 'arm', 'core', 'core_sha256', 'database_id', 'development', 'draw', 'draws_sha256',
    'format', 'gold', 'init_seed', 'init_seed_source', 'n_excluded_no_pointer', 'n_targets',
    'population', 'population_final', 'population_key', 'population_sha', 'run_tier', 'seed',
    'tokenizer', 'view_id', 'view_stage'
]
#: recorded at 40ee9ec (v6/gen1, before any WP-S1 code), node1, torch 2.10.0+cu128, CPU, twice and
#: identical: /data/scmd/scratch/v6/science/wp-s1/logs/golden_pre_{1,2}.txt
GOLDEN: dict[str, dict] = {
    "deps_removed": {"draws": "1a60aac9ed2ec00f9e581de2b79482214e3024d6050fa2ea279bb5a259e2cd37",
                     "manifest": "78e91c90b6944cd6bdfdbc818e5c461b68e900ad414fa815e8b4df1326a389d7",
                     "keys": sorted(_MODEL_KEYS + ["ablation"])},
    "gold": {"draws": "442ac3fb0c908ded54960f0f552be0e57ba8ea9a527ffef87dd67616dae6bba1",
             "manifest": "f4f783f9497dbf2a69bbe5e19392f649ec1f0c80b6ac2bf9593dae54389890ff",
             "keys": _GOLD_KEYS},
    "gold_corrupt": {"draws": "432d508488e0e04ce1cfc0ab869fe78a182c02c244d63e2c05835fc0733a576b",
                     "manifest": "f70a86106e849700793684498e056a12f596f6092e41421a7fd2ebe741e41695",
                     "keys": _GOLD_KEYS},
    "headline": {"draws": "3f1b8194aafef83cb59a75b0322b8736c7d84a2e8c77c486a48288f9b2877ccd",
                 "manifest": "5473a18e1db35b7bacb57c7cc25a88216243e5915c9c2fe729a81388bcb74625",
                 "keys": _MODEL_KEYS},
    "l1seq": {"draws": "da213a8a1b9270cb04751ab0160258b949900713d21cc4a41fca9ada7ecc0119",
              "manifest": "b39d5f8499947c574fca7e8e04ec537614e8b563e4a8998a75083d4c500bb1db",
              "keys": _MODEL_KEYS},
    "oom_halve": {"draws": "42ebd5297c6cf85de94915b00b015a073aa3746006bdc8c9d5d19ff5756cf896",
                  "manifest": "58b5a9dac721e673998fd2cdc85dd80ed8d214202108a9493b8671b0fb2f6e1e",
                  "keys": _MODEL_KEYS},
    "ptr": {"draws": "532a79b970ebec8946a35f5986fb40144558110530657ffd0508222955b0aa6c",
            "manifest": "a41014d82b264f80118805b6eacbfda6ae0dfd5cdaf4367a8cfc88c9b1e72c23",
            "keys": _MODEL_KEYS},
}


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    install_tiers(monkeypatch)


@pytest.mark.parametrize("job", sorted(JOBS))
def test_a_job_with_no_stage_b_flag_draws_and_records_what_it_did_before(job, tmp_path, monkeypatch):
    raw, man = run_job(monkeypatch, tmp_path, tmp_path / "job", JOBS[job])
    assert pinned(raw, man) == GOLDEN[job], (
        f"{job}: a default draw moved — the records or the manifest differ from the base's (40ee9ec)")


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
