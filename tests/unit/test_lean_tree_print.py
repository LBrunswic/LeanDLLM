"""`scmd.lean.tree_print` (the code-tree renderer's Lean client, D20/D21) and its two drivers,
`tools/measure/tree_k6.py` and `tools/measure/tree_gold_control.py`, without Lean: the tree JSON, the
request and failure contract, identical-tree dedup and module packing over a stub oracle, the inert
K10 flag on the spawn path, and each driver's pure reduction over fixture rows."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.lean import tree_print as TP
from scmd.lean import v5d_oracle
from scmd.lean import v5e_verify as VV

REPO = Path(__file__).resolve().parents[2]


def _tool(name: str):
    spec = importlib.util.spec_from_file_location(f"_{name}_under_test", REPO / "tools" / "measure" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod                  # its dataclasses resolve their module through it
    spec.loader.exec_module(mod)
    return mod


# ── the tree JSON ────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("s,parts", [
    ("Lean.Parser.Term.paren", [["s", "Lean"], ["s", "Parser"], ["s", "Term"], ["s", "paren"]]),
    ("«term_+_»", [["s", "term_+_"]]),
    ("Mathlib.Tactic.«tactic_<;>_»", [["s", "Mathlib"], ["s", "Tactic"], ["s", "tactic_<;>_"]]),
    ("«term_∘_».«x.y»", [["s", "term_∘_"], ["s", "x.y"]]),
    ("x.1", [["s", "x"], ["n", 1]]),
    ("x²", [["s", "x²"]]),
    ("[anonymous]", []),
])
def test_name_parts_inverts_name_to_string(s, parts):
    assert TP.name_parts(s) == parts


@pytest.mark.parametrize("bad", ["a..b", "a.", "«x", "«x»y"])
def test_name_parts_refuses_what_name_to_string_cannot_print(bad):
    with pytest.raises(ValueError):
        TP.name_parts(bad)


POS = ["node", "Lean.Parser.Command.declValSimple", 5, 14,
       [["atom", ":=", 5, 7],
        ["node", "Lean.Parser.Term.paren", 8, 14,
         [["node", "Lean.Parser.Term.hygienicLParen", 8, 9,
           [["atom", "(", 8, 9], ["node", "hygieneInfo", None, None, [["ident", "", "[anonymous]", None, None]]]]],
          ["ident", "rfl", "rfl", 9, 12], ["atom", ")", 13, 14]]],
        ["node", "null", None, None, []]]]


def test_positionless_and_strip_paren():
    t = TP.positionless(POS)
    assert t[1] == [["s", "Lean"], ["s", "Parser"], ["s", "Command"], ["s", "declValSimple"]]
    assert t[2][1][2][1] == ["ident", "rfl", [["s", "rfl"]], []]
    assert t[2][1][2][0][2][1] == ["node", [["s", "hygieneInfo"]], [["ident", "", [], []]]]
    s = TP.strip_paren(t)
    assert s[2][1] == TP.ident("rfl") and s[2][0] == ["atom", ":="] and len(s[2]) == 3
    assert TP.strip_paren(s) == s


def test_ident_is_the_parser_s_leaf_for_a_rendered_name():
    assert TP.ident("_root_.Nat.succ") == ["ident", "_root_.Nat.succ",
                                           [["s", "_root_"], ["s", "Nat"], ["s", "succ"]], []]


def test_tree_sha_is_content_identity():
    a = TP.positionless(POS)
    assert TP.tree_sha(a) == TP.tree_sha(json.loads(json.dumps(a)))
    assert TP.tree_sha(a) != TP.tree_sha(TP.strip_paren(a)) and len(TP.tree_sha(a)) == 32


# ── the request and the classifier ───────────────────────────────────────────────────────────────
#: the escape node exactly as the data builder writes it (LeanDLLM tt/data 36eb446,
#: `scmd/data/tree/render.py` `to_lean_json`, `["escape", category, text]` -> this); the oracle reads it
#: (`ScmdOracle/TreeIn.lean` `escapeKind`, `ScmdOracle/TreeEscape.lean`)
ESCAPE_WIRE = ["node", [["s", "scmd"], ["s", "escape"]], [["atom", "term"], ["atom", "a + b"]]]


def test_escape_node_is_the_data_builder_s_contract():
    assert TP.ESCAPE_KIND == ("scmd", "escape") and TP.ROOT_ESCAPE == "proof"
    assert TP.escape("term", "a + b") == ESCAPE_WIRE
    assert TP.oracle_json(["escape", "term", "a + b"]) == ESCAPE_WIRE
    try:
        from scmd.data.tree import render
    except ImportError:          # the data builder's module (tt/data); the literal above is its output
        render = None
    if render is not None:       # merged: the two sides must be one contract, not two copies of it
        assert tuple(render.ESCAPE_KIND) == TP.ESCAPE_KIND
        for cat, text in (("term", "a + b"), ("proof", ":= by\n  simp"), ("Lean.Parser.Attr.grindMod#0", "→")):
            assert render.to_lean_json(["escape", cat, text]) == TP.escape(cat, text)


def test_oracle_json_reads_names_as_lean_prints_them():
    plain = ["node", "Lean.Parser.Term.paren",
             [["node", "Lean.Parser.Term.hygienicLParen",
               [["atom", "("], ["node", "hygieneInfo", [["ident", "", "[anonymous]"]]]]],
              ["node", "«term_+_»", [["ident", "x₀", "x₀"], ["atom", "+"],
                                      ["escape", "Lean.«term∃__,_»#2", "≠ 0"]]],
              ["atom", ")"]]]
    j = TP.oracle_json(plain)
    assert j[1] == TP.PAREN
    hyg = j[2][0][2][1]
    assert hyg == ["node", [["s", "hygieneInfo"]], [["ident", "", [], []]]]    # the parser's empty name
    plus = j[2][1]
    assert plus[1] == [["s", "term_+_"]] and plus[2][0] == ["ident", "x₀", [["s", "x₀"]], []]
    assert plus[2][2] == TP.escape("Lean.«term∃__,_»#2", "≠ 0")
    with pytest.raises(ValueError):
        TP.oracle_json(["bogus"])


def test_request_shape_is_sampler_eval_s_contract():
    r = TP.build_request(7, "M", (("s", "Foo"), ("s", "bar")), ["atom", ":="])
    assert r == {"id": 7, "module": "M", "const": [["s", "Foo"], ["s", "bar"]], "mode": "tree_print",
                 "sep": "\n", "tree": ["atom", ":="], "width": 100}


def test_every_non_print_is_a_named_failure():
    assert TP.classify_print({"status": "printed", "printed": ":= rfl", "eq_p": False}) is None
    assert set(TP.STATUSES) == {"printed", "bad_tree", "escape_parse_error", "print_error", "parse_back_error"}
    for st in ("bad_tree", "escape_parse_error", "print_error", "parse_back_error", "timeout", "module_failed"):
        assert TP.classify_print({"status": st, "printed": None}) == f"tree_print_failed:{st}"
    assert TP.classify_print({"status": "printed", "printed": None}) == "tree_print_failed:printed"


# ── the pass over a stub oracle ──────────────────────────────────────────────────────────────────
def _target(key, module="M", c=1):
    return VV.Target(key, c, module, (("s", key),))


class StubOracle:
    """Prints a tree as its JSON; a tree whose first atom is `FAIL` is `bad_tree`; a module named
    `DIES` fails its worker for any batch of more than one request (the bisect must isolate)."""

    def __init__(self):
        self.calls: list[list[dict]] = []

    def __call__(self, reqs):
        self.calls.append(reqs)
        out = []
        for r in reqs:
            assert r["mode"] == "tree_print" and "proof" not in r
            if r["module"] == "DIES" and len(reqs) > 1:
                out.append({"id": r["id"], "status": "module_failed", "detail": "signal_9"})
            elif r["tree"] == ["atom", "FAIL"]:
                out.append({"id": r["id"], "status": "bad_tree", "printed": None, "unknown_kinds": ["X"]})
            elif r["tree"] == TP.escape("term", "?!"):
                out.append({"id": r["id"], "status": "escape_parse_error", "printed": None, "escapes": 1,
                            "escape_error": {"index": 0, "category": "term", "text": "?!", "error": "1:0: x"}})
            elif r["tree"] == ["atom", "NOENV"]:
                out.append({"id": r["id"], "status": "print_error", "printed": None, "env_error": "why"})
            else:
                out.append({"id": r["id"], "status": "printed", "printed": ":= " + json.dumps(r["tree"]),
                            "eq_p": True, "guards": 0, "print_ms": 1, "eq_exact": True})
        return out, {"n_requests": len(reqs)}


def test_identical_trees_print_once_per_target_and_map_back():
    o = StubOracle()
    a, b = ["atom", "a"], ["atom", "b"]
    items = [TP.PrintItem(0, _target("t1"), a), TP.PrintItem(1, _target("t1"), json.loads(json.dumps(a))),
             TP.PrintItem(2, _target("t2"), a), TP.PrintItem(3, _target("t1"), b),
             TP.PrintItem(4, _target("t3", "N"), ["atom", "FAIL"])]
    res = TP.print_trees(items, check=o)
    assert res.n_items == 5 and res.n_unique == 4
    assert sum(len(c) for c in o.calls) == 4
    assert res.for_item(0) is res.for_item(1) and res.for_item(0).printed == ':= ["atom", "a"]'
    assert res.for_item(2).target == "t2" and res.for_item(3).printed == ':= ["atom", "b"]'
    f = res.for_item(4)
    assert f.status == "bad_tree" and f.failure == "tree_print_failed:bad_tree" and f.printed is None
    assert f.extra["unknown_kinds"] == ["X"]
    s = TP.summarize(res)
    assert s["status"] == {"bad_tree": 1, "printed": 3} and s["eq_p_true"] == 3
    assert s["failures"] == {"tree_print_failed:bad_tree": 1}


def test_escape_and_env_failures_keep_their_reason():
    res = TP.print_trees([TP.PrintItem(0, _target("t1"), TP.escape("term", "?!")),
                          TP.PrintItem(1, _target("t2"), ["atom", "NOENV"])], check=StubOracle())
    e, v = res.for_item(0), res.for_item(1)
    assert e.failure == "tree_print_failed:escape_parse_error" and e.printed is None
    assert e.extra["escape_error"]["category"] == "term" and e.extra["escapes"] == 1
    assert v.failure == "tree_print_failed:print_error" and v.extra["env_error"] == "why"


def test_a_failed_worker_is_bisected_never_scored():
    o = StubOracle()
    items = [TP.PrintItem(i, _target(f"t{i}", "DIES"), ["atom", str(i)]) for i in range(3)]
    res = TP.print_trees(items, check=o)
    assert [res.for_item(i).status for i in range(3)] == ["printed"] * 3
    assert res.bisect_calls > 0


def test_calls_are_packed_by_module_as_the_verifier_packs_them():
    reqs = [{"id": i, "module": m} for i, m in enumerate(["A"] * 5 + ["B"] * 3 + ["C"])]
    calls = TP.plan_calls(reqs, max_requests=6, max_per_module=4)
    assert [[r["id"] for r in c] for c in calls] == [[0, 1, 2, 3], [4, 5, 6, 7, 8]]
    for c in calls:                                # never two groups of one module in one call
        mods = [r["module"] for r in c]
        assert all(mods.count(m) <= 4 for m in set(mods))


def test_calls_hold_one_module_family_each_and_one_family_packs_as_before():
    """The per-family memory policy (below) gives a call its family's caps, so — as `verify` packs
    them — a call never mixes families: a P2M module never drags a mathlib batch up to 64 GB
    workers. One family (every v5e pass) packs exactly as it did."""
    from scmd.lean.v5e_verify import family_of_module

    reqs = [{"id": i, "module": m} for i, m in enumerate(
        ["Mathlib.A", "P2M.Sol.S_x", "Mathlib.B", "Init.Data.C", "P2M.Sol.S_y"])]
    calls = TP.plan_calls(reqs)
    assert all(len({family_of_module(r["module"]) for r in c}) == 1 for c in calls)
    assert sorted(r["id"] for c in calls for r in c) == [0, 1, 2, 3, 4]
    one = [{"id": i, "module": m} for i, m in enumerate(["A"] * 5 + ["B"] * 3 + ["C"])]
    assert [[r["id"] for r in c] for c in TP.plan_calls(one, max_requests=6, max_per_module=4)] == \
        [[0, 1, 2, 3], [4, 5, 6, 7, 8]]


def test_the_bound_print_check_takes_the_verifiers_memory_policy(tmp_path, monkeypatch):
    """R22 (P2M need/cap 64/64; WP-P5 owns `FAMILY_NEED_GB`, consumed here unchanged): with
    `memory`, each tree_print call gets its modules' family's caps (`MemoryPolicy.caps_for`, never
    above the run's maxima — `v5e_verify.bound_rowcheck`'s rule), and a tree whose module's family
    needs more than the heavy cap the run can give it is answered `module_too_heavy` WITHOUT
    starting a worker (`classify_print`: `tree_print_failed:module_too_heavy`), the print half of
    `verify`'s up-front refusal. Without `memory` the three cap arguments go through as before."""
    (tmp_path / TP.MODE_SOURCE).parent.mkdir(parents=True)
    (tmp_path / TP.MODE_SOURCE).write_text("")
    pins = SimpleNamespace(scmd_bench=str(tmp_path), spec="s", scmd_bench_commit="x")
    seen = []

    def fake_rowcheck(reqs, **kw):
        seen.append(([r["module"] for r in reqs], kw["cap_gb"], kw["heavy_cap_gb"], kw["slice_cap_gb"]))
        return ([{"id": r["id"], "module": r["module"], "status": "printed", "printed": ":= rfl"}
                 for r in reqs], {"scmd_bench_commit": "x"})
    monkeypatch.setattr(v5d_oracle, "rowcheck", fake_rowcheck)
    small, big = VV.MemoryPolicy(6, 12, 16), VV.MemoryPolicy(24, 64, 64)
    check = TP.bound_tree_rowcheck(pins, memory=small)
    res, summary = check([{"id": 0, "module": "Init.Data.C"}])
    assert seen[-1] == (["Init.Data.C"], *small.caps_for("init")) and summary["caps_gb"] == list(small.caps_for("init"))
    res, summary = check([{"id": 2, "module": "P2M.Sol.S_x"}, {"id": 1, "module": "Mathlib.A"}])
    assert seen[-1] == (["Mathlib.A"], *small.caps_for("mathlib"))
    assert [r["id"] for r in res] == [2, 1], "answers in request order (check_bisect reads them so)"
    heavy = res[0]
    assert heavy["status"] == TP.TOO_HEAVY and "P2M.Sol.S_x" in heavy["why"]
    assert TP.classify_print(heavy) == "tree_print_failed:module_too_heavy" and summary["module_too_heavy"] == 1
    n = len(seen)
    res, _ = check([{"id": 3, "module": "P2M.Sol.S_y"}])            # alone: no worker at all
    assert len(seen) == n and res[0]["status"] == TP.TOO_HEAVY
    TP.bound_tree_rowcheck(pins, memory=big)([{"id": 4, "module": "P2M.Sol.S_y"}])
    assert seen[-1] == (["P2M.Sol.S_y"], *big.caps_for("p2m"))
    TP.bound_tree_rowcheck(pins, cap_gb=5, heavy_cap_gb=7, slice_cap_gb=9)([{"id": 5, "module": "P2M.Sol.S_y"}])
    assert seen[-1] == (["P2M.Sol.S_y"], 5, 7, 9)
    # through print_trees: the refused tree is a named failure, never a print and never dropped
    items = [TP.PrintItem(0, _target("t0", "P2M.Sol.S_x"), ["atom", "0"]),
             TP.PrintItem(1, _target("t1", "Mathlib.A"), ["atom", "1"])]
    out = TP.print_trees(items, check=TP.bound_tree_rowcheck(pins, memory=small))
    assert out.for_item(0).failure == "tree_print_failed:module_too_heavy"
    assert out.for_item(1).status == "printed"


# ── the spawn path: K10's flag is inert unless asked for ────────────────────────────────────────
def test_v5d_oracle_passes_the_request_timeout_only_when_asked(tmp_path, monkeypatch):
    bench = tmp_path / "bench"
    (bench / "scmdb").mkdir(parents=True)
    (bench / "scmdb" / "rowcheck.py").write_text("")
    seen: list[list[str]] = []

    def fake_run(argv, **kw):
        if argv[:2] == ["git", "rev-parse"]:
            return SimpleNamespace(returncode=0, stdout="abc\n", stderr="")
        seen.append(list(argv))
        reqs = [json.loads(l) for l in Path(argv[argv.index("--requests") + 1]).read_text().splitlines()]
        Path(argv[argv.index("--out") + 1]).write_text(
            "".join(json.dumps({"id": r["id"], "status": "alpha"}) + "\n" for r in reqs))
        return SimpleNamespace(returncode=0, stdout="{}", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    reqs = [{"id": 0, "module": "M", "const": [["s", "x"]], "sep": "\n", "proof": ":= rfl"}]
    v5d_oracle.rowcheck(reqs, scmd_bench=bench, spec=tmp_path / "s.toml")
    v5d_oracle.rowcheck(reqs, scmd_bench=bench, spec=tmp_path / "s.toml", request_timeout_s=30, max_respawns=2)
    off, on = seen
    assert "--request-timeout-s" not in off and "--max-respawns" not in off
    assert on[on.index("--request-timeout-s") + 1] == "30" and on[on.index("--max-respawns") + 1] == "2"
    tmp = lambda argv: [Path(x).name if "v5d-oracle-" in x else x for x in argv]  # noqa: E731
    assert tmp([a for a in on if a not in ("--request-timeout-s", "30", "--max-respawns", "2")]) == tmp(off)


def test_a_checkout_without_the_mode_is_refused(tmp_path):
    pins = SimpleNamespace(scmd_bench=str(tmp_path), spec="s", scmd_bench_commit="x")
    with pytest.raises(TP.TreePrintError, match="tree_print"):
        TP.bound_tree_rowcheck(pins)
    (tmp_path / TP.MODE_SOURCE).parent.mkdir(parents=True)
    (tmp_path / TP.MODE_SOURCE).write_text("")
    assert callable(TP.bound_tree_rowcheck(pins))


# ── tools/measure/tree_k6.py ─────────────────────────────────────────────────────────────────────
def _raw(tmp_path: Path, n_mod: int = 4, per: int = 3) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir()
    for m in range(n_mod):
        lines = [json.dumps({"_module": f"M{m}"})]
        for j in range(per):
            c = 100 * m + j
            lines.append(json.dumps({"id": f"gold:{c}", "c": str(c), "const": [["s", f"t{c}"]],
                                     "syntax": POS, "printed": ":=\n  (rfl)"}))
        lines.append(json.dumps({"id": "gold:x", "c": "999999", "const": [["s", "x"]], "syntax": None}))
        (raw / f"M{m}.jsonl").write_text("\n".join(lines) + "\n")
    return raw


def test_k6_draw_is_seeded_and_bounded(tmp_path):
    k6 = _tool("tree_k6")
    raw = _raw(tmp_path)
    a = k6.draw_rows(raw, 7, seed=1, per_file=2)
    assert len(a) == 7 and a == k6.draw_rows(raw, 7, seed=1, per_file=2)
    assert all(r["syntax"] for _, r in a) and max(sum(m == x for x, _ in a) for m, _ in a) <= 2
    assert [r["id"] for _, r in a] != [r["id"] for _, r in k6.draw_rows(raw, 7, seed=2, per_file=2)]


def test_k6_reduction_kills_below_the_bar(tmp_path):
    k6 = _tool("tree_k6")
    rows = k6.draw_rows(_raw(tmp_path), 10, seed=0)
    items = k6.k6_items(rows, k6.canon_fns("strip_paren"))
    assert all(it["reinflate_identity"] for it in items)

    def pr(status="printed", eq_p=True, printed=":=\n  (rfl)"):
        return TP.Printed("t", "s", status, printed if status == "printed" else None, eq_p, 0, 1,
                          TP.classify_print({"status": status, "printed": printed if status == "printed" else None}),
                          {"eq_exact": True, "cdot_parens_in": 0, "cdot_parens_out": 0})
    good = k6.reduce(items, [pr() for _ in items])
    assert good["R1"]["rate"] == 1.0 and good["kill"] is False and good["printed_identical"] == 1.0
    bad = k6.reduce(items, [pr("parse_back_error")] + [pr()] * (len(items) - 1))
    assert bad["R1"]["k"] == len(items) - 1 and bad["kill"] is True
    assert bad["failures"] == {"tree_print_failed:parse_back_error": 1}
    # an arm that loses more than parens fails the Python identity whatever Lean says
    lossy = k6.k6_items(rows, lambda x: (lambda g: ["node", g[1], g[2][:1]])(TP.positionless(x)))
    assert k6.reduce(lossy, [pr() for _ in lossy])["failures"] == {"reinflate_not_identity": len(lossy)}


# ── tools/measure/tree_gold_control.py ───────────────────────────────────────────────────────────
def test_gold_control_over_stubs(tmp_path):
    gc = _tool("tree_gold_control")
    raw = _raw(tmp_path, n_mod=2, per=2)
    pop = [("t0", 0), ("t1", 1), ("t100", 100), ("missing", 424242)]
    idx = gc.raw_index(raw, {c for _, c in pop})
    assert set(idx) == {0, 1, 100} and idx[100][0] == "M1"

    def target_of(name, c, module, parts):
        return VV.Target(name, c, module, tuple((k, p) for k, p in parts))
    items = gc.raw_items(pop, idx, target_of)
    assert [it.why for it in items] == [None, None, None, "no_gold_tree"]
    items[1] = gc.GoldItem(items[1].target, ["atom", "FAIL"], items[1].gold_printed)

    def verify_fn(cands):
        checked = [VV.Checked(t.key, t.const_id, t.module, VV.proof_sha(text),
                              VV.V_ACCEPTED if t.key != "t100" else VV.V_REJECTED, "x") for t, text in cands]
        return SimpleNamespace(checked=checked, counts=lambda: {})
    res = gc.control(items, print_check=StubOracle(), verify_fn=verify_fn)
    assert res["n_targets"] == 4 and res["accepted"] == 1 and res["accepted_rate"] == 0.25
    assert res["pass"] is False and res["tree_print_failed"] == 1 and res["refuse_tree_comparisons"] is True
    assert res["classes"] == {"accepted": 1, "no_gold_tree": 1, "rejected": 1,
                              "tree_print_failed:bad_tree": 1}
    assert [r["class"] for r in res["rows"]] == ["accepted", "tree_print_failed:bad_tree", "rejected",
                                                 "no_gold_tree"]


def test_population_reader_refuses_a_malformed_population(tmp_path):
    gc = _tool("tree_gold_control")
    pop = gc.population(REPO / "tests" / "fixtures" / "eval_populations_v5e.json", "test1000")
    assert len(pop) == 1000 and len({c for _, c in pop}) == 1000
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"populations": {"x": {"names": ["a"], "const_ids": [1, 2], "n": 2}}}))
    with pytest.raises(SystemExit):
        gc.population(p, "x")


# ── tools/measure/tree_escape_gold.py (its pure parts; the run needs tt/data and Lean) ──────────
def test_escape_gold_selection_takes_every_test_row_and_covers_each_category():
    eg = _tool("tree_escape_gold")
    rows = {0: ["term"], 1: ["tactic"], 2: ["term"], 3: ["Lean.Parser.Attr.grindMod#0"], 4: ["proof"],
            5: ["term"], 6: ["conv"], 7: ["term"]}
    const = [100 + i for i in range(8)]
    sel = eg.select(rows, const, {101, 105}, others=2)
    assert sel[:2] == [1, 5]                                         # every test1000 row first
    cats = {c for i in sel for c in rows[i]}
    assert cats == {c for r in rows.values() for c in r}             # every category covered
    assert len(sel) == len(set(sel)) and sel == eg.select(rows, const, {101, 105}, others=2)
    assert len(sel) - len(eg.select(rows, const, {101, 105}, others=0)) == 2


def test_escape_gold_reads_field_position_off_the_text_not_render_s_flag():
    eg = _tool("tree_escape_gold")
    text = "(Fin.le_castSucc_iff).2 h.symm"       # holes: `Fin.le_castSucc_iff` [1, 20), `symm` [26, 30)
    vs = SimpleNamespace(keys=["H", "x", "H"])
    spans = [(1, 20), (24, 25), (26, 30)]
    refs = [["R", 1, 1, 20, "term", [["s", "Fin"], ["s", "le_castSucc_iff"]]],
            ["R", 1, 26, 30, "term", [["s", "Eq"], ["s", "symm"]]]]
    stats: Counter = Counter()
    names = eg.gold_names(None, SimpleNamespace(HOLE="H"), {"proof_off": 0, "refs": refs}, vs, spans, text,
                          lambda b: b, stats)
    # render calls a proj's projected term "field position": the full name must survive
    assert names(0, True) == "Fin.le_castSucc_iff"
    assert names(1, True) == "symm" and names(1, False) == "symm"    # after a `.`: the last component
    assert stats["render_field_flag_disagrees"] == 2
