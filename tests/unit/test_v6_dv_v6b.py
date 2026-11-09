"""A6 re-targeted at the v6b view (WP-P4, item 5): its two view specs and the two checks its pipeline
runs (`doc/v6-view-build-2026-10-19/pipelines/dv_pipeline.sh`; the script itself is
`test_v6_pipelines.py`'s).

  * the specs are the v6a DV specs on the v6b release, with design A's `[splits]` keys exactly as A0's
    v6b spec declares them — less A0's `tokenizer_fit_exception`, which is cst2k_v6's;
  * `tools/measure/dv_links_check.py` proves the v6a links sidecar transfers to the v6b release (or
    refuses): the frozen view code checks only the sidecar's sha256;
  * `tools/measure/dv_population_check.py` refuses an A6 view that lacks a population key A6 is read
    on, or holds it off its slice's test side.

`unit` tier: synthetic releases and the hand-built v6 fixture view; no Lean, no release on disk.
"""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import pytest

from tools.measure import dv_links_check as LC
from tools.measure import dv_population_check as PC

REPO = Path(__file__).resolve().parents[2]
V = REPO / "config" / "views"
V6B_DB = "2a5b22d52b99f0dadc4458cf4f33143cab55ffb7ea58bf360c96de3c8df7003a"


# ── the specs ────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("stage", ["", "-encode"])
def test_the_v6b_dv_specs_are_the_v6a_dv_specs_on_v6b_with_a0s_design_a_assignment(stage):
    from scmd.data.view import splits2 as S
    from scmd.data.view.spec2 import ViewSpec2

    a6a = tomllib.loads((V / f"v6a-ml-cst2k-dv{stage}.toml").read_text())
    a6b = tomllib.loads((V / f"v6b-ml-cst2k-dv{stage}.toml").read_text())
    a0b = tomllib.loads((V / "v6b-ml-cst2k-encode.toml").read_text())
    assert a6b["view"] == {"name": f"v6b-ml-cst2k-dv{stage}", "database_id": V6B_DB}
    for t in set(a6a) | set(a6b):
        if t not in ("view", "splits", "fields"):
            assert a6a.get(t) == a6b.get(t), t
    # [fields] is v6a's but for `local_links`, which moved to v6b's own sidecar (2026-11-05: v6a's refused at links-check)
    assert {k: v for k, v in a6a["fields"].items() if k != "local_links"} == \
        {k: v for k, v in a6b["fields"].items() if k != "local_links"}
    # A6's held-out is A0's: the same design-A assignment keys, and not A0's tokenizer exception
    want = {k: v for k, v in a0b["splits"].items() if k != "tokenizer_fit_exception"}
    assert a6b["splits"] == want
    assert "tokenizer_fit_exception" in a0b["splits"], "A0's exception is cst2k_v6's, kept there"
    spec = ViewSpec2.load(V / f"v6b-ml-cst2k-dv{stage}.toml")
    assert spec.database_id == V6B_DB and spec.tokenizer_artifact == "scmd/tok/artifacts/cst2k_v6dv"
    assert S.design_a_params(spec.splits)["v5e_view_id"].startswith("545a1e67")
    # the links sidecar named is v6b's OWN (scmd-bench, 627f392, over the v6b release): the v6a one did not transfer
    assert a6b["fields"]["local_links"] == {
        "path": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da-links/links.jsonl",
        "sha256": "14a7d7e77bf07e659d11d2f8c74a232d61433eafcc43a00d038b6965a830d927"}
    assert a6a["fields"]["local_links"]["path"].startswith("/data/scmd-bench/releases/v6a-59a84fd0825ec6e1-links/")
    text = (V / f"v6b-ml-cst2k-dv{stage}.toml").read_text()
    assert "NO `tokenizer_fit_exception`, deliberately" in text


# ── the links check ──────────────────────────────────────────────────────────────────────────────
def _release(d: Path, db: str, rows: list[dict]) -> Path:
    (d / "text").mkdir(parents=True)
    (d / "MANIFEST.json").write_text(json.dumps({"database_id": db}))
    (d / "text" / "rows.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    return d


def _rows():
    return [{"c": 10 + i, "row": i, "module": "M", "proof": f":= by exact h{i}"} for i in range(6)] + \
           [{"c": 99, "row": 6, "module": "M", "proof": ":= by\n  have : P := h\n  exact this"}]


def _sidecar(d: Path, src: Path, db: str, rows=(6,)) -> Path:
    d.mkdir(parents=True)
    (d / "MANIFEST.json").write_text(json.dumps({"format": "scmd-links/1", "database_id": db,
                                                "release": str(src), "links_jsonl_sha256": "x"}))
    (d / "links.jsonl").write_text("".join(json.dumps({"c": 99, "row": r, "this": []}) + "\n" for r in rows))
    return d


def _box(tmp_path, change=None):
    a, b = "a" * 64, "b" * 64
    src = _release(tmp_path / "ra", a, _rows())
    rows = _rows()
    if change:
        change(rows)
    tgt = _release(tmp_path / "rb", b, rows)
    return _sidecar(tmp_path / "links", src, a), tgt


def test_identical_served_proofs_transfer(tmp_path):
    links, tgt = _box(tmp_path)
    r = LC.check(links, tgt)
    assert r["transfers"] and r["verdict"] == "transfers" and r["rows_identical"] == 7
    assert LC.main(["--links", str(links), "--release", str(tgt), "--out", str(tmp_path / "o.json")]) == 0


def test_a_changed_proof_the_sidecar_keys_or_would_key_is_a_violation(tmp_path):
    def keyed(rows):
        rows[6]["proof"] = ":= by\n  have : P := h\n  simp; exact this"
    links, tgt = _box(tmp_path, keyed)
    r = LC.check(links, tgt)
    assert not r["transfers"] and r["n_violations"] == 1 and r["violations"][0][:2] == [6, 99]
    assert LC.main(["--links", str(links), "--release", str(tgt), "--out", str(tmp_path / "o.json")]) == 1
    assert json.loads((tmp_path / "o.json").read_text())["verdict"] == "does_not_transfer"

    def would(rows):
        rows[2]["proof"] = ":= by\n  have := h\n  exact this"
    links2, tgt2 = _box(tmp_path / "w", would)
    assert LC.check(links2, tgt2)["n_violations"] == 1


def test_a_changed_proof_with_no_local_the_sidecar_links_is_counted_not_refused(tmp_path):
    def plain(rows):
        rows[1]["proof"] = ":= by simpa using h1"
        rows[3]["module"] = "M2"           # another field: counted apart
    links, tgt = _box(tmp_path, plain)
    r = LC.check(links, tgt)
    assert r["transfers"] and r["rows_proof_differs"] == 1 and r["rows_other_field_differs"] == 1


def test_misaligned_rows_a_short_release_and_a_partial_read_never_transfer(tmp_path):
    def shift(rows):
        rows[4]["c"] = 1234
    links, tgt = _box(tmp_path, shift)
    assert LC.check(links, tgt)["misaligned"] and not LC.check(links, tgt)["transfers"]
    links2, tgt2 = _box(tmp_path / "s", lambda rows: rows.pop())
    assert not LC.check(links2, tgt2)["transfers"]
    links3, tgt3 = _box(tmp_path / "p")
    r = LC.check(links3, tgt3, limit=3)
    assert r["rows_read"] == 3 and not r["transfers"] and r["verdict"].startswith("partial")


def test_a_sidecar_made_over_the_release_itself_needs_no_comparison(tmp_path):
    src = _release(tmp_path / "ra", "a" * 64, _rows())
    links = _sidecar(tmp_path / "links", src, "a" * 64)
    r = LC.check(links, src)
    assert r["transfers"] and r["verdict"] == "same_database"


# ── the population check ─────────────────────────────────────────────────────────────────────────
@pytest.fixture
def view(tmp_path):
    import test_train_v5e as TV
    return TV.build_view(tmp_path / "v", v6_slices=True)


def _fixture(view: Path, path: Path, drop=(), add=None, train_key=False) -> Path:
    import numpy as np
    side = json.loads((view / "splits.json").read_text())["assignment_by_id"]
    consts = {json.loads(l)["c"]: json.loads(l) for l in (view / "consts.jsonl").read_text().splitlines()}
    const = np.fromfile(view / "examples" / "const.i64", dtype=np.int64).tolist()
    pops = {}
    for c in const:
        for sl, s in side[str(c)].items():
            if s == "test":
                pops.setdefault(sl, {"names": [], "const_ids": []})
                pops[sl]["names"].append(consts[c]["name"])
                pops[sl]["const_ids"].append(int(c))
    if train_key:
        c = next(c for c in const if all(v == "train" for v in side[str(c)].values()))
        sl = sorted(pops)[0]
        pops[sl]["names"].append(consts[c]["name"])
        pops[sl]["const_ids"].append(int(c))
    for sl in pops:
        keep = [(n, c) for n, c in zip(pops[sl]["names"], pops[sl]["const_ids"]) if n not in drop]
        pops[sl]["names"], pops[sl]["const_ids"] = [n for n, _ in keep], [c for _, c in keep]
    if add:
        pops[sorted(pops)[0]]["names"].append(add)
        pops[sorted(pops)[0]]["const_ids"].append(None)
    path.write_text(json.dumps({"populations": pops}))
    return path


def test_every_key_present_and_evaluated_passes(view, tmp_path):
    fx = _fixture(view, tmp_path / "fx.json")
    r = PC.check(view, fx)
    assert r["ok"] and r["slices"] and all(s["ok"] and s["n"] > 0 for s in r["slices"].values())
    assert PC.main(["--view", str(view), "--fixture", str(fx), "--out", str(tmp_path / "o.json")]) == 0


def test_a_missing_key_or_a_key_off_its_test_side_is_refused_with_the_keys_on_record(view, tmp_path, capsys):
    fx = _fixture(view, tmp_path / "fx.json", add="Nope.not_a_row")
    out = tmp_path / "o.json"
    assert PC.main(["--view", str(view), "--fixture", str(fx), "--out", str(out)]) == 1
    assert "REFUSED" in capsys.readouterr().err
    doc = json.loads(out.read_text())
    assert not doc["ok"] and any("Nope.not_a_row" in s["missing"] for s in doc["slices"].values())
    fx2 = _fixture(view, tmp_path / "fx2.json", train_key=True)
    r = PC.check(view, fx2)
    assert not r["ok"] and sum(len(s["not_evaluated"]) for s in r["slices"].values()) == 1
    assert re.match(r"[0-9a-f]{64}", r["fixture_sha256"])


def _known(path: Path, view: Path, fx: Path, slice_keys: dict, *, view_id=None, fx_sha=None) -> Path:
    import hashlib
    vid = view_id or json.loads((view / "manifest.json").read_text())["view"]["view_id"]
    rec = {"format": "scmd-known-refusals/1", "view_id": vid,
           "population_fixture_sha256": fx_sha or hashlib.sha256(fx.read_bytes()).hexdigest(),
           "ruling": {"answer": "(A): score them as FAILURES for A6"},
           "slices": {sl: [{"key": k, "refusal": "tokenizer:undeclared_word"} for k in ks] for sl, ks in slice_keys.items()}}
    path.write_text(json.dumps(rec))
    return path


def test_a_known_refusal_record_excuses_exactly_its_keys_for_this_view_and_fixture(view, tmp_path, capsys):
    """The maintainer's ruling of 2026-11-09 (A): keys A6's view cannot hold are scored as A6 failures. The check
    excuses a missing key ONLY when the record names it for THIS view, fixture and slice; it still refuses an
    unlisted missing key, a listed key that IS a row (stale), a listed key outside the population, and a record of
    another view or fixture."""
    fx = _fixture(view, tmp_path / "fx.json", add="Nope.not_a_row")
    sl = sorted(json.loads(fx.read_text())["populations"])[0]
    ok = _known(tmp_path / "kr.json", view, fx, {sl: ["Nope.not_a_row"]})
    out = tmp_path / "o.json"
    assert PC.main(["--view", str(view), "--fixture", str(fx), "--out", str(out), "--known-refusals", str(ok)]) == 0
    doc = json.loads(out.read_text())
    assert doc["ok"] and doc["slices"][sl]["known_refusals"] == ["Nope.not_a_row"] and not doc["slices"][sl]["missing"]
    assert doc["known_refusals"]["ruling"].startswith("(A)") and "A6 failures" in capsys.readouterr().out
    # a key the record does not list still refuses
    fx2 = _fixture(view, tmp_path / "fx2.json", add="Also.not_a_row")
    assert not PC.check(view, fx2, known=_known(tmp_path / "kr2.json", view, fx2, {sl: ["Nope.not_a_row"]}))["ok"]
    # a listed key that IS a row: the record is stale
    row = json.loads(fx.read_text())["populations"][sl]["names"][0]
    r = PC.check(view, fx, known=_known(tmp_path / "kr3.json", view, fx, {sl: ["Nope.not_a_row", row]}))
    assert not r["ok"] and r["slices"][sl]["known_refusals_stale"] == [row]
    # another view's or another fixture's record is refused outright
    with pytest.raises(SystemExit, match="view"):
        PC.check(view, fx, known=_known(tmp_path / "kr4.json", view, fx, {sl: ["Nope.not_a_row"]}, view_id="f" * 64))
    with pytest.raises(SystemExit, match="fixture"):
        PC.check(view, fx, known=_known(tmp_path / "kr5.json", view, fx, {sl: ["Nope.not_a_row"]}, fx_sha="0" * 64))


def test_the_committed_a6_record_is_this_views_and_the_committed_fixtures():
    import hashlib
    rec = json.loads((REPO / "config" / "measurements" / "a6_population_refusals.json").read_text())
    assert rec["format"] == "scmd-known-refusals/1" and rec["view_id"].startswith("a47c185b2d18eb54")
    fx = REPO / "tests" / "fixtures" / "eval_populations_v6.json"
    assert rec["population_fixture_sha256"] == hashlib.sha256(fx.read_bytes()).hexdigest()
    assert sorted(rec["slices"]) == ["init", "std"] and sum(len(v) for v in rec["slices"].values()) == 4
