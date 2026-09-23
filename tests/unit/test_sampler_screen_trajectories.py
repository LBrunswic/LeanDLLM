"""`sampler_screen.py --record-trajectories` (X-055): the dump carries every frame, and OFF it is
byte-identical to what every committed campaign wrote.

A tiny real `Scmd` on the CPU, so the trajectory is a real one from `ConfidenceSampler`, not a stub's.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

pytestmark = pytest.mark.cpu_int

REPO = Path(__file__).resolve().parents[2]
V, K, LT, LP, LY = 48, 4, 8, 6, 16
EXTRA = {"corpus_row", "ids", "resolved_at", "draw_seed", "steps_taken", "k"}


def _screen():
    spec = importlib.util.spec_from_file_location(
        "_sampler_screen_under_test", REPO / "tools" / "measure" / "sampler_screen.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _fixture():
    model = Scmd(ScmdConfig(vocab_size=V, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP,
                            k_max=K, init_seed=0)).eval()
    gold = torch.tensor([9 + i for i in range(10)] + [0] * (LY - 10))
    ds = [SimpleNamespace(decl=f"T.d{i}", names=[f"P.p{j}" for j in range(i % 3 + 1)],
                          proof=gold.clone()) for i in range(3)]

    def src(sub):
        g = torch.Generator().manual_seed(7)
        b = len(sub)
        return {"target": torch.randint(8, V, (b, LT), generator=g),
                "target_mask": torch.ones(b, LT, dtype=torch.bool),
                "premise": torch.randint(8, V, (b, K, LP), generator=g),
                "premise_len": torch.full((b, K), LP),
                "premise_mask": torch.ones(b, K, dtype=torch.bool),
                "proof": torch.stack([ds[i].proof for i in sub])}

    return model, src, ds


def _run(record: bool):
    mod = _screen()
    model, src, ds = _fixture()
    with torch.no_grad():
        got = mod.screen_one(model, src, ds, [0, 1, 2], variant="baseline", arm="scmd", steps=4,
                             temperature=0.7, draws=2, chunk=2, seed=5, device="cpu",
                             vocab_size=V, tokenizer=object(), per_draw_seed=True,
                             record_trajectories=record)
    return mod, got["rows"]


def test_a_recorded_row_carries_a_reconstructible_trajectory():
    mod, rows = _run(True)
    assert len(rows) == 6
    for r in rows:
        assert EXTRA <= set(r)
        assert len(r["ids"]) == len(r["resolved_at"]) == LY
        assert r["draw_seed"] == 5 * mod.PER_DRAW_SEED_STRIDE + r["draw"]
        assert r["corpus_row"] == int(r["decl"][3:]) and r["k"] == r["corpus_row"] % 3 + 1
        # The absorbing identity: the frame at the last step IS the output.
        last = r["steps_taken"]
        assert all(0 < s <= last for s in r["resolved_at"])
        assert mod._ids_sha(r["ids"]) == r["ids_sha"]


def test_OFF_the_row_is_byte_identical_to_the_committed_format():
    """Per-draw seeding makes both runs the same draws, so the only difference must be the six
    trajectory keys — nothing a committed reader sees moves."""
    _, on = _run(True)
    _, off = _run(False)
    assert not (EXTRA & set(off[0]))
    assert [{k: v for k, v in r.items() if k not in EXTRA} for r in on] == off


def test_recording_without_per_draw_seed_is_refused_before_anything_loads(tmp_path):
    r = subprocess.run([sys.executable, str(REPO / "tools/measure/sampler_screen.py"),
                        "--run", "x", "--config", "configs/tiny.toml", "--out-dir", str(tmp_path),
                        "--record-trajectories"], capture_output=True, text=True, cwd=REPO)
    assert r.returncode != 0 and "requires --per-draw-seed" in r.stderr


def test_a_variant_keeps_its_run_uuid_when_resumed():
    """A resumed variant is the same run continued, so it must not mint a second `denoise_run`."""
    mod = _screen()
    first = mod.variant_provenance("baseline", "scmd", steps=4, temperature=0.7, ly=LY,
                                   policy=None, jsonl="x.jsonl", prior=None)
    again = mod.variant_provenance("baseline", "scmd", steps=4, temperature=0.7, ly=LY,
                                   policy=None, jsonl="x.jsonl", prior=first)
    assert again["run_uuid"] == first["run_uuid"]
    assert first["sampler"]["class"] == "ConfidenceSampler" and first["sampler"]["steps"] == 4


def test_the_provenance_names_everything_the_ingest_needs(tmp_path):
    mod = _screen()
    model, _, _ = _fixture()
    shard = tmp_path / "corpus_x"
    shard.mkdir()
    (shard / "manifest.json").write_text("{}")
    man = SimpleNamespace(corpus_id="cid", seed=3,
                          geometry=SimpleNamespace(as_dict=lambda: {"ly": LY}))
    src = SimpleNamespace(base=SimpleNamespace(reader=SimpleNamespace(manifest=man, dir=shard)))
    args = SimpleNamespace(run="r1", config="configs/tiny.toml", arm="scmd", names_from="",
                           per_draw_seed=True, steps=4, temperature=0.7, chunk=2, draws=2,
                           policy="", ablation="headline", fixed_k=0, decode_contract="",
                           split="file")
    prov = mod.trajectory_provenance(
        args, cfg=SimpleNamespace(name="node1"), spec=SimpleNamespace(seed=11, tokenizer="ms16k"),
        meta=SimpleNamespace(step=100, config_resolved={"objective": {"pad_weight": 0.5}}),
        model=model, src=src, seed=5, n_targets=3)
    assert prov["checkpoint"] == {**prov["checkpoint"], "run": "r1", "step": 100, "arm": "scmd",
                                  "vocab_size": V, "objective": {"pad_weight": 0.5},
                                  "config_path": "configs/tiny.toml", "tokenizer": "ms16k"}
    assert prov["corpus"]["corpus_id"] == "cid" and prov["corpus"]["seed"] == 3
    # The ASSEMBLY seed is the config's, not the sampling seed — the two differ under --seed.
    assert prov["assembly"] == {"seed": 11, "epoch": 0, "example_id": "corpus_row"}
    assert prov["sampling"]["seed"] == 5
    assert prov["geometry"]["selection"] is None
    assert isinstance(prov["git_dirty"], bool) and prov["git_head"]
    path = mod._write_provenance(tmp_path, "scmd", prov)
    assert path.name == "screen-scmd-provenance.json"
