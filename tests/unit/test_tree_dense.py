"""R1 (maintainer, 2026-10-20), the tree half: trees are dumped on ORIGINAL text and a corpus v6a view's
proof is SERVED (dense) text, so for a compaction-changed row the tree's ident leaves are renamed
original -> dense through the unit's compaction map before `leaves.align` (`scmd.data.tree.build.
dense_rename`). The map is the release's own (`scmd.lean.v5e_dense.write_tree_maps`, run in an
scmd-bench checkout); its FORWARD direction is what `dense_invert` inverts.

Synthetic renamed rows on `tests/fixtures/tree_train_rows.json` (real tree rows + the view's proof
stream): an "original" row is made by renaming the row's locals AWAY from the names its view proof
is written in (lengths that move byte offsets included); the original then fails `leaves.align` and,
renamed through its forward map, encodes to exactly the arrays the unrenamed row encodes to. The
scmd-bench half runs only when a checkout with `scmdb/dense_invert.py` is present (no Lean either way).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pytest

from scmd.data.tree import build as B
from scmd.data.tree import leaves as L
from scmd.lean import v5e_dense as VD

REPO = Path(__file__).resolve().parents[2]
FIX = REPO / "tests" / "fixtures" / "tree_train_rows.json"
LOCAL = re.compile(r"[xh](?:₀|[₁-₉][₀-₉]*)(?![\w'₀-₉])")


@pytest.fixture(scope="module")
def doc():
    return json.loads(FIX.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tok(doc):
    from scmd.tok.cst.tokenizer import Cst2k
    t = Cst2k.load()
    assert t.tokenizer_id == doc["tokenizer_id"]
    return t


def _row(doc, c):
    return next(r for r in doc["rows"] if int(r["tree"]["c"]) == c)


def _repl(text: str, ren: dict) -> list:
    """Every whole local token of `text` that `ren` moves, as `[start, end, old, new]` (code points)."""
    return [[m.start(), m.end(), m.group(0), ren[m.group(0)]] for m in LOCAL.finditer(text)
            if m.group(0) in ren and (m.start() == 0 or not text[m.start() - 1].isalnum())]


def _original(tree: dict, to_orig: dict) -> tuple[dict, dict]:
    """The row as a dump on ORIGINAL text would hold it, and the forward map entry that undoes it."""
    orig = B.dense_rename(tree, _repl(VD.tree_proof_text(tree), to_orig))
    fwd = {v: k for k, v in to_orig.items()}
    return orig, {"kind": "derived", "repl": _repl(VD.tree_proof_text(orig), fwd)}


#: 172062: `fun x₅ h₀ x₆ h₁ ↦ …` — two families, and `x₅ -> x₁₅` / `h₁ -> h₁₂` change byte lengths
CASES = {172062: {"x₅": "x₁₅", "h₀": "h₉", "h₁": "h₁₂"},
         134: {"h₀": "h₇"},                                  # the head of a dotted ident `h₀.lintegral_prod_left'`
         374366: {"x₁": "x₂", "x₂": "x₁"}}                   # a swap: a simultaneous rename, not a chain


@pytest.mark.parametrize("c", sorted(CASES))
def test_a_renamed_row_round_trips_its_offsets_exactly(doc, c):
    tree = _row(doc, c)["tree"]
    orig, entry = _original(tree, CASES[c])
    assert orig["src"] != tree["src"] and orig["dense_renamed"] > 0
    back = B.dense_rename(orig, entry["repl"])
    for k in ("src", "syntax", "refs", "term_ranges", "proof_off"):
        assert back.get(k) == tree.get(k), k


@pytest.mark.parametrize("c", sorted(CASES))
def test_the_original_text_fails_align_and_the_renamed_tree_encodes_exactly_as_the_dense_row(doc, tok, c):
    r = _row(doc, c)
    ids = np.asarray(r["proof"])
    orig, entry = _original(r["tree"], CASES[c])
    vs = L.view_symbols(ids, tok)
    with pytest.raises(L.Refusal) as ei:
        L.align(vs, VD.tree_proof_text(orig), {})
    assert ei.value.cls == "respell_mismatch"
    # the whole builder, three passes, with and without the map
    rows = [x for x in doc["rows"]]
    train = lambda cc: True  # noqa: E731
    ref = B.build_in_memory(rows, tok, train=train)[2]
    swapped = [{**x, "tree": orig} if int(x["tree"]["c"]) == c else x for x in rows]
    bad = B.build_in_memory(swapped, tok, train=train)[2]
    good = B.build_in_memory(swapped, tok, train=train, dense={str(c): entry})[2]
    j = next(i for i, x in enumerate(rows) if int(x["tree"]["c"]) == c)
    assert ref[j][1] == "ok" and bad[j][1] != "ok"
    assert good[j][1] == "ok" and np.array_equal(good[j][0], ref[j][0])
    assert all(np.array_equal(g[0], f[0]) and g[1] == f[1] for g, f in zip(good, ref))


def test_a_stale_map_or_a_refused_kind_is_a_root_escape_never_a_half_renamed_tree(doc, tok):
    r = _row(doc, 172062)
    orig, entry = _original(r["tree"], CASES[172062])
    stale = [[a, b, "x₉", new] for a, b, _old, new in entry["repl"]]
    with pytest.raises(L.Refusal, match="the map says"):
        B.dense_rename(orig, stale)
    for kind in sorted(VD.FORWARD_REFUSED):
        got = B.dense_row(orig, {"172062": {"kind": kind, "repl": [], "why": "w"}})
        assert got["dense_refused"].startswith(kind)
    rows = [{**x, "tree": orig} if int(x["tree"]["c"]) == 172062 else x for x in doc["rows"]]
    res = B.build_in_memory(rows, tok, train=lambda cc: True, dense={"172062": {"kind": "mismatch", "repl": []}})
    j = next(i for i, x in enumerate(rows) if int(x["tree"]["c"]) == 172062)
    assert res[2][j][1] == "dense_map_refused"
    assert L.LEDGER[-1] == "dense_map_refused" and L.LEDGER[:13][-1] == "no_syntax"
    # identity and an absent entry leave the row alone
    assert B.dense_row(r["tree"], {"172062": {"kind": "identity", "repl": []}}) is r["tree"]
    assert B.dense_row(r["tree"], {}) is r["tree"]


def test_the_refused_kinds_are_the_producers():
    assert B.DENSE_REFUSED == VD.FORWARD_REFUSED


def test_a_dense_map_file_loads_by_const(tmp_path):
    p = tmp_path / "maps.jsonl"
    p.write_text("".join(json.dumps(o) + "\n" for o in [
        {"c": 7, "module": "M", "kind": "derived", "repl": [[3, 5, "h₁", "h₀"]]},
        {"c": 8, "module": "M", "kind": "identity", "repl": []},
        {"c": 9, "module": "M", "kind": "mismatch", "repl": [], "why": "w"}]))
    by, info = B.load_dense_maps(p)
    assert set(by) == {"7", "8", "9"} and by["7"]["repl"] == [[3, 5, "h₁", "h₀"]]
    assert info["n_entries"] == 3 and info["n_with_substitutions"] == 1
    assert info["kinds"] == {"derived": 1, "identity": 1, "mismatch": 1}


def test_tree_maps_reads_several_dump_directories_in_one_name_order(tmp_path, monkeypatch):
    """`tree-maps --trees out/ out-heavy/` (the v6a dump's two directories; WP-P3): the rows of every
    directory's files in ONE name order — the order `scmd.data.tree.build --trees` reads them in
    (`build.tree_files`, the one rule) — and the meta names every directory. A module file in two of
    them is refused. The forward map itself is stubbed (its checkout test is below)."""
    def stub(rows, **kw):
        return [{"id": r["id"], "kind": "identity", "repl": []} for r in rows]
    monkeypatch.setattr(VD, "forward_renames", stub)

    def dump(d: Path, mods):
        d.mkdir()
        for m in mods:
            (d / f"{m}.jsonl").write_text(json.dumps({"id": f"gold:{m}", "c": len(m), "module": m,
                                                      "src": "theorem t : True := trivial",
                                                      "proof_off": 18}) + "\n", encoding="utf-8")
        return d
    a, b = dump(tmp_path / "out", ["M.B", "M.D"]), dump(tmp_path / "out-heavy", ["M.A", "M.CC"])
    out = tmp_path / "maps.jsonl"
    assert VD.main(["tree-maps", "--trees", str(a), str(b), "--release", "r", "--scmd-bench", "s",
                    "--out", str(out)]) == 0
    rows = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
    assert [r["module"] for r in rows] == ["M.A", "M.B", "M.CC", "M.D"]
    meta = json.loads((tmp_path / "maps.jsonl.meta.json").read_text(encoding="utf-8"))
    assert meta["trees"] == [str(a), str(b)] and meta["n_rows"] == 4
    # one directory: the meta keeps the string it always wrote
    VD.write_tree_maps(a, tmp_path / "one.jsonl", scmd_bench="s", release="r", log=lambda s: None)
    assert json.loads((tmp_path / "one.jsonl.meta.json").read_text(encoding="utf-8"))["trees"] == str(a)
    dump(tmp_path / "again", ["M.A"])
    with pytest.raises(SystemExit, match=r"M\.A\.jsonl is in both"):
        VD.write_tree_maps([a, b, tmp_path / "again"], tmp_path / "x.jsonl", scmd_bench="s",
                           release="r", log=lambda s: None)


# ── the producer, against a real scmd-bench checkout (skipped without one) ─────────────────────────
CHECKOUTS = [Path.home() / "scmd-bench-lead" / "v6-wpd"]


def _checkout():
    for p in CHECKOUTS:
        if (p / "scmdb" / "dense_invert.py").exists() and (p / "scmdb" / "compact.py").exists():
            return p
    pytest.skip("no scmd-bench checkout with scmdb/dense_invert.py")


def _release(d: Path, *, served: str, orig: str, stmt: str) -> Path:
    (d / "text" / "modules").mkdir(parents=True)
    (d / "text" / "modules" / "M.A.jsonl").write_text(
        json.dumps({"t": "row", "const": 5, "proof": orig, "renamed": []}, ensure_ascii=False) + "\n"
        + json.dumps({"t": "render", "const": 5, "form": "stmt", "text": stmt, "locals": [], "spans": []},
                     ensure_ascii=False) + "\n", encoding="utf-8")
    (d / "text" / "rows.jsonl").write_text(json.dumps({"c": 5, "proof": served}, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    return d


def test_the_forward_map_is_the_compactions_own_and_is_checked_against_the_served_proof(tmp_path):
    sb = _checkout()
    stmt = "theorem t (x₃ : Nat) (h₁ : x₃ = 0) : x₃ = x₃"
    orig = ":= by\n  subst h₁\n  exact rfl"
    served = ":= by\n  subst h₀\n  exact rfl"
    rel = _release(tmp_path / "rel", served=served, orig=orig, stmt=stmt)
    rows = [{"id": 0, "c": 5, "module": "M.A", "text": orig},
            {"id": 1, "c": 5, "module": "M.A", "text": "junk " + orig},     # a prefix the release does not have
            {"id": 2, "c": 5, "module": "M.A", "text": ":= rfl"},           # not the original proof
            {"id": 3, "c": 6, "module": "M.A", "text": orig}]               # no row record
    res = VD.forward_renames(rows, scmd_bench=sb, release=rel)
    assert [o["kind"] for o in res] == ["derived", "derived", "text_mismatch", "underivable"]
    assert res[0]["map"] == {"x₃": "x₀", "h₁": "h₀"}
    assert res[0]["repl"] == [[orig.index("h₁"), orig.index("h₁") + 2, "h₁", "h₀"]]
    assert res[1]["repl"] == [[5 + orig.index("h₁"), 5 + orig.index("h₁") + 2, "h₁", "h₀"]]
    # a release whose served proof is not the re-compaction refuses the map
    rel2 = _release(tmp_path / "rel2", served=":= by\n  subst h₃\n  exact rfl", orig=orig, stmt=stmt)
    assert VD.forward_renames(rows[:1], scmd_bench=sb, release=rel2)[0]["kind"] == "mismatch"
    # end to end through the file the builder reads
    trees = tmp_path / "trees"
    trees.mkdir()
    src = stmt + " " + orig
    (trees / "M.A.jsonl").write_text(json.dumps({"id": "gold:5", "c": 5, "module": "M.A", "src": src,
                                                 "proof_off": len((stmt + " ").encode("utf-8"))},
                                                ensure_ascii=False) + "\n", encoding="utf-8")
    meta = VD.write_tree_maps(trees, tmp_path / "maps.jsonl", scmd_bench=sb, release=rel, log=lambda s: None)
    assert meta["kinds"] == {"derived": 1} and meta["n_renamed"] == 1
    by, _info = B.load_dense_maps(tmp_path / "maps.jsonl")
    tree = {"c": 5, "id": "gold:5", "src": src, "proof_off": len((stmt + " ").encode("utf-8")),
            "syntax": None, "refs": [], "term_ranges": []}
    assert VD.tree_proof_text(B.dense_row(tree, by)) == served
