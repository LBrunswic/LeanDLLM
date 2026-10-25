"""The code-tree run wiring (`data.source = "tree"`, `scmd.train.tree`): the config surface, its refusals,
the inert proof, the FLOP term and the id classes — `unit` tier, no `$data_root`.

The real-data half (a `build_runner` over the built sidecar, steps, a checkpoint and a resume) is
`test_train_tree_measure.py`.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from scmd.common import config as config_mod
from scmd.train import run as R

REPO = Path(__file__).resolve().parents[2]
CONFIGS = REPO / "configs"
HASHES = REPO / "tests" / "fixtures" / "tree_train_config_hashes.json"

TREE_CONFIGS = ("micro-tree.toml", "pilot40m-tree.toml", "pilot40m-tree-ar.toml",
                "pilot40m-tree-ext.toml", "pilot40m-tree-pe.toml", "pilot40m-tree-anc.toml")


def _spec(name: str, *over: str) -> R.RunSpec:
    """`name` resolved with `table.key=value` overrides — a key the file does not declare is SET on
    the resolved config (`--set` refuses to create one), then parsed, so every check runs."""
    cfg = config_mod.resolve(CONFIGS / name)
    for o in over:
        path, raw = o.split("=", 1)
        table, key = path.split(".")
        val: object = raw
        for cast in (int, float):
            try:
                val = cast(raw)
                break
            except ValueError:
                pass
        cfg[table][key] = val
    return R.RunSpec.from_resolved(cfg)


def _includes(rel: str) -> list[str]:
    """`rel`'s include chain, nearest first (`include = "<file>"` lines)."""
    out, cur = [], REPO / rel
    while True:
        line = next((ln for ln in cur.read_text(encoding="utf-8").splitlines()
                     if ln.startswith("include = ")), None)
        if line is None:
            return out
        cur = cur.parent / line.split("=", 1)[1].strip().strip('"')
        out.append(cur.name)


# ── inert: no config that existed before the tree keys moves its hash, except the search tier ─────
def test_every_existing_config_hashes_as_before_except_the_search_tier(fixture_sha):
    """`tests/fixtures/tree_train_config_hashes.json` is `config_hash` of every `configs/*.toml` at
    `exp/tree-train` 01d3d35, recorded BEFORE `data.tree_sidecar` / `objective.tree_policy` existed
    and never regenerated. Every config hashes exactly as it did, except `configs/micro.toml`, which
    declares the two new optional keys (as it declares every optional key), and the one config that
    INCLUDES it (`micro-node1.toml`, which inherits them) — and deleting exactly those two keys, at
    their defaults, from either resolved config gives back its old hash, so nothing else moved."""
    fixture_sha(HASHES)
    want = json.loads(HASHES.read_text(encoding="utf-8"))["hashes"]
    assert len(want) == 48
    moved = set()
    for rel, h in sorted(want.items()):
        resolved = config_mod.resolve(REPO / rel)
        if config_mod.hash_of(resolved) == h:
            continue
        moved.add(rel)
        assert resolved["data"].pop("tree_sidecar") == ""
        assert resolved["objective"].pop("tree_policy") == "frontier"
        # X-074's `objective.ar_scoring`, declared by the search tier as every optional key is,
        # at its default — the same inert move, so it is popped the same way.
        assert resolved["objective"].pop("ar_scoring") == "all"
        # V6 (WP-F)'s `ckpt.keep_all`, declared by the search tier the same way, at its default.
        assert resolved["ckpt"].pop("keep_all") is False
        # V6 (WP-G, X-080)'s `data.train_families`, declared by the search tier at its default.
        assert resolved["data"].pop("train_families") == []
        # V6 (X-088, ruling R12)'s `data.train_subsample`, declared by the search tier at its default.
        assert resolved["data"].pop("train_subsample") == {}
        # WPM-069 (WP-O)'s `data.splits_sha256`, declared by the search tier at its default.
        assert resolved["data"].pop("splits_sha256") == ""
        assert config_mod.hash_of(resolved) == h, f"{rel} moved by more than the inert keys"
    assert moved == {"configs/micro.toml", "configs/micro-node1.toml"}
    assert "micro.toml" in _includes("configs/micro-node1.toml")


def test_a_config_declaring_no_tree_key_takes_the_inert_defaults():
    spec = _spec("pilot40m-v5e-none.toml")
    assert (spec.tree_sidecar, spec.tree_policy) == ("", "frontier")
    assert "tree_policy" not in spec.objective_knobs()
    assert dict(spec.train_config(tokens_per_example=1).objective) == \
        dict(_spec("pilot40m-v5e-none.toml").train_config(tokens_per_example=1).objective)


def test_the_new_keys_are_matched_fields_and_every_old_pair_still_diffs_nothing():
    assert {"tree_sidecar", "tree_policy"} <= set(R.MATCHED_FIELDS)
    assert R.matched_pair_diff(_spec("pilot40m.toml"), _spec("ar40m.toml")) == {}


# ── the tree configs resolve, and each differs from X-067 in its own knob alone ──────────────────
@pytest.mark.parametrize("name", TREE_CONFIGS)
def test_every_tree_config_resolves_to_a_tree_run(name):
    from scmd.model.scmd import TIERS

    spec = _spec(name)
    assert spec.source == "tree" and spec.tree_sidecar == "scratch/tree-train/sidecar"
    assert TIERS[spec.model_tier].tree
    assert spec.init_seed_from_run, "D22: every new campaign config feeds the seed into the init"
    assert spec.view_id == "545a1e673ea1b6fbf3cba6a522b9341627db8cf2fd2f6f44d4f4c518377b38b3"
    assert not spec.eval_spec.enabled


def test_the_tree_arms_differ_from_x067_in_their_own_knob_alone():
    base = _spec("pilot40m-tree.toml")
    assert (base.model_tier, base.tree_policy, base.arm) == ("pilot_tree", "frontier", "scmd")
    assert R.matched_pair_diff(base, _spec("pilot40m-tree-ar.toml")) == {
        "tree_policy": ("frontier", "preorder")}
    assert _spec("pilot40m-tree-ar.toml").arm == "ar"
    assert R.matched_pair_diff(base, _spec("pilot40m-tree-ext.toml")) == {
        "tree_policy": ("frontier", "extension")}
    assert R.matched_pair_diff(base, _spec("pilot40m-tree-pe.toml")) == {
        "model_tier": ("pilot_tree", "pilot_tree_pe")}
    assert R.matched_pair_diff(base, _spec("pilot40m-tree-anc.toml")) == {
        "model_tier": ("pilot_tree", "pilot_tree_anc")}


def test_the_tree_pilot_is_the_flat_controls_run_but_for_the_tree():
    """X-067 against X-066 (`pilot40m-v5e-ctl.toml`, D23): the model tier, the source, the sidecar
    and the two flat-objective knobs the tree objective does not read (reset to their defaults,
    since a set-but-unread knob is refused) — and nothing else."""
    diff = R.matched_pair_diff(_spec("pilot40m-v5e-ctl.toml"), _spec("pilot40m-tree.toml"))
    assert diff == {"model_tier": ("pilot_v5e", "pilot_tree"), "source": ("shards", "tree"),
                    "tree_sidecar": ("", "scratch/tree-train/sidecar"),
                    "eos_terminator": (True, False), "pad_weight": (0.1, 1.0)}


# ── the refusals ─────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("over,match", [
    (("data.source=shards",), "tree tier"),
    (("data.tree_sidecar=",), "tree_sidecar"),
    (("objective.tree_policy=preorder",), "K8"),
    (("objective.tree_policy=bfs",), "must be one of"),
    (("run.arm=ar",), "K8"),
    (("objective.pad_weight=0.5",), "flat-objective knobs"),
    (("objective.p_tac=0.1",), "flat-objective knobs"),
])
def test_a_tree_run_refuses_what_it_cannot_mean(over, match):
    with pytest.raises(R.RunError, match=match):
        _spec("micro-tree.toml", *over)


@pytest.mark.parametrize("over,match", [
    (("objective.tree_policy=extension",), "flat tier"),
    (("data.tree_sidecar=scratch/x",), "flat tier"),
    (("data.source=tree",), "no tree decoder"),
])
def test_a_flat_run_refuses_a_tree_knob(over, match):
    with pytest.raises(R.RunError, match=match):
        _spec("micro-v5e.toml", *over)


def test_the_tree_ar_arm_is_preorder_and_only_preorder():
    ar = _spec("pilot40m-tree-ar.toml")
    assert ar.objective_knobs() == {"tree_policy": "preorder"}
    with pytest.raises(R.RunError, match="K8"):
        _spec("pilot40m-tree-ar.toml", "objective.tree_policy=frontier")


def test_a_tree_objective_is_never_built_without_its_source():
    with pytest.raises(R.RunError, match="TreeSource"):
        R._objective_for(_spec("micro-tree.toml"))


def test_the_in_loop_eval_is_refused_on_a_tree_run_not_skipped():
    from scmd.train.evalspec import EvalSpec

    spec = replace(_spec("micro-tree.toml"), eval_spec=replace(EvalSpec(), enabled=True))
    with pytest.raises(R.RunError, match="no tree path"):
        R._build_evaluator(spec, None, None, "cpu")


def test_a_gate_run_refuses_a_tree_source():
    with pytest.raises(R.RunError, match="gate run may not use"):
        _spec("micro-tree.toml").check_gate(True)


# ── FLOPs ────────────────────────────────────────────────────────────────────────────────────────
def test_the_tree_flop_term_is_the_constructor_head_at_the_canvas_and_flat_is_untouched():
    from scmd.model.scmd import MICRO_TREE, MICRO_V5E

    tree = replace(MICRO_TREE, n_cons=587, n_slots=4674)
    flat = R.flops_per_example(MICRO_V5E)
    assert R._with_tree_head(flat, MICRO_V5E, 999) is flat
    at_cap = R.flops_per_example(tree)
    as_flat = R.flops_per_example(replace(MICRO_V5E, ly=tree.tree_ln))
    assert at_cap.out_head - as_flat.out_head == 2.0 * tree.d * 587 * tree.tree_ln
    assert (at_cap.enc_proj, at_cap.dec_self_attn) == (as_flat.enc_proj, as_flat.dec_self_attn)
    real = R.real_flops_per_example(tree, t=40, s1=300, s2=9000, k=16, ly=64)
    real_flat = R.real_flops_per_example(MICRO_V5E, t=40, s1=300, s2=9000, k=16, ly=64)
    assert real.out_head - real_flat.out_head == 2.0 * tree.d * 587 * 64
    assert real.forward - real_flat.forward == 2.0 * tree.d * 587 * 64


# ── legality's id classes (the stage-2 ruling) ───────────────────────────────────────────────────
def test_the_id_classes_are_the_stage_two_ruling():
    from scmd.common.schemas import N_SPECIAL
    from scmd.data.tree.types import TreeLayout
    from scmd.train.tree import TreeError, id_classes

    lay = TreeLayout(vocab_size=40, n_core=5, k_max=8, H=16, n_cons=3)
    tok, con = id_classes(lay, self_id=N_SPECIAL)
    assert len(tok) == len(con) == lay.v_out
    assert not any(tok[:N_SPECIAL]) and not any(con[:N_SPECIAL])         # specials: neither
    assert con[N_SPECIAL] and not tok[N_SPECIAL]                        # ⟨self⟩ (id 8): CONST
    assert all(tok[N_SPECIAL + 1:40]) and not any(con[N_SPECIAL + 1:40])  # cst2k [9, V): TOKEN
    assert all(con[40:45]) and not any(tok[40:45])                      # core [V, V_out): CONST
    with pytest.raises(TreeError):
        id_classes(lay, self_id=2)


def test_the_vectorised_legal_tables_are_the_element_wise_definition():
    torch = pytest.importorskip("torch")
    from scmd.data.tree import synth
    from scmd.data.tree.canvas import legal_tables

    t = legal_tables(synth.VOCAB, synth.LAYOUT, synth.TOKEN_CLASS, synth.CONST_CLASS)
    for s in range(synth.VOCAB.n_slots):
        for c in range(synth.VOCAB.n_cons):
            assert bool(t["allowed_cons"][s, c]) == (c in synth.VOCAB.allowed_cons[s])
        for lk in range(3):
            assert bool(t["allowed_leaf"][s, lk]) == (lk in synth.VOCAB.allowed_leaf[s])
    assert t["allowed_cons"].dtype == torch.bool


# ══ a tree checkpoint against the draw path (the adversarial review's blocking finding) ═══════════
def _sidecar(tmp_path, name="side", body=None):
    d = tmp_path / name
    d.mkdir()
    (d / "manifest.json").write_text(json.dumps(body or {"format": "scmd-tree/1", "vocab_sha": "v"}),
                                     encoding="utf-8")
    return d


def test_tree_corpus_id_is_the_view_folded_with_the_sidecar_manifest(tmp_path):
    from scmd.common.ids import sha256_file, sha256_obj
    from scmd.train.tree import tree_corpus_id

    d = _sidecar(tmp_path)
    got = tree_corpus_id("v" * 64, d)
    assert got == sha256_obj({"view_id": "v" * 64,
                              "tree_sidecar_manifest_sha256": sha256_file(d / "manifest.json")})
    assert got != "v" * 64


def test_the_draw_check_accepts_a_tree_checkpoint_only_with_the_sidecar_it_trained_on(tmp_path):
    """`v5e_cli.check_checkpoint_view`: before the fix a tree checkpoint's `corpus_id` was compared to
    the bare `view_id` and EVERY tree checkpoint was refused. A flat job keeps the old check; a tree
    job (`args.tree_sidecar`, as `--sampler tree` sets it) recomputes the tree `corpus_id`, so a
    rebuilt sidecar on the same view, or a flat checkpoint, is refused."""
    from argparse import Namespace

    from scmd.eval.v5e_cli import check_checkpoint_view
    from scmd.train.tree import tree_corpus_id

    vid = "a" * 64
    vman = {"view_id": vid}
    side = _sidecar(tmp_path)
    other = _sidecar(tmp_path, "rebuilt", {"format": "scmd-tree/1", "vocab_sha": "w"})
    tree_ck = {"corpus_id": tree_corpus_id(vid, side)}
    flat_ck = {"corpus_id": vid}
    flat, tree = Namespace(run="r"), Namespace(run="r", tree_sidecar=str(side))

    check_checkpoint_view(flat, flat_ck, vman)                       # the flat path, unchanged
    check_checkpoint_view(Namespace(run="r", tree_sidecar=""), flat_ck, vman)
    check_checkpoint_view(tree, tree_ck, vman)                       # the finding, fixed
    check_checkpoint_view(tree, {"corpus_id": None}, vman)           # unrecorded passes, as before
    with pytest.raises(SystemExit, match="draw it with its sidecar"):
        check_checkpoint_view(flat, tree_ck, vman)
    with pytest.raises(SystemExit, match="FLAT checkpoint"):
        check_checkpoint_view(tree, flat_ck, vman)
    with pytest.raises(SystemExit, match="trained on corpus_id"):
        check_checkpoint_view(Namespace(run="r", tree_sidecar=str(other)), tree_ck, vman)
    with pytest.raises(SystemExit, match="trained on corpus_id"):
        check_checkpoint_view(tree, tree_ck, {"view_id": "b" * 64})
    with pytest.raises(SystemExit, match="no scmd-tree/1 sidecar"):
        check_checkpoint_view(Namespace(run="r", tree_sidecar=str(tmp_path / "absent")),
                              tree_ck, vman)


def test_the_draw_path_has_one_corpus_check_and_it_is_the_helper():
    """The merge guard: `tt2/sampler`'s `cmd_v5e_draw` carried the inline `!= vman["view_id"]`
    comparison into its tree branch. Resolving the merge must keep `check_checkpoint_view` and drop
    the inline form, or the tree branch refuses every tree checkpoint again."""
    src = (REPO / "scmd" / "eval" / "v5e_cli.py").read_text(encoding="utf-8")
    assert 'ck["corpus_id"] != vman["view_id"]' not in src
    assert src.count("check_checkpoint_view(args, ck, vman)") >= 1


# ══ the sidecar wiring a TreeSource is built through (WP-M V13-05) ═══════════════════════════════
# `load_sidecar`, `population_sha`, `sidecar_vocab`, `model_config` and `identity` were reached only
# by the measure tier on the real v5e sidecar (`test_train_tree_measure.py`). Here each runs over
# the synthetic sidecar `test_tree_data.py` builds (no `$data_root`), and each refusal is triggered.
from tests.unit.test_tree_data import built, doc, sidecar, tok  # noqa: E402,F401  (fixtures)


def _host(root):
    from types import SimpleNamespace
    return SimpleNamespace(data_root=str(root))


V5E_FIXTURE, V6_FIXTURE = "tests/fixtures/eval_populations_v5e.json", "tests/fixtures/eval_populations_v6.json"


def _population(monkeypatch, root, view_id, names_sha, *, rel=V5E_FIXTURE, keys=("test1000",)):
    """Point `repo_root()` at `root`, holding a populations fixture at `rel` whose populations `keys`
    are drawn on `view_id` (`names_sha`: one sha for all, or a `{key: sha}` map) — `population_shas`
    reads the committed fixtures through it."""
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    shas = names_sha if isinstance(names_sha, dict) else {k: names_sha for k in keys}
    p.write_text(json.dumps({"populations": {k: {"view_id": view_id, "names_sha256": shas[k]}
                                             for k in keys}}), encoding="utf-8")
    monkeypatch.setattr("scmd.common.paths.repo_root", lambda: root)


def test_the_sidecar_wiring_refusals(sidecar, tmp_path, monkeypatch):
    from types import SimpleNamespace

    from scmd.train import tree as T

    out, view = sidecar
    host, spec = _host(tmp_path), SimpleNamespace(tree_sidecar="side")
    # `data.tree_sidecar`: relative under data_root, absolute as given, absent refused
    assert T.sidecar_dir(host, spec) == out
    assert T.sidecar_dir(_host("/elsewhere"), SimpleNamespace(tree_sidecar=str(out))) == out
    with pytest.raises(T.TreeError, match="needs data.tree_sidecar"):
        T.sidecar_dir(host, SimpleNamespace(tree_sidecar=""))
    with pytest.raises(T.TreeError, match="no scmd-tree/1 sidecar at"):
        T.load_sidecar(host, SimpleNamespace(tree_sidecar="absent"))
    with pytest.raises(T.TreeError, match="no scmd-tree/1 sidecar at"):
        T.sidecar_vocab(host, SimpleNamespace(tree_sidecar="absent"))
    # without a view: the sidecar's own guard alone; its vocabulary is the build's
    assert T.sidecar_vocab(host, spec).sha() == T.load_sidecar(host, spec).vocab.sha()
    # the population pin: a committed fixture must be drawn on the run's view (chosen BY the view)
    _population(monkeypatch, tmp_path / "repo", "W" * 64, "P" * 64)
    with pytest.raises(T.TreeError, match="no committed population fixture was drawn on view VVVVVVVVVVVVVVVV"):
        T.population_shas(view)
    with pytest.raises(T.TreeError, match="no committed population fixture was drawn on view"):
        T.load_sidecar(host, spec, view=view)
    _population(monkeypatch, tmp_path / "repo2", "V" * 64, "P" * 64)
    assert T.population_shas(view) == ("tests/fixtures/eval_populations_v5e.json", {"test1000": "P" * 64})
    loaded = T.load_sidecar(host, spec, view=view, verify=True)
    assert loaded.vocab.sha() == T.sidecar_vocab(host, spec).sha()
    # a sidecar built for another population, or on another view, is refused as a TreeError
    _population(monkeypatch, tmp_path / "repo3", "V" * 64, "Q" * 64)
    with pytest.raises(T.TreeError, match="built for population"):
        T.load_sidecar(host, spec, view=view)
    import copy
    other = copy.copy(view)
    other.manifest = copy.deepcopy(view.manifest)
    other.manifest["tokenizer"]["tokenizer_id"] = "U" * 64
    _population(monkeypatch, tmp_path / "repo4", "V" * 64, "P" * 64)
    with pytest.raises(T.TreeError, match="built on a different view"):
        T.load_sidecar(host, spec, view=other)


def test_the_population_fixture_is_chosen_by_the_view(sidecar, tmp_path, monkeypatch):
    """WP-M V13-07 / R20: the fixture a tree run pins is the committed one DRAWN ON ITS VIEW — the
    v5e fixture (`test1000`) for the v5e view, the v6 fixture (one population per slice) for a v6
    view — never a module constant, so a v6 `TreeSource` stops refusing its own view. A fixture whose
    populations straddle two views, two fixtures drawn on one view, and none at all are refused by
    name; and a v6 sidecar (`population_shas`, every slice pinned) loads through `load_sidecar`."""
    from types import SimpleNamespace

    from scmd.common.ids import sha256_file  # noqa: F401  (the manifest is rewritten in place below)
    from scmd.train import tree as T

    out, view = sidecar
    slices = ("init", "mathlib", "ns_euler", "p2m", "std")
    shas = {k: k[0].upper() * 64 for k in slices}
    root = tmp_path / "repo"
    _population(monkeypatch, root, "A" * 64, "P" * 64)                       # v5e: another view
    _population(monkeypatch, root, "V" * 64, shas, rel=V6_FIXTURE, keys=slices)
    assert T.population_shas(view) == (V6_FIXTURE, shas)
    v5e_view = SimpleNamespace(manifest={"view": {"view_id": "A" * 64}})
    assert T.population_shas(v5e_view) == (V5E_FIXTURE, {"test1000": "P" * 64})
    # a v6 sidecar pins every slice: it loads on its view; one missing a slice is refused
    mp = out / "manifest.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    del m["population_sha"]
    mp.write_text(json.dumps({**m, "population_shas": shas}), encoding="utf-8")
    host, spec = _host(tmp_path), SimpleNamespace(tree_sidecar="side")
    assert T.load_sidecar(host, spec, view=view, verify=True).population_shas() == frozenset(shas.values())
    mp.write_text(json.dumps({**m, "population_shas": {k: v for k, v in shas.items() if k != "std"}}),
                  encoding="utf-8")
    with pytest.raises(T.TreeError, match="built for populations"):
        T.load_sidecar(host, spec, view=view)
    # refusals: a fixture straddling two views; two fixtures on one view; none
    _population(monkeypatch, root, "V" * 64, shas, rel="tests/fixtures/eval_populations_v6b.json",
                keys=slices)
    with pytest.raises(T.TreeError, match="2 committed population fixtures were drawn on view VVVV"):
        T.population_shas(view)
    (root / "tests/fixtures/eval_populations_v6b.json").unlink()
    doc = json.loads((root / V6_FIXTURE).read_text(encoding="utf-8"))
    doc["populations"]["std"]["view_id"] = "W" * 64
    (root / V6_FIXTURE).write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(T.TreeError, match=r"\['std'\] were drawn on another view"):
        T.population_shas(view)
    (root / V6_FIXTURE).unlink()
    with pytest.raises(T.TreeError, match="no committed population fixture"):
        T.population_shas(view)


def test_the_committed_fixtures_are_the_ones_the_rule_reads():
    """The rule's file list against the repository: the v5e fixture's `test1000` is drawn on the v5e
    view, and every v6 fixture holds one population per `V6_SLICES` name, all on one view."""
    from scmd.common.schemas import V6_SLICES
    from scmd.train import tree as T

    files = T.population_fixture_files()
    assert files[0] == REPO / V5E_FIXTURE and REPO / V6_FIXTURE in files
    for f in files[1:]:
        pops = json.loads(f.read_text(encoding="utf-8"))["populations"]
        assert sorted(pops) == sorted(V6_SLICES), f
        assert len({e["view_id"] for e in pops.values()}) == 1, f


def test_model_config_supplies_the_sidecars_vocabulary_and_refuses_a_flat_tier(sidecar, tmp_path):
    from types import SimpleNamespace

    from scmd.train import tree as T

    vocab = T.sidecar_vocab(_host(tmp_path), SimpleNamespace(tree_sidecar="side"))
    with pytest.raises(T.TreeError, match="'pilot_v6' is not a tree tier"):
        T.model_config("pilot_v6", vocab)
    m = T.model_config("micro_tree", vocab)
    assert (m.tree, m.n_cons, m.n_slots) == (True, vocab.n_cons, vocab.n_slots)
    assert T.tree_layout(m).n_cons == vocab.n_cons


def test_identity_folds_the_sidecar_and_refuses_one_built_on_another_view(sidecar, tmp_path,
                                                                           monkeypatch):
    from types import SimpleNamespace

    from scmd.common.ids import sha256_file
    from scmd.train import tree as T
    from scmd.train import v5e as v5e_mod

    out, _view = sidecar
    host, spec = _host(tmp_path), SimpleNamespace(tree_sidecar="side")
    monkeypatch.setattr(v5e_mod, "identity", lambda cfg, spec, gate=False: {"view_id": "V" * 64,
                                                                           "corpus_id": "V" * 64})
    ident = T.identity(host, spec)
    assert ident["corpus_id"] == T.tree_corpus_id("V" * 64, out) != "V" * 64
    assert ident["tree_sidecar_manifest_sha256"] == sha256_file(out / "manifest.json")
    assert ident["tree_sidecar"] == str(out) and ident["tree_format"] == "scmd-tree/1"
    with pytest.raises(T.TreeError, match="no scmd-tree/1 sidecar at"):
        T.identity(host, SimpleNamespace(tree_sidecar="absent"))
    monkeypatch.setattr(v5e_mod, "identity", lambda cfg, spec, gate=False: {"view_id": "W" * 64})
    with pytest.raises(T.TreeError, match="was built on view VVVVVVVVVVVVVVVV"):
        T.identity(host, spec)

    def refuse(cfg, spec, gate=False):
        raise v5e_mod.V5eError("declared n_examples is not the trainable count")
    monkeypatch.setattr(v5e_mod, "identity", refuse)
    with pytest.raises(T.TreeError, match="trainable count"):
        T.identity(host, spec)


def test_the_build_partitions_rows_by_their_assignment():
    """`build.train_both` / `test_side`: a row is train only when train-side in EVERY split, and an
    unassigned row is neither (it is not built at all)."""
    from scmd.data.tree.build import test_side, train_both

    a = {"1": {"s": "train", "t": "train"}, "2": {"s": "train", "t": "test"}, "3": {"s": "test"}}
    assert [train_both(a, c) for c in (1, 2, 3, 4)] == [True, False, False, False]
    assert [test_side(a, c) for c in (1, 2, 3, 4)] == [False, True, True, False]
