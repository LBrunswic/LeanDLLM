"""WP-S1 (the measurement contract): `scmd.eval.strata` on the REAL v6b encode view, `measure` tier.

The view is the one every v6 config pins (`<shard_root>/<pilot40m-v6.toml's data.shard>`,
corpus_v6b_ml_view); a missing view is a SESSION ERROR here, never a skip. One pass over the view
(~20 s, ~4.3 GB on node1) for the five populations of the committed v6 fixture, then:

  * each slice's document is keyed by the fixture's `names_sha256`, the configs' `view_id` and the
    fixture's `tokenizer_id`, and carries every target in fixture order;
  * the train side is the 529,986 rows train in every split (`splits.json` stats.train_rows);
  * the module-held-out slices hold their targets inside `modules_taken`: init 27, std 32, ns_euler 15;
  * every `gold_len` is the stored proof's length and every citation set excludes the target;
  * on a SAMPLE (4,000 train rows, 300 targets, seeded) the rolling-hash NEAR1 index and the D0 keys
    give exactly the brute-force tuple answers.
"""
from __future__ import annotations

import json
import random
import tomllib
from pathlib import Path

import pytest

from scmd.eval import strata as ST
from scmd.eval import v5e_population as P

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "tests" / "fixtures" / "eval_populations_v6.json"
#: splits.json's own count (stats.train_rows) and WP-P7's re-pin of the configs to it
TRAIN_ROWS = 529_986
MODULES_TAKEN = {"init": 27, "std": 32, "ns_euler": 15}

pytestmark = pytest.mark.measure


@pytest.fixture(scope="module")
def real(host_cfg, artifact_sha):
    from scmd.data.view.shard2 import Shard2
    from scmd.eval.v5e_draw import view_tokenizer

    data = tomllib.loads((REPO / "configs" / "pilot40m-v6.toml").read_text(encoding="utf-8"))["data"]
    vdir = Path(host_cfg.shard_root) / data["shard"]
    if not (vdir / "manifest.json").is_file() or not (vdir / "splits.json").is_file():
        pytest.fail(f"the `measure` tier needs the v6b view at {vdir}. A missing artifact for a SELECTED "
                    "tier is a session error, not a skip.")
    artifact_sha(vdir / "manifest.json")
    artifact_sha(vdir / "splits.json")
    shard = Shard2(vdir)
    tok, where = view_tokenizer(shard)
    splits = json.loads((vdir / "splits.json").read_text(encoding="utf-8"))
    doc = P.load_fixture(FIXTURE)
    pops = {k: P.population_entry(doc, k) for k in sorted(doc["populations"])}
    out = ST.compute(shard, tok, splits, pops, tokenizer_where=where)
    return {"shard": shard, "tok": tok, "splits": splits, "pops": pops, "out": out, "data": data}


def test_each_slice_is_keyed_by_its_population_view_and_tokenizer(real):
    for k, e in real["pops"].items():
        d = real["out"][k]
        assert d["names_sha256"] == e["names_sha256"] and d["order"] == list(e["names"])
        assert d["view_id"] == real["data"]["view_id"] == e["view_id"]
        assert d["tokenizer_id"] == e["tokenizer_id"] == real["tok"].tokenizer_id
        assert d["n_targets"] == e["n"] == len(d["targets"])
        assert sum(d["counts"]["by_bucket"].values()) == d["n_targets"]


def test_the_train_side_is_the_rows_train_in_every_split(real):
    assert real["splits"]["stats"]["train_rows"] == TRAIN_ROWS
    for d in real["out"].values():
        assert d["n_train"] == TRAIN_ROWS


def test_the_module_held_out_slices_hold_their_targets_inside_modules_taken(real):
    for k, d in real["out"].items():
        if k in MODULES_TAKEN:
            assert d["modules"]["modules_taken"] == MODULES_TAKEN[k] == len(
                real["splits"]["slices"][k]["modules_taken"])
            assert d["modules"]["n_target_modules"] == MODULES_TAKEN[k]
            taken = set(real["splits"]["slices"][k]["modules_taken"])
            assert all(t["module"] in taken for t in d["targets"].values())
        else:
            assert d["modules"]["modules_taken"] is None


def test_gold_length_is_the_stored_proof_and_citations_exclude_the_target(real):
    shard = real["shard"]
    for d in real["out"].values():
        for t in d["targets"].values():
            proof = shard.ex("proof", t["row"])
            assert t["gold_len"] == len(proof) and t["bucket"] == ST.bucket_of(len(proof))
            holes = {int(x) for x in shard.ex("proof_holes", t["row"])}
            assert t["c"] not in t["gold_citations"] and set(t["gold_citations"]) == holes - {t["c"]}


def _python_streams(shard, exp, r):
    """VER-TWIN's `feat.py` keys, in plain Python on one row (independent of the vectorised pass):
    the D0 tuple and the NOLAYOUT tuple."""
    c = int(shard.const[r])
    holes = [int(x) for x in shard.ex("proof_holes", r)]
    lab, d0, base, k = {}, [], [], 0
    for x in shard.ex("proof", r).tolist():
        if x == ST.HOLE_ID:
            h = holes[k]
            k += 1
            a = "S" if h == c else ("h", lab.setdefault(h, len(lab)))
            d0.append(a)
            base.append(a)
        else:
            d0.append(x)
            base.extend(exp[x])
    return tuple(d0), tuple(base)


def test_the_rolling_hash_index_equals_brute_force_on_a_sample(real):
    """The full index is 529,986 rows; brute force over tuples is not. So both sides are built over
    the SAME seeded sample — 4,000 train rows, 300 population targets: the vectorised streams + the
    rolling-hash NEAR1 index + the blake2b D0 keys on one side, VER-TWIN's per-row Python keys and
    tuple sets (`brute_near1`) on the other. They must agree on every target, D0 and NEAR1."""
    import numpy as np

    shard, tok = real["shard"], real["tok"]
    rng = random.Random(20261026)
    train_all = ST.train_mask(shard, real["splits"])
    tr = rng.sample(np.nonzero(train_all)[0].tolist(), 4000)
    tg = rng.sample([t["row"] for d in real["out"].values() for t in d["targets"].values()], 300)
    keep = np.zeros(len(shard), dtype=bool)
    keep[tr] = True
    keep[tg] = True
    sub_train = np.zeros(len(shard), dtype=bool)
    sub_train[tr] = True
    exp, info = ST.symbol_table(tok, 2560)
    vs = ST.ViewStreams(shard, exp, int(info["nbase"]), keep)
    got = ST.TwinIndex(vs, sub_train).classes(vs, tg)
    py = {r: _python_streams(shard, exp, r) for r in [*tr, *tg]}
    d0_train = {py[r][0] for r in tr}
    near = ST.brute_near1([py[r][1] for r in tg], [py[r][1] for r in tr])
    assert [g["D0"] > 0 for g in got] == [py[r][0] in d0_train for r in tg]
    assert [g["NEAR1"] > 0 for g in got] == near
    assert [int(vs.nb[r]) for r in tg] == [len(py[r][1]) for r in tg]
    assert any(near) and sum(near) < len(near)
