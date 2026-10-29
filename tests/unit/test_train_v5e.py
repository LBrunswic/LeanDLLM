"""The corpus v5e training data path (`scmd.train.v5e`) over a hand-built `scmd-view/2` view.

What is asserted is the seam between the view and the model, end to end on the CPU:

  * the batch is the model's contract (`doc/v5e-model-2026-10-04.md` §7): `premise_role` and
    `slot_handle` ride, every slot opens with its own handle, pointers are `V_out + j`, a core arm's
    core tokens are `[V_tok, V_out)`, and the geometry is the MODEL's, never `schemas`'s pre-v5e
    defaults;
  * every refusal fires: the view_id (CF-34), the tokenizer and its V, the geometry, the role table,
    the arm's core list (length, database), a split the view does not have, an over-long row of an
    encode-stage view, a trainable count the config mis-declares;
  * the split is keyed by `assignment_by_id`, and the K-bucket key is the K the assembly yields;
  * a real `build_runner` trains the tiny v5e tier on it: the loss falls and gold pointers are scored.

Each guard was also run against a sabotaged copy of the code (`scratch/sabotage.py`, not committed)
and failed; the cases are listed in `doc/v5e-pipeline-2026-10-04.md`.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from scmd.data.view import roles as RL  # noqa: E402
from scmd.data.view.shard2 import HOLE_ID as H_  # noqa: E402
from scmd.data.view.shard2 import ExampleRec, Shard2, ShardWriter, UniverseRec  # noqa: E402
from scmd.model.scmd import TIERS, ScmdConfig  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DB = "d" * 64
OTHER_DB = "e" * 64
VID = "a" * 64
V_SHARD = 50                     # the view's tokenizer: 50 ids; 8 is ⟨self⟩
SELF = 8
GEOM = {"lt": 16, "ly": 32, "lp": 8, "k_max": 32, "k_buckets": [16, 32], "index_pool": 64,
        "refuse": False}
T_NONE = ScmdConfig(vocab_size=64, d=16, h=2, n_enc=1, n_dec=1, lt=16, ly=32, lp=8, k_max=32,
                    index_pool=64, n_roles=RL.N_ROLES, anchor="late")
T_CORE = replace(T_NONE, n_core=3)
GOLD_SIZES = (1, 2, 3, 12)


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    """Two test tiers, as the pilot's arms are: equal but for `n_core`."""
    monkeypatch.setitem(TIERS, "t_v5e", T_NONE)
    monkeypatch.setitem(TIERS, "t_v5e_core", T_CORE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e_core", "top100")
    torch.set_num_threads(1)


def _gold(i: int) -> list[int]:
    g = GOLD_SIZES[i % len(GOLD_SIZES)]
    return sorted({(i * 7 + 3 * j) % 59 + 1 for j in range(g)})


#: The v6 stand-in's modules, one per slice root in `schemas.V6_SLICES` order, so row `i`'s module
#: (`i % 5`) names the slice it is held out in — the same module-root rule the v6 view and
#: `scmd.eval.v5e_population.slice_of_module` apply.
V6_MODULES = ("Mathlib.Order.Basic", "P2M.Sol.S_1", "NavierStokes.Core", "Init.Core", "Std.Data.List")


def v6_side(i: int) -> dict[str, str]:
    """Row `i`'s v6 assignment: test-side in ITS OWN slice (`V6_SLICES[i % 5]`) iff `i % 8` is 5 or
    6, train-side everywhere else. Every slice has at least two held-out rows at n = 48."""
    from scmd.common.schemas import V6_SLICES

    own = V6_SLICES[i % 5]
    return {s: ("test" if (s == own and i % 8 in (5, 6)) else "train") for s in V6_SLICES}


def build_view(root: Path, *, n: int = 48, stage: str = "symbols", geometry=None,
               tokenizer=None, long_proof: int | None = None, code_sha: str | None = None,
               long_slot: int | None = None, v6_slices: bool = False) -> Path:
    """`n` examples over a 60-constant universe; example `i` writes `GOLD_SIZES[i % 4]` gold
    constants, so its K bucket is 16 or 32. A `splits.json` beside it (file and novel_premises,
    keyed by const id) — or, under `v6_slices`, the FIVE v6 slices (`schemas.V6_SLICES`), row `i`
    in module `V6_MODULES[i % 5]` and held out by `v6_side`; the two-split view is untouched."""
    from scmd.common.schemas import V6_SLICES
    from scmd.data.view.spec import code_sha as _code_sha

    w = ShardWriter(root)
    modules = list(V6_MODULES) if v6_slices else ["M0", "M1", "M2"]
    for i in range(n):
        target = 1000 + i
        gold = _gold(i)
        proof, holes = [13], []
        for c in gold:
            proof += [14, H_]
            holes.append(c)
        proof += [15, H_]
        holes.append(target)
        if long_proof is not None and i == long_proof:
            proof = proof + [16] * 40
        w.add(ExampleRec(const_id=target, row=i, module=i % len(modules), family=i % 2,
                         alpha=bytes([i]) * 16,
                         target=[10, H_, 11, H_, 12], target_holes=[gold[0], 40 + i % 9],
                         proof=proof, proof_holes=holes, w=gold,
                         spans=[0, 3, 3, len(proof)], d1=[20 + i % 6, 21 + i % 6], trefs=[gold[0]]))
    uni = [UniverseRec(const_id=c, view=[H_, 16, H_, 17, 18] + ([19] * 20 if c == long_slot else []),
                       view_holes=[c, c % 50 + 1],
                       role=(RL.THEOREM if c < 40 else RL.DEFINITION), family=c % 2, ncomp=0, comp=0,
                       d1=[c + 1] if c < 60 else [], trefs=[c + 1]) for c in range(1, 61)]
    consts = {c: {"name": f"C{c}", "uid": f"{c:032x}",
                  "module": (modules[(c - 1000) % len(modules)] if v6_slices and c >= 1000 else "M"),
                  "package": "mathlib", "role": RL.THEOREM, "kind": "thm"}
              for c in [*range(1, 61), *range(1000, 1000 + n)]}
    spec = {"view": {"name": "t", "database_id": DB},
            "tokenizer": {"key": "cst2k", "stage": stage},
            "geometry": dict(geometry or GEOM), "cutoff": {"policy": "sym_total", "budget": 4},
            "distractors": {"draw": "F"}, "target": {"families": ["print", "term"]}}
    tok = tokenizer or {"name": "cst2k", "tokenizer_id": V.repo_cst2k_id(), "vocab_size": V_SHARD,
                        "self_id": SELF, "stage": "base", "artifact": None}
    w.finish(uni, consts, modules,
             {"view": {"view_id": VID, "database_id": DB, "name": "t", "spec": spec,
                       "code_sha": code_sha if code_sha is not None else _code_sha()},
              "tokenizer": tok, "stage": stage})
    if v6_slices:
        side = {str(1000 + i): v6_side(i) for i in range(n)}
        names = list(V6_SLICES)
    else:
        side = {str(1000 + i): {"file": "test" if i % 8 == 5 else "train",
                                "novel_premises": "test" if i % 12 == 7 else "train"} for i in range(n)}
        names = ["file", "novel_premises"]
    (root / "splits.json").write_text(json.dumps({"format": "scmd-view-splits/2",
                                                  "splits": names,
                                                  "assignment_by_id": side}), encoding="utf-8")
    return root


def write_cores(d: Path, *, top=("C1", "C2", "C3"), top_db: str = DB, none_db: str = OTHER_DB) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    for arm, names, db in (("none", (), none_db), ("top100", top, top_db)):
        doc = {"format": "scmd-view-core/1", "arm": arm, "recipe": "test",
               "source": {"database_id": db, "view_id": VID, "split": "file", "side": "train"},
               "n_train_rows": 1,
               "constants": [{"name": nm, "rows": 1,
                              "decl_uid": f"{int(nm[1:]):032x}" if nm[1:].isdigit() else "f" * 32}
                             for nm in names]}
        (d / f"{arm}.json").write_text(json.dumps(doc), encoding="utf-8")
    return d


class _Spec:
    """The fields `V5eSource.from_host` and `identity` read off a `RunSpec`."""

    def __init__(self, **kw):
        self.shard, self.model_tier, self.tokenizer = "v", "t_v5e", "cst2k"
        self.view_id, self.seed, self.k_bucket, self.k_choices = VID, 3, True, ""
        self.split, self.n_examples, self.effective_batch = "file,novel_premises", 0, 8
        self.__dict__.update(kw)

    @property
    def split_names(self):
        return tuple(p for p in self.split.split(",") if p)


class _Host:
    def __init__(self, root: Path):
        self.shard_root = root


@pytest.fixture
def view(tmp_path):
    build_view(tmp_path / "v")
    write_cores(tmp_path / "cores")
    return tmp_path


def _source(view, **kw):
    cores = kw.pop("cores_root", view / "cores")
    return V.V5eSource.from_host(_Host(view), _Spec(**kw), cores_root=cores)


# ── the batch is the model's contract ────────────────────────────────────────────────────────────

def test_a_v5e_batch_carries_roles_and_handles_at_the_models_geometry(view):
    src = _source(view)
    rows = list(src.universe[:8])
    b = src(rows)
    assert set(V.BATCH_KEYS) <= set(b) and "spans" in b
    k = b["premise"].shape[1]
    assert k in (16, 32) and b["premise_role"].shape == b["slot_handle"].shape == (8, k)
    assert b["target"].shape == (8, T_NONE.lt) and b["proof"].shape == (8, T_NONE.ly)
    assert b["premise"].shape[2] == T_NONE.lp
    assert all(t.dtype == torch.int64 for key, t in b.items() if key.endswith("role")
               or key in ("target", "proof", "premise", "slot_handle"))
    real = b["premise_mask"]
    assert (b["slot_handle"][~real] == -1).all() and (b["premise_role"][~real] == RL.PAD).all()
    assert ((b["premise_role"][real] >= RL.THEOREM) & (b["premise_role"][real] < RL.N_ROLES)).all()
    opener = b["premise"][:, :, 0]
    assert torch.equal(opener[real], T_NONE.index_base + b["slot_handle"][real])
    ptr = b["proof"] >= T_NONE.v_out
    assert ptr.any(), "the gold constants are written as pointers"
    for r in range(8):
        n_real = int(real[r].sum())
        assert (b["proof"][r][ptr[r]] < T_NONE.v_out + n_real).all()


def test_the_geometry_is_the_model_tiers_and_not_the_pre_v5e_schema_defaults(view):
    """`schemas.LT` is 128 and `K_MAX` 64: the pre-v5e shard geometry, which `collate`'s defaults
    still carry for every pre-v5e batch. A v5e batch is collated at the model's `Lt`/`k_max`."""
    from scmd.common import schemas

    src = _source(view, k_bucket=False)
    small = [i for i in src.universe if src.final_k(0, i) == 16][:4]
    assert len(small) == 4
    b = src(small)
    assert b["target"].shape[1] == T_NONE.lt != schemas.LT
    assert b["premise"].shape[1] == T_NONE.k_max, "dense: the premise axis is the model's k_max"
    bucketed = _source(view, k_bucket=True)
    assert bucketed(small)["premise"].shape[1] == 16, "bucketed: the batch's own K bucket"


def test_a_core_arm_writes_core_tokens_between_v_tok_and_v_out_and_never_shows_them(view):
    src = _source(view, model_tier="t_v5e_core")
    core = {1, 2, 3}
    assert src.layout.v_out == T_CORE.v_out == 64 + 3
    seen_core = False
    for i in src.universe:
        a = src.assemble(i)
        assert not core & set(a.slot_consts)
        holes = [int(x) for x in src.shard.ex("proof_holes", i)]
        written = [x for x in a.proof if x >= T_CORE.vocab_size or x == SELF]
        for x, c in zip(written, holes):
            if c in core:
                assert x == T_CORE.vocab_size + (c - 1), "core token j is V_tok + j, in list order"
                seen_core = True
            elif c != a.const_id:
                assert x >= T_CORE.v_out
    assert seen_core


def test_the_batch_runs_through_both_arms_models_and_scores_gold_pointers(view):
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import Scmd

    for tier, cfg in (("t_v5e", T_NONE), ("t_v5e_core", T_CORE)):
        src = _source(view, model_tier=tier)
        torch.manual_seed(0)
        model = Scmd(cfg)
        out = MdlmObjective(seed=0)(model, src(list(src.universe[:8])))
        assert math.isfinite(float(out.loss_sum))
        assert out.ptr_gold_n and out.ptr_gold_n > 0, f"{tier}: gold pointer positions are scored"


def test_an_assembly_built_at_the_shards_v_instead_of_the_models_is_refused(view):
    """The classic slip: the assembler takes `V` from the shard's tokenizer (50 here, 1,846 for a
    base-stage cst2k view) instead of the model's `V_tok` (64; 2,560 at the pilot). Every core id,
    pointer and index id would then sit 14 rows below where the model reads it."""
    from scmd.data.view.assemble2 import Arm, V5eAssembler

    src = _source(view)
    wrong = V5eAssembler(src.shard, Arm("none", ()), vocab_size=V_SHARD, self_id=SELF, H=64,
                         k_max=32, buckets=(16, 32), c_max=4)
    with pytest.raises(V.V5eError, match="id layout"):
        V.V5eSource(src.shard, wrong, model_cfg=T_NONE, seed=0)


def test_a_load_is_pure_in_seed_epoch_and_row_and_the_epoch_moves_it(view):
    a, b = _source(view), _source(view)
    rows = list(a.universe[:6])
    a.set_epoch(4)
    b.set_epoch(4)
    x, y = a(rows), b(rows)
    assert all(torch.equal(x[k], y[k]) for k in V.BATCH_KEYS)
    b.set_epoch(5)
    z = b(rows)
    assert not torch.equal(x["slot_handle"], z["slot_handle"]), "π is drawn per load"


# ── K-bucketing ──────────────────────────────────────────────────────────────────────────────────

def test_final_k_is_the_bucket_the_assembly_yields_and_both_buckets_occur(view):
    src = _source(view)
    ks = {i: src.final_k(2, i) for i in src.universe}
    for i, k in ks.items():
        assert k == src.assemble(i, epoch=2).k
    assert set(ks.values()) == {16, 32}


def test_a_bucketed_stream_serves_single_k_micro_batches_and_the_collate_pads_to_that_k(view):
    from scmd.train.loop import IndexStream

    src = _source(view)
    s = IndexStream(src.n_examples, run_seed=3, epoch=1, universe=src.universe,
                    bucket_of=src.final_k, micro_batch=4)
    src.set_epoch(1)
    full = mixed = 0
    while True:
        idx = s.take(4)
        if not idx:
            break
        ks = {src.final_k(1, i) for i in idx}
        b = src(list(idx))
        assert b["premise"].shape[1] == max(ks)
        full += len(ks) == 1
        mixed += len(ks) > 1
    assert full and mixed <= 1


# ── the identity: data.view_id (CF-34) ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("declared", ["", "placeholder:phase-b-encode-view"])
def test_a_placeholder_view_id_is_refused_as_a_placeholder(view, declared):
    with pytest.raises(V.V5eError, match=r"is not a view_id \(64 hex\)"):
        _source(view, view_id=declared)


def test_a_view_id_that_is_not_the_shards_is_refused(view):
    with pytest.raises(V.V5eError, match="is not shard 'v''s view_id"):
        _source(view, view_id="b" * 64)


# ── the contract ─────────────────────────────────────────────────────────────────────────────────

def _manifest(view):
    return json.loads((view / "v" / "manifest.json").read_text())


def test_the_contract_holds_for_the_matching_tier(view):
    info, problems = V.contract(_manifest(view), T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert problems == []
    assert info["model_v_out"] == 64 and info["shard_vocab_size"] == V_SHARD


@pytest.mark.parametrize("change,needle", [
    ({"lt": 32}, "lt = 32"),
    ({"k_max": 16, "index_pool": 64}, "k_max"),
    # a pool SMALLER than the view's audited H (R9 admits a larger one: the next test)
    ({"index_pool": 32}, "index_pool = 32"),
    ({"n_roles": 0}, "n_roles"),
    ({"vocab_size": 40}, "V_tok = 40"),
    ({"index_pool": 0, "anchor": "none"}, "no index tokens"),
])
def test_each_geometry_or_vocabulary_disagreement_is_a_problem(view, change, needle):
    _info, problems = V.contract(_manifest(view), replace(T_NONE, **change), tokenizer_key="cst2k",
                                 tier_label="t")
    assert any(needle in p for p in problems), problems


def test_a_model_pool_larger_than_the_views_audited_h_is_admitted_and_recorded(view):
    """R9 (maintainer, 2026-10-20): the view never uses H — the assembler takes it from the model tier
    at load — so a tier pool >= the view's recorded `index_pool` is admitted (the v6 tiers carry 2,048
    over a view audited at 1,024). Equality still binds lt/ly/lp/k_max; an equal pool records exactly
    what it recorded before (no `model_index_pool` key); a smaller one stays refused (above)."""
    man = _manifest(view)
    info_eq, p_eq = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert p_eq == [] and "model_index_pool" not in info_eq and info_eq["view_index_pool"] == 64
    info, p = V.contract(man, replace(T_NONE, index_pool=128), tokenizer_key="cst2k", tier_label="t")
    assert p == [] and info["model_index_pool"] == 128 and info["view_index_pool"] == 64
    assert {k: v for k, v in info.items() if k != "model_index_pool"} == info_eq
    for key, val in (("lt", 32), ("ly", 64), ("lp", 16)):
        _i, p = V.contract(man, replace(T_NONE, index_pool=128, **{key: val}), tokenizer_key="cst2k",
                           tier_label="t")
        assert any(f"{key} = {val}" in x for x in p), (key, p)


def test_a_source_built_under_a_larger_pool_draws_handles_from_the_models_h(view, monkeypatch):
    """The assembler's layout takes H from the tier (`from_host`), so a tier pool above the view's
    audited H builds a source whose ids are the MODEL's: `_check_layout` passes, every real slot handle
    lies in `[0, H_model)` and every index token in `[index_base, overflow_id]` of the larger pool."""
    big = replace(T_NONE, index_pool=128)
    monkeypatch.setitem(TIERS, "t_v5e_big", big)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e_big", "none")
    src = _source(view, model_tier="t_v5e_big")
    assert src.layout.H == 128 and src.layout.overflow_id == big.overflow_id
    b = src(list(src.universe[:8]))
    real = b["premise_mask"]
    h = b["slot_handle"][real]
    assert (h >= 0).all() and (h < 128).all()
    t = b["target"]
    idx = t[t >= big.index_base]
    assert (idx <= big.overflow_id).all()


def test_a_view_encoded_by_another_tokenizer_or_artifact_is_refused(view):
    man = _manifest(view)
    _i, p = V.contract(man, T_NONE, tokenizer_key="ms16k", tier_label="t")
    assert any("cst2k" in x for x in p)
    man["tokenizer"]["tokenizer_id"] = "0" * 64
    _i, p = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert any("encoded with cst2k" in x for x in p)
    man["tokenizer"].update(name="standin-base", tokenizer_id=V.repo_cst2k_id())
    _i, p = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert any("standin" in x for x in p)


def test_an_encode_stage_view_must_carry_the_models_v_exactly(view):
    man = _manifest(view)
    man["stage"] = "encode"
    _i, p = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert any("encode-stage" in x for x in p)
    man["tokenizer"]["vocab_size"] = 64
    _i, p = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert p == []


@pytest.mark.parametrize("self_id", [None, -1, V_SHARD])
def test_a_self_id_outside_the_shards_vocabulary_is_a_problem(view, self_id):
    """WP-M X2-03: the ⟨self⟩ id the assembler writes must be one of the shard's own `V` ids —
    absent, negative and `V` itself (one past the last) are each a problem; the shard's `SELF` is not
    (`test_the_contract_holds_for_the_matching_tier`)."""
    man = _manifest(view)
    man["tokenizer"]["self_id"] = self_id
    _i, p = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert any(f"⟨self⟩ id {self_id!r} is not a token of its own vocabulary" in x for x in p), p


def test_the_source_refuses_a_contract_breach_before_it_reads_the_shard(view):
    with pytest.raises(V.V5eError, match="REFUSED"):
        _source(view, tokenizer="ms16k")


# ── the arm and its core list ────────────────────────────────────────────────────────────────────

def test_a_core_list_whose_length_is_not_the_tiers_n_core_is_refused(view, tmp_path):
    write_cores(tmp_path / "c4", top=("C1", "C2", "C3", "C4"))
    with pytest.raises(V.V5eError, match="n_core = 3"):
        _source(view, model_tier="t_v5e_core", cores_root=tmp_path / "c4")


def test_a_non_empty_core_list_from_another_database_is_refused_and_an_empty_one_is_not(view, tmp_path):
    write_cores(tmp_path / "cx", top_db=OTHER_DB)
    with pytest.raises(V.V5eError, match="another arm"):
        _source(view, model_tier="t_v5e_core", cores_root=tmp_path / "cx")
    src = _source(view, cores_root=tmp_path / "cx")      # `none`: empty, built elsewhere, harmless
    assert src.info["n_core"] == 0


def test_an_unresolved_core_name_keeps_its_row_and_is_reported(view, tmp_path):
    write_cores(tmp_path / "cu", top=("C1", "Nope.nothing", "C3"))
    src = _source(view, model_tier="t_v5e_core", cores_root=tmp_path / "cu")
    assert src.info["n_unresolved"] == 1 and src.info["unresolved"] == ["Nope.nothing"]
    assert src.layout.v_out == T_CORE.v_out


def test_a_missing_core_list_is_refused_rather_than_taken_as_empty(view, tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(V.V5eError, match="no core list"):
        _source(view, cores_root=tmp_path / "empty")


def test_a_core_list_naming_another_arm_is_refused(view, tmp_path):
    """WP-M X2-04: the file `top100.json` whose own `arm` field names another arm is that arm's
    list, whatever its file name says — refused, never trained as `top100`'s."""
    d = write_cores(tmp_path / "ca")
    doc = json.loads((d / "top100.json").read_text())
    doc["arm"] = "lean_core"
    (d / "top100.json").write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(V.V5eError, match="is the core list of arm 'lean_core', not 'top100'"):
        _source(view, model_tier="t_v5e_core", cores_root=d)


def test_every_v5e_model_tier_names_its_arm_and_an_unknown_tier_is_refused():
    for name, cfg in TIERS.items():
        if cfg.index_pool and name not in ("t_v5e", "t_v5e_core"):
            assert name in V.ARM_OF_TIER, name
    assert V.ARM_OF_TIER["pilot_v5e_top100"] == "top100"
    assert V.ARM_OF_TIER["pilot_v5e_leancore"] == "lean_core"
    with pytest.raises(V.V5eError, match="names no D7 arm"):
        V.arm_of("pilot")


def test_the_committed_lean_core_list_is_the_lean_core_tiers_length():
    """The Lean-core list rebuilt from the training view (164 names; the same size on the final view 545a1e67…) is the
    Lean-core arm's `n_core`; `resolve_arm` refuses any other length. (Until 2026-10-05 the tier
    carried a placeholder of 256 that no committed list matched.)"""
    from scmd.model.scmd import V5E_LEAN_CORE_N_CORE

    p = V.committed_cores_root() / "lean_core.json"
    if p.is_file():
        n = len(json.loads(p.read_text())["constants"])
        assert n != V5E_LEAN_CORE_N_CORE or TIERS["pilot_v5e_leancore"].n_core == n
    else:
        with pytest.raises(V.V5eError, match="no core list"):
            V.resolve_arm("lean_core", None, TIERS["pilot_v5e_leancore"], database_id=DB)


# ── the split, keyed by assignment_by_id ─────────────────────────────────────────────────────────

def test_the_training_universe_is_train_side_of_every_named_split_by_const_id(view):
    src = _source(view)
    doc = json.loads((view / "v" / "splits.json").read_text())
    side = doc["assignment_by_id"]
    for i in range(len(src.shard)):
        c = str(int(src.shard.const[i]))
        train = all(side[c][s] == "train" for s in ("file", "novel_premises"))
        assert (i in src.universe) == train
    held = V.heldout_rows(doc, src.shard, ("file", "novel_premises"))
    assert sorted(set(held) | set(src.universe)) == list(range(len(src.shard)))
    assert not set(held) & set(src.universe)


def test_a_split_the_view_does_not_have_is_refused(view):
    with pytest.raises(V.V5eError, match="temporal"):
        _source(view, split="file,temporal,novel_premises")


def test_no_split_trains_on_the_whole_view(view):
    src = _source(view, split="")
    assert src.universe is None and src.n_examples == 48


def test_a_view_without_splits_json_is_refused_when_a_split_is_named(view):
    """WP-M V03-03: a named split over a view that ships no `splits.json` is refused — never read as
    "nothing held out"; with no split named the file is not needed (the test above)."""
    (view / "v" / "splits.json").unlink()
    with pytest.raises(V.V5eError, match=r"no .*splits\.json: a v5e view's split is written beside"):
        _source(view)
    assert _source(view, split="").universe is None


def test_a_split_that_selects_no_row_is_refused(view):
    """WP-M V03-03: a split that puts every row test-side leaves no training universe — refused,
    rather than a run over nothing (or, downstream, over everything)."""
    p = view / "v" / "splits.json"
    doc = json.loads(p.read_text())
    for side in doc["assignment_by_id"].values():
        side["file"] = "test"
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(V.V5eError, match="data.split = 'file,novel_premises' selects 0 of 48 view rows"):
        _source(view)


# ── truncation ───────────────────────────────────────────────────────────────────────────────────

def test_a_symbols_stage_cut_is_counted_and_an_encode_stage_proof_cut_refuses(tmp_path):
    build_view(tmp_path / "v", long_proof=0)
    write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(_Host(tmp_path), _Spec(split=""), cores_root=tmp_path / "cores")
    assert not src.refuse_truncation
    src([0, 1])
    assert src.stats["truncated_proof"] == 1
    src.refuse_truncation = True
    with pytest.raises(V.V5eError, match="cut at collate"):
        src([0, 1])


def test_a_slot_view_over_lp_is_counted_and_never_refused_at_either_stage(tmp_path):
    """The view's build refuses a row whose TARGET or PROOF is over-long (encode stage); a slot is
    shared across examples and refused for length at no stage, so its cut is counted only."""
    build_view(tmp_path / "v", long_slot=_gold(0)[0])
    write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(_Host(tmp_path), _Spec(split=""), cores_root=tmp_path / "cores")
    src.refuse_truncation = True
    src([0])
    assert src.stats["truncated_slot"] >= 1 and src.stats["examples_with_a_slot_cut"] == 1


# ── identity ─────────────────────────────────────────────────────────────────────────────────────

def test_identity_counts_the_trainable_rows_and_refuses_a_misdeclared_count(view):
    src = _source(view)
    n = src.n_examples
    ident = V.identity(_Host(view), _Spec(n_examples=n))
    assert ident["corpus_id"] == VID and ident["n_examples"] == n < 48
    assert ident["splits_sha"] and ident["view_code_same"]
    with pytest.raises(V.V5eError, match="trainable examples"):
        V.identity(_Host(view), _Spec(n_examples=n + 1))


def test_a_gate_run_refuses_a_symbols_stage_view_and_moved_view_code(tmp_path):
    build_view(tmp_path / "v", code_sha="0" * 64)
    spec = _Spec(split="", n_examples=48)
    with pytest.raises(V.V5eError, match="encode-stage"):
        V.identity(_Host(tmp_path), spec, gate=True)
    ident = V.identity(_Host(tmp_path), spec)
    assert ident["view_code_same"] is False, "recorded for a non-gate run"


def test_a_gate_run_refuses_an_encode_stage_view_whose_code_moved(tmp_path):
    """WP-M V01-01: the test above stops at the STAGE refusal, so the view-code refusal behind it was
    reached by no test. An encode-stage view built with other view code is refused for a gate run;
    the same view built with this repo's view code is admitted."""
    build_view(tmp_path / "moved" / "v", stage="encode", code_sha="0" * 64)
    build_view(tmp_path / "same" / "v", stage="encode")
    spec = _Spec(split="", n_examples=48)
    with pytest.raises(V.V5eError, match="the view code moved since v was built"):
        V.identity(_Host(tmp_path / "moved"), spec, gate=True)
    ident = V.identity(_Host(tmp_path / "same"), spec, gate=True)
    assert ident["view_stage"] == "encode" and ident["view_code_same"] is True


# ── the run entrypoint ───────────────────────────────────────────────────────────────────────────

def _testbox(tmp_path, monkeypatch):
    from scmd.common import paths as paths_mod

    d = tmp_path / "cfg" / "hosts"
    d.mkdir(parents=True, exist_ok=True)
    (d / "testbox.toml").write_text(
        '[host]\nname = "testbox"\nrole = "dev"\n'
        f'[paths]\ndata_root = "{tmp_path / "data"}"\n'
        '[lean]\nenabled = false\n'
        '[gpu]\nindex = 0\nname = "NVIDIA GeForce RTX 4090"\nvram_gb = 24\n'
        'tiers_allowed = ["tiny"]\n'
        f'lock_path = "{tmp_path / "data" / "locks" / "gpu0.lock"}"\n', encoding="utf-8")
    (tmp_path / "data" / "shards").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv(paths_mod.ENV_CONFIG_DIR, str(tmp_path / "cfg"))
    monkeypatch.setenv(paths_mod.ENV_HOST, "testbox")
    return paths_mod.load_host_config()


def _run_spec(n_examples: int, **data):
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg["run"].update(model_tier="t_v5e", device="cpu", epochs=3)
    cfg["data"].update({"shard": "v5e_test", "view_id": VID, "n_examples": n_examples,
                        "split": "file,novel_premises", **data})
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2, peak_lr=3e-3)
    return R.RunSpec.from_resolved(cfg)


@pytest.fixture
def runbox(tmp_path, monkeypatch):
    from scmd.train import run as R

    cfg = _testbox(tmp_path, monkeypatch)
    build_view(cfg.shard_root / "v5e_test")
    cores = write_cores(tmp_path / "cores")
    monkeypatch.setattr(V, "committed_cores_root", lambda: cores)
    sh = Shard2(cfg.shard_root / "v5e_test")
    u, _ = V.train_universe(cfg.shard_root / "v5e_test", sh, ("file", "novel_premises"))
    assert len(sh) == 48 and 0 < len(u) < 48
    return cfg, R, len(u)


V6_SPLIT = "mathlib,p2m,ns_euler,init,std"


@pytest.fixture
def runbox_v6(tmp_path, monkeypatch):
    """`runbox` on the v6 stand-in: five slices in `splits.json`, trained on all five."""
    from scmd.common.schemas import V6_SLICES
    from scmd.train import run as R

    cfg = _testbox(tmp_path, monkeypatch)
    build_view(cfg.shard_root / "v5e_test", v6_slices=True)
    cores = write_cores(tmp_path / "cores")
    monkeypatch.setattr(V, "committed_cores_root", lambda: cores)
    sh = Shard2(cfg.shard_root / "v5e_test")
    u, _ = V.train_universe(cfg.shard_root / "v5e_test", sh, V6_SLICES)
    assert len(sh) == 48 and len(u) == 36          # 12 rows are held out, 2-3 per slice
    return cfg, R, len(u)


def test_shard_source_routes_a_v5e_view_for_training_and_refuses_it_for_pre_v5e_consumers(runbox):
    cfg, R, n = runbox
    spec = _run_spec(n)
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    assert isinstance(src, V.V5eSource) and src.n_examples == n
    with pytest.raises(R.RunError, match="v5e"):
        R.ShardSource.from_host(cfg, spec, device="cpu")


def test_the_run_level_contracts_read_the_v5e_view(runbox):
    cfg, R, n = runbox
    spec = _run_spec(n)
    got = R.check_shard_vocab_contract(spec, cfg, TIERS["t_v5e"])
    assert got["checked"] and got["model_v_out"] == 64 and got["view_id"] == VID
    ident = R.shard_identity(cfg, spec)
    assert ident["corpus_id"] == VID and ident["n_examples"] == n
    # the view names no artifact, so the run's tokenizer is the committed default — in full (V02-01)
    assert R.tokenizer_identity(spec, cfg) == f"cst2k:{V.repo_cst2k_id()[:16]}"
    with pytest.raises(R.RunError, match="view_id"):
        R.check_shard_vocab_contract(_run_spec(n, view_id="placeholder"), cfg, TIERS["t_v5e"])
    with pytest.raises(R.RunError, match="trainable"):
        R.shard_identity(cfg, _run_spec(n + 1))


def test_build_runner_trains_the_tiny_v5e_tier_on_a_view_and_the_loss_falls(runbox):
    """The smoke rung's claim at unit size: a real `build_runner` over a v5e view, K-bucketed —
    the loss falls and every step scores gold pointer positions."""
    from scmd.train import metrics as M

    cfg, R, n = runbox
    spec = _run_spec(n, k_bucket=True)
    store = M.MetricStore.for_host(cfg)
    try:
        runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False)
        assert isinstance(runner.source, V.V5eSource)
        assert runner.trainer.stream.bucket_of.fn == runner.source.final_k   # wrapped by EpochBuckets
        assert runner.flops_cfg is TIERS["t_v5e"], "a bucketed step is priced at its own K"
        losses, gold = [], []
        for _ in range(spec.total_steps):
            out = runner.trainer.run_step()
            losses.append(out.loss)
            gold.append(out.ptr_frac_gold)
        assert all(math.isfinite(x) for x in losses)
        assert min(gold) > 0.0
        k = len(losses) // 3
        assert np.mean(losses[-k:]) < np.mean(losses[:k]), losses
    finally:
        store.close()


def test_the_start_event_records_the_view_the_arm_and_the_layout(runbox):
    from scmd.train import metrics as M

    cfg, R, n = runbox
    store = M.MetricStore.for_host(cfg)
    try:
        runner = R.build_runner(_run_spec(n), cfg, store=store, take_lease=False, supervise=False)
        d = runner.source.describe()
        assert d["view_id"] == VID and d["arm"] == "none" and d["n_core"] == 0
        assert d["layout"] == {"V_tok": 64, "V_out": 64, "index_base": 96, "overflow_id": 160}
        assert d["view_code_same"] is True and d["split"] == ["file", "novel_premises"]
    finally:
        store.close()


# ── eval: decode, and the in-loop held-out pass keyed by assignment_by_id ────────────────────────

class _Tok:
    """The stand-in's interface as `decode2` reads it since the view's c1b89d2: `decode(ids, filled)`
    writes `filled[k]` at the k-th hole (`HOLE_ID`), every other id as text."""

    self_id = SELF

    def decode(self, ids, filled=()):
        it = iter(filled)
        return "".join(next(it) if i == H_ else f"<{i}>" for i in ids)


def test_a_core_arms_gold_proof_decodes_core_ids_and_pointers_back_to_their_constants(view):
    src = _source(view, model_tier="t_v5e_core")
    seen = set()
    for i in src.universe:
        a = src.assemble(i)
        d = src.decode(a.proof, a, tok=_Tok(), name_parts=lambda c: (("s", f"C{c}"),))
        holes = [int(x) for x in src.shard.ex("proof_holes", i)]
        assert [c for _s, _e, c, _h in d.names] == holes
        for _s, _e, c, how in d.names:
            want = "self" if c == a.const_id else ("core" if c in (1, 2, 3) else "pointer")
            assert how == want
            seen.add(how)
    assert seen == {"self", "core", "pointer"}


def test_decoding_an_index_id_raises_because_the_model_cannot_write_one(view):
    from scmd.tok.render import PointerError

    src = _source(view)
    a = src.assemble(src.universe[0])
    with pytest.raises(PointerError):
        src.decode([src.layout.index_base + 3], a, tok=_Tok(), name_parts=lambda c: (("s", f"C{c}"),))


def _eval_spec(n, eval_extra=None, **data):
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg["run"].update(model_tier="t_v5e_core", device="cpu", epochs=2)
    cfg["data"].update({"shard": "v5e_test", "view_id": VID, "n_examples": n,
                        "split": "file,novel_premises", **data})
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2)
    cfg["eval"] = {"enabled": True, "every_steps": 2, "limit": 0, "draws": 2, "micro_batch": 4,
                   **(eval_extra or {})}
    return R.RunSpec.from_resolved(cfg)


def test_the_in_loop_eval_holds_out_the_views_splits_by_const_id_and_scores_a_core_arm(runbox):
    from scmd.model.scmd import Scmd

    cfg, R, n = runbox
    spec = _eval_spec(n)
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    src.set_epoch(3)
    ev = R._build_evaluator(spec, cfg, src, "cpu")
    assert src.ds.epoch == 3, "the training source's epoch is put back"
    assert ev.design.splits == ("file", "novel_premises")
    assert set(ev.design.rows) == set(range(48)) - set(src.universe)
    torch.manual_seed(0)
    model = Scmd(T_CORE)
    out = ev.score(model, step=0)
    assert set(out["populations"]) == {"union", "file", "novel_premises"}
    assert all(math.isfinite(p["loss"]) for p in out["populations"].values())
    ptr = out["classes"]
    assert ptr["heldout_ptr_top1_t1"] is not None


def test_the_in_loop_pointer_metrics_on_a_core_arm_count_pointers_from_v_out(runbox, monkeypatch):
    """The call site hands `_add_ptr_t1` the model's `V_out`. A gold proof's core token is
    vocabulary there; read at `vocab_size` it would be scored as a pointer position."""
    from scmd.eval import inloop as IL
    from scmd.model.scmd import Scmd

    cfg, R, n = runbox
    spec = _eval_spec(n)
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    ev = R._build_evaluator(spec, cfg, src, "cpu")
    got = []
    real = IL._add_ptr_t1
    monkeypatch.setattr(IL, "_add_ptr_t1", lambda acc, spos, proof, v: (got.append(v),
                                                                          real(acc, spos, proof, v)))
    torch.manual_seed(0)
    ev.score(Scmd(T_CORE), step=0)
    assert got and set(got) == {T_CORE.v_out}


def test_an_in_loop_eval_over_a_split_the_run_does_not_train_on_is_refused(runbox):
    """WP-C relaxed the pre-v6 equality rule (eval splits == the view's) to `eval ⊆ train ⊆ view`:
    a row test-side in a split the run TRAINS ON is outside its universe by construction, and a
    split it does not train on offers no such guarantee. Both the subset and the equality cases
    pass; naming a split the run does not train on, or one the view lacks, is refused."""
    cfg, R, n = runbox
    spec = _eval_spec(n)
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    narrowed = replace(spec, split="file",
                       eval_spec=replace(spec.eval_spec, splits=("novel_premises",)))
    with pytest.raises(R.RunError, match="does not train on"):
        R._build_evaluator(narrowed, cfg, src, "cpu")
    absent = replace(spec, split="file,novel_premises,temporal",
                     eval_spec=replace(spec.eval_spec, splits=("temporal",)))
    with pytest.raises(R.RunError, match="splits.json does not have"):
        R._build_evaluator(absent, cfg, src, "cpu")
    # the subset case: hold out `file` alone on a run that trains on both
    sub = replace(spec, eval_spec=replace(spec.eval_spec, splits=("file",)))
    ev = R._build_evaluator(sub, cfg, src, "cpu")
    assert ev.design.splits == ("file",) and ev.design.sha_version == 1
    assert not set(ev.design.rows) & set(src.universe)


def test_a_universe_that_contains_a_held_out_row_is_refused_by_the_evaluator(runbox):
    """WP-M X2-07: the split rules above make a leak impossible by construction; the evaluator also
    CHECKS it (`_build_evaluator`'s backstop). A source whose training universe has gained one
    held-out row is refused rather than scored."""
    cfg, R, n = runbox
    spec = _eval_spec(n)
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    held = V.heldout_rows(src.splits_doc, src.shard, spec.split_names)
    assert held and not set(held) & set(src.universe)
    src.universe = tuple(sorted({*src.universe, held[0]}))
    with pytest.raises(R.RunError, match=rf"1 held-out rows are in the training universe \(first \[{held[0]}\]\)"):
        R._build_evaluator(spec, cfg, src, "cpu")


def test_the_in_loop_eval_holds_out_five_v6_slices_and_emits_per_slice_class_rows(runbox_v6):
    """WP-C (corpus v6): the five slices are five populations, each class metric is an exact sum
    over the slice's own chunks, and `heldout_content_loss/<slice>` is on the record — the row a
    `[curriculum] advance = "heldout"` trigger reads."""
    from scmd.common.schemas import V6_SLICES
    from scmd.eval.inloop import CLASS_METRICS, PTR_T1_METRICS
    from scmd.model.scmd import Scmd

    cfg, R, n = runbox_v6
    spec = _eval_spec(n, split=V6_SPLIT)
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    ev = R._build_evaluator(spec, cfg, src, "cpu")
    assert ev.design.splits == V6_SLICES and ev.design.sha_version == 2
    assert set(ev.design.rows) == set(range(48)) - set(src.universe) and len(ev.design.rows) == 12
    assert all(ev.design.populations[s] >= 2 for s in V6_SLICES)
    torch.manual_seed(0)
    out = ev.score(Scmd(T_CORE), step=0)
    assert set(out["populations"]) == {"union", *V6_SLICES}
    assert set(out["classes_by_population"]) == {"union", *V6_SLICES}
    assert out["classes"] == out["classes_by_population"]["union"]
    rows = {k: (v, nn) for k, v, nn in ev.rows(out)}
    for s in V6_SLICES:
        n_s = ev.design.populations[s]
        assert rows[f"heldout_loss/{s}"][1] == n_s
        assert rows[f"heldout_content_loss/{s}"][1] == n_s
        assert rows[f"heldout_contentonly_loss/{s}"][1] == n_s
        assert math.isfinite(rows[f"heldout_content_loss/{s}"][0])
    # the union's class rows keep their bare names, and every per-slice row parses as EvalKey
    from scmd.train.metrics import EvalKey
    for k in rows:
        key = EvalKey.parse(k)
        assert key.metric in {"heldout_loss", *CLASS_METRICS, *PTR_T1_METRICS}
        assert key.split in ("", *V6_SLICES)
    # the union's content loss lies between the slices' (it is their weight-weighted combination)
    by = out["classes_by_population"]
    w = {s: sum(len(ev.design.chunks[ci].rows) for ci in ev.design.chunks_in(s)) for s in V6_SLICES}
    assert sum(w.values()) == len(ev.design.rows)
    assert min(by[s]["heldout_content_loss"] for s in V6_SLICES) <= by["union"]["heldout_content_loss"] \
        <= max(by[s]["heldout_content_loss"] for s in V6_SLICES)


def test_a_v6_run_may_hold_out_a_slice_subset_with_a_stratified_limit(runbox_v6):
    from scmd.model.scmd import Scmd

    cfg, R, n = runbox_v6
    spec = _eval_spec(n, eval_extra={"splits": ["init", "std"], "limit": 3, "stratified": True},
                      split=V6_SPLIT)
    assert spec.eval_spec.splits == ("init", "std") and spec.eval_spec.stratified
    src = R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True)
    ev = R._build_evaluator(spec, cfg, src, "cpu")
    assert ev.design.splits == ("init", "std")
    assert ev.design.populations[""] == 3 and ev.design.populations["init"] >= 1 \
        and ev.design.populations["std"] >= 1
    assert dict(ev.design.limit_per_split) == {"init": 2, "std": 1} or \
        dict(ev.design.limit_per_split) == {"init": 1, "std": 2}
    assert not set(ev.design.rows) & set(src.universe)
    torch.manual_seed(0)
    rows = {k for k, _, _ in ev.rows(ev.score(Scmd(T_CORE), step=0))}
    assert "heldout_loss/init" in rows and "heldout_loss/std" in rows
    assert not any(k.endswith("/mathlib") for k in rows)
    # an explicit quota is honoured, and enters the sha
    spec2 = _eval_spec(n, eval_extra={"splits": ["init", "std"], "limit_per_split": {"init": 1}},
                       split=V6_SPLIT)
    ev2 = R._build_evaluator(spec2, cfg, src, "cpu")
    assert ev2.design.populations["init"] == 1 and ev2.design.populations["std"] == 2
    assert ev2.design.design_sha != ev.design.design_sha


def test_a_v5d_view_is_compared_against_a_declared_view_id_and_unchanged_without_one(tmp_path):
    """CF-34 for the v5d views too, when a config names a view_id: the manifest's `extra.view`
    must carry it. A config that names none reads a v5d view exactly as before."""
    import types

    from scmd.common import config as config_mod
    from scmd.train import run as R

    d = tmp_path / "v5d"
    d.mkdir()
    (d / "manifest.json").write_text(json.dumps({
        "corpus_id": "c" * 64, "n_examples": 4,
        "extra": {"view": {"view_id": VID, "database_id": DB}}}), encoding="utf-8")
    host = types.SimpleNamespace(shard_root=tmp_path, name="t")
    cfg = config_mod.resolve(REPO / "configs" / "pilot40m.toml")
    cfg["data"].update({"shard": "v5d", "n_examples": 4, "split": ""})
    cfg["optim"].update({"warmup_steps": 1})
    cfg["run"].update({"epochs": 2})
    plain = R.RunSpec.from_resolved(cfg)
    assert R.shard_identity(host, plain)["corpus_id"] == "c" * 64
    named = R.RunSpec.from_resolved({**cfg, "data": {**cfg["data"], "view_id": VID}})
    assert R.shard_identity(host, named)["view_id"] == VID
    wrong = R.RunSpec.from_resolved({**cfg, "data": {**cfg["data"], "view_id": "b" * 64}})
    with pytest.raises(R.RunError, match="CF-34"):
        R.shard_identity(host, wrong)


# ── a K-bucketed step's FLOPs are counted at each batch's own K ──────────────────────────────────

def test_the_flop_count_at_a_bucket_is_the_count_of_a_model_with_that_k():
    from scmd.model.scmd import PILOT_V5E
    from scmd.train.run import flops_per_example

    for k in (16, 32, 64, 128):
        assert flops_per_example(PILOT_V5E, k=k).total == flops_per_example(
            replace(PILOT_V5E, k_max=k)).total
    assert flops_per_example(PILOT_V5E).total == flops_per_example(PILOT_V5E, k=128).total


def test_the_v5e_source_reports_each_batchs_k_and_forgets_it_when_drained(view):
    src = _source(view)
    small = [i for i in src.universe if src.final_k(0, i) == 16][:3]
    large = [i for i in src.universe if src.final_k(0, i) == 32][:5]
    src(small)
    src(large)
    assert src.drain_shapes() == [(16, 3), (32, 5)]
    assert src.drain_shapes() == []


def _step_runner(shapes, flops_cfg):
    from types import SimpleNamespace

    from scmd.train import run as R

    spec = SimpleNamespace(peak_flops=100e12)
    src = SimpleNamespace(drain_shapes=lambda: list(shapes))
    trainer = SimpleNamespace(cfg=SimpleNamespace(tokens_per_example=flops_cfg.mem_len + flops_cfg.ly))
    return R.Runner(spec=spec, host=None, store=None, handle=None, trainer=trainer, source=src,
                    paths=None, flops=R.flops_per_example(flops_cfg), device="cpu",
                    flops_cfg=flops_cfg)


def _outcome(n, step_ms):
    from scmd.train.loop import StepOutcome

    return StepOutcome(step=1, epoch=0, loss=1.0, loss_by_t=(None,) * 10, grad_norm_preclip=1.0,
                       grad_norm_postclip=1.0, lr=1e-4, n_examples=n, n_masked=1, denom=1.0,
                       micro_batches=1, step_ms=step_ms, clipped=False)


def test_a_bucketed_steps_mfu_is_counted_at_its_own_k_and_a_dense_count_would_raise():
    """A K = 16 step of the v5e pilot counted at k_max = 128 is a 5.3x overcount: at an honest
    MFU of 0.2 the dense count reports 1.06 and `metrics.mfu` raises (`MfuAboveOne`)."""
    from scmd.model.scmd import PILOT_V5E
    from scmd.train import metrics as M
    from scmd.train.run import flops_per_example

    n = 64
    true = flops_per_example(PILOT_V5E, k=16).total * n
    step_ms = true / (0.2 * 100e12) * 1e3                      # an honest MFU of 0.2
    row = _step_runner([(16, 32), (16, 32)], PILOT_V5E).step_row(_outcome(n, step_ms))
    assert row.mfu == pytest.approx(0.2)
    assert row.tokens == n * (PILOT_V5E.lt + 16 * PILOT_V5E.lp + PILOT_V5E.ly)
    with pytest.raises(M.MfuAboveOne):
        _step_runner([], PILOT_V5E).step_row(_outcome(n, step_ms))


def test_a_mixed_tail_step_is_the_example_weighted_mean_and_no_shapes_is_the_old_count():
    from scmd.model.scmd import PILOT_V5E
    from scmd.train.run import flops_per_example

    f16, f64 = (flops_per_example(PILOT_V5E, k=k).total for k in (16, 64))
    row = _step_runner([(16, 8), (64, 24)], PILOT_V5E).step_row(_outcome(32, 1e5))
    assert row.mfu == pytest.approx((8 * f16 + 24 * f64) / (1e2 * 100e12))
    dense = _step_runner([], PILOT_V5E).step_row(_outcome(32, 1e5))
    assert dense.mfu == pytest.approx(flops_per_example(PILOT_V5E).total * 32 / (1e2 * 100e12))
    assert dense.tokens == 32 * (PILOT_V5E.mem_len + PILOT_V5E.ly)


def test_a_v5e_step_is_priced_at_its_real_encoder_tokens_and_its_decoder_canvas():
    """`s43f-none-s1` died at step 3 on `MfuAboveOne` (1.02 on a 5080, priced at the caps), and
    `s43f-top100-s2` at 1.008 on node1's 4090 priced at its canvas: masked encoder keys are skipped
    and packed slot rows are mostly padding. Real tokens are the count; the caps' count raises."""
    from scmd.model.scmd import PILOT_V5E
    from scmd.train import metrics as M
    from scmd.train import run as R

    ex = [(200, 3000, 3000 * 60, 50)] * 32                   # 50 slots of 60 real tokens each
    n = 64
    one = R.real_flops_per_example(PILOT_V5E, t=200, s1=3000, s2=180000, k=50, ly=128)
    # exactly flops_per_example at lt = t, K = 50, Lp = 60, Ly = 128
    from types import SimpleNamespace
    g = SimpleNamespace(d=PILOT_V5E.d, lt=200, ly=128, lp=60, k_max=128, n_enc=PILOT_V5E.n_enc,
                        n_dec=PILOT_V5E.n_dec, vocab_size=PILOT_V5E.vocab_size,
                        n_core=getattr(PILOT_V5E, "n_core", 0))
    assert one.total == pytest.approx(R.flops_per_example(g, k=50).total)
    step_ms = one.total * n / (0.5 * 100e12) * 1e3           # an honest MFU of 0.5
    runner = _step_runner([(64, 32), (64, 32)], PILOT_V5E)
    runner.source.drain_canvases = lambda: [(128, ex), (128, ex)]
    row = runner.step_row(_outcome(n, step_ms))
    assert row.mfu == pytest.approx(0.5)
    assert row.tokens == n * (200 + 3000 + 128)
    with pytest.raises(M.MfuAboveOne):                        # the caps' count, as before the fix
        _step_runner([(64, 32), (64, 32)], PILOT_V5E).step_row(_outcome(n, step_ms))


def test_the_v5e_source_reports_real_lengths_per_example_and_forgets_them_when_drained(view):
    src = _source(view)
    rows = list(src.universe[:6])
    b = src(rows)
    [(ly, ex)] = src.drain_canvases()
    assert src.drain_canvases() == []
    assert ly == int(b["proof"].shape[1]) and len(ex) == len(rows)
    tm, pl = b["target_mask"].cpu(), b["premise_len"].cpu()
    for i, (t, s1, s2, kr) in enumerate(ex):
        assert t == int(tm[i].sum()) and s1 == int(pl[i].sum())
        assert s2 == int((pl[i] ** 2).sum()) and kr == int((pl[i] > 0).sum())
        assert 0 < t <= tm.shape[1] and kr <= pl.shape[1]


# ── the corpus v5e geometry (review 2026-10-05 §5–§8): length buckets, own lengths ──────────────

T_PACK = replace(T_NONE, slot_pack=True, pool_own=True)


def _pack_source(view, monkeypatch, **kw):
    monkeypatch.setitem(TIERS, "t_v5e_pack", T_PACK)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e_pack", "none")
    return _source(view, model_tier="t_v5e_pack", **kw)


def test_length_buckets_trim_only_padding_and_keep_room_for_eos(view, monkeypatch):
    src = _pack_source(view, monkeypatch, len_bucket=True)
    full = _pack_source(view, monkeypatch, len_bucket=False)
    rows = list(src.universe[:8])
    asm = [src.assemble(r) for r in rows]
    a, b = src.collate(asm), full.collate(asm)
    for key, mask in (("target", "target_mask"), ("proof", "proof_mask")):
        width = a[key].shape[1]
        assert width <= b[key].shape[1] and width & (width - 1) == 0 or width == b[key].shape[1]
        real = b[mask].sum(axis=1)
        assert width >= real.max(), f"{key}: a real token was cut"
        assert np.array_equal(a[key], b[key][:, :width]), f"{key}: only padding may be dropped"
        assert not b[mask][:, width:].any()
    ly = a["proof"].shape[1]
    assert ly == T_PACK.ly or ly > int(b["proof_mask"].sum(axis=1).max()), "room for <eos>"
    lp = a["premise"].shape[2]
    assert lp >= int(b["premise_len"].max()) and np.array_equal(a["premise"], b["premise"][:, :, :lp])


def test_a_sampling_batch_keeps_the_full_proof_canvas(view, monkeypatch):
    """A sampler reads its canvas off `batch["proof"]`; sized from the gold proof it would carry the
    answer's length. So a sampling batch keeps `Ly` whatever the gold proof's length."""
    src = _pack_source(view, monkeypatch, len_bucket=True)
    asm = [src.assemble(r) for r in list(src.universe[:4])]
    assert src.collate(asm, sampling=True)["proof"].shape[1] == T_PACK.ly
    assert src.collate(asm)["proof"].shape[1] <= T_PACK.ly


def test_a_pool_own_batch_carries_each_slots_own_length_from_the_segment_table(view, monkeypatch):
    src = _pack_source(view, monkeypatch)
    rows = list(src.universe[:8])
    b = src(rows)
    assert "premise_own_len" in b
    own, plen, real = b["premise_own_len"], b["premise_len"], b["premise_mask"]
    assert bool((own[~real] == 0).all()) and bool((own[real] >= 1).all())
    assert bool((own <= plen).all())
    for i, r in enumerate(rows):
        a = src.assemble(r)
        for j, c in enumerate(a.slot_consts):
            assert int(own[i, j]) == min(src.own_len(c), int(plen[i, j]))


def test_the_packed_tier_trains_on_bucketed_view_batches(view, monkeypatch):
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import Scmd

    src = _pack_source(view, monkeypatch, len_bucket=True)
    torch.manual_seed(0)
    model = Scmd(T_PACK)
    out = MdlmObjective(p_tac=0.0, seed=0, eos_terminator=True)(model, src(list(src.universe[:8])))
    assert math.isfinite(float(out.loss_sum)) and out.ptr_gold_n and out.ptr_gold_n > 0


def test_build_runner_trains_the_packed_tier_on_bucketed_batches_and_the_loss_falls(runbox,
                                                                                   monkeypatch):
    """The ruled geometry end to end at unit size: packed slots, own-statement pooling, length
    buckets and an explicit <eos> through a real `build_runner` — the loss falls and every step
    scores gold pointers."""
    from scmd.train import metrics as M

    cfg, R, n = runbox
    monkeypatch.setitem(TIERS, "t_v5e_pack", T_PACK)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e_pack", "none")
    spec = _run_spec(n, k_bucket=True, len_bucket=True)
    spec = replace(spec, model_tier="t_v5e_pack", eos_terminator=True, pad_weight=0.1)
    store = M.MetricStore.for_host(cfg)
    try:
        runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False)
        assert runner.source.len_bucket and runner.source.cfg.slot_pack
        losses, gold = [], []
        for _ in range(spec.total_steps):
            out = runner.trainer.run_step()
            losses.append(out.loss)
            gold.append(out.ptr_frac_gold)
        assert all(math.isfinite(x) for x in losses)
        assert min(gold) > 0.0
        k = len(losses) // 3
        assert np.mean(losses[-k:]) < np.mean(losses[:k]), losses
        assert runner.source.stats["own_len_without_segments"] > 0   # the hand view has no segs
    finally:
        store.close()


# ── V6 [curriculum]: a three-family toy curriculum over the view's modules (M0 / M1 / M2) ────────

#: The toy view's three modules as three v6 families: `i % 3` -> init / mathlib / flt.
TOY_FAMILIES = {"M0": "init", "M1": "mathlib", "M2": "flt"}


def _cur_table(advance: str = "schedule", total_steps: int = 12) -> dict:
    """Three phases, cumulative: init -> +mathlib -> +flt. Schedule: boundaries at 4 and 8 of 12.
    Heldout: floors 3 / 7, caps 6 / 11, patience 2 — a constant metric fires at 5 and 9."""
    if advance == "schedule":
        phases = [{"name": "init", "add": ["init"]},
                  {"name": "plus_mathlib", "add": ["mathlib"], "start_frac": 1 / 3},
                  {"name": "plus_flt", "add": ["flt"], "start_frac": 2 / 3}]
        return {"enabled": True, "total_steps": total_steps, "families": TOY_FAMILIES,
                "phases": phases}
    phases = [{"name": "init", "add": ["init"]},
              {"name": "plus_mathlib", "add": ["mathlib"], "floor_frac": 0.25, "cap_frac": 0.5},
              {"name": "plus_flt", "add": ["flt"], "floor_frac": 0.6, "cap_frac": 0.9}]
    return {"enabled": True, "total_steps": total_steps, "families": TOY_FAMILIES,
            "advance": "heldout", "patience": 2, "min_delta": 0.05, "phases": phases}


def _cur_spec(n: int, table: dict, *, eval_on: bool = False, model_tier: str = "t_v5e", **data):
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg["run"].update(model_tier=model_tier, device="cpu", epochs=3)
    cfg["data"].update({"shard": "v5e_test", "view_id": VID, "n_examples": n,
                        "split": "file,novel_premises", **data})
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2, peak_lr=3e-3)
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": 4}
    if eval_on:
        cfg["eval"] = {"enabled": True, "every_steps": 1, "limit": 0, "draws": 1,
                       "micro_batch": 4, "at_step_zero": False}
    cfg["curriculum"] = table
    return R.RunSpec.from_resolved(cfg)


def _want_phases(universe) -> list[list[int]]:
    u = set(universe)
    return [sorted(i for i in u if i % 3 == 0), sorted(i for i in u if i % 3 in (0, 1)), sorted(u)]


def _payloads(store, run_id: str, kind: str) -> list[dict]:
    return [json.loads(e["payload_json"]) for e in store.events(run_id, kind=kind)]


class _StubEval:
    """Stands in for `scmd.eval.inloop.InLoopEval`: WP-C's per-slice `heldout_content_loss/<slice>`
    rows, which nothing in this tree produces yet. The REAL `Runner._maybe_eval` hook, the real
    `Trigger` and the real checkpoint path are what the test exercises; only the numbers are
    synthetic (a constant, so the trigger fires at floor + patience)."""

    def __init__(self) -> None:
        self.steps: list[int] = []

    def score(self, model, *, step, ema=None):
        self.steps.append(int(step))
        return {"estimator": "stub", "design_sha": "d" * 64, "wall_s": 0.0,
                "populations": {"union": {"loss": 1.0}}}

    def rows(self, scored):
        return [("heldout_content_loss/init", 1.0, 8), ("heldout_content_loss/mathlib", 1.0, 8),
                ("heldout_loss", 1.0, 16)]

    def as_dict(self):
        return {"enabled": True, "stub": True}


def test_a_schedule_curriculum_phases_the_toy_view_by_module_through_build_runner(runbox):
    """The whole path at unit size: `[curriculum]` -> `PhasedIndexStream` over the view's modules
    -> the phase rows priced into the TrainConfig -> the `start` event -> a `curriculum_phase`
    event at each switch -> a runner-level resume across the second boundary that is bitwise."""
    from scmd.train import ckpt as C
    from scmd.train import metrics as M
    from scmd.train.loop import PhasedIndexStream

    cfg, R, n = runbox
    spec = _cur_spec(n, _cur_table())
    assert spec.total_steps == 12 and spec.curriculum_spec.schedule_boundaries() == (4, 8)
    assert spec.ckpt_interval == 4
    store = M.MetricStore.for_host(cfg)
    try:
        a = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="cur-a")
        st = a.trainer.stream
        assert isinstance(st, PhasedIndexStream) and st.mode == "schedule"
        assert st.boundaries == (4, 8) and st.trigger is None
        want = _want_phases(a.source.universe)
        assert [list(p) for p in st.phase_universes] == want
        assert 0 < len(want[0]) < len(want[1]) < len(want[2]) == n
        assert a.source.n_examples == n, "the distractor pool and n_examples stay the full universe"
        r = a.trainer.cfg.resolved()
        assert r["curriculum"]["phase_rows"] == [len(p) for p in want]
        assert r["curriculum"]["advance"] == "schedule" and r["total_steps_override"] == 12
        assert r["derived"]["total_steps"] == 12
        start = _payloads(store, "cur-a", "start")[0]["curriculum"]
        assert start["enabled"] and start["phase_rows"] == [len(p) for p in want]
        assert start["boundaries"] == [4, 8] and start["phases"] == ["init", "plus_mathlib", "plus_flt"]
        assert start["phase_rows_sha"] == r["curriculum"]["phase_rows_sha"]

        a.fit(12)
        switches = _payloads(store, "cur-a", "curriculum_phase")
        assert [(e["step"], e["phase_from"], e["phase_to"]) for e in switches] == [(5, 0, 1), (9, 1, 2)]
        assert switches[0]["n_examples"] == len(want[1]) and switches[1]["n_examples"] == len(want[2])
        assert st.phase == 2
        stem8 = C.stem_for(a.paths.ckpt, 8)
        meta8 = C.load(stem8).meta
        assert meta8.curriculum == {"mode": "schedule", "phase": 1, "boundaries": [4, 8], "trigger": None}
        assert meta8.data_position.phase == 1

        # Resume from the step-8 checkpoint in a fresh runner (fresh model, fresh stream, fresh
        # source) and run the last 4 steps: the second switch is re-derived, and the weights match.
        b = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="cur-b")
        b.trainer.resume(stem8)
        b.handle.resume(8)
        assert b.trainer.stream.phase == 1 and b.trainer.step == 8
        b.fit(4)
        assert b.trainer.state_summary() == a.trainer.state_summary()
        for x, y in zip(b.trainer.model.parameters(), a.trainer.model.parameters()):
            assert torch.equal(x, y)
        assert [e["step"] for e in _payloads(store, "cur-b", "curriculum_phase")] == [9]
    finally:
        store.close()


def test_a_heldout_curriculum_advances_on_the_eval_rows_through_the_runner_hook(runbox):
    """Heldout mode end to end with a stubbed EVALUATOR (not a stubbed trigger): the real
    `_maybe_eval` feeds the real `Trigger`, the decision is an event and is in the next
    checkpoint, a resume restores it rather than re-deciding, and the cap stands in for every
    boundary not yet decided."""
    from scmd.train import ckpt as C
    from scmd.train import metrics as M
    from scmd.train.loop import PhasedIndexStream

    cfg, R, n = runbox
    spec = _cur_spec(n, _cur_table("heldout"), eval_on=True, model_tier="t_v5e_core")
    assert spec.curriculum_spec.floor_steps() == (0, 3, 7)
    assert spec.curriculum_spec.cap_steps() == (0, 6, 11)
    store = M.MetricStore.for_host(cfg)
    try:
        a = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="held-a")
        st = a.trainer.stream
        assert isinstance(st, PhasedIndexStream) and st.mode == "heldout"
        assert st.boundaries == (6, 11), "nothing decided: every boundary stands at its cap"
        assert a.evaluator is not None, "[eval] built the real evaluator; the stub replaces it"
        a.evaluator = _StubEval()
        a.fit(12)
        adv = _payloads(store, "held-a", "curriculum_advance")
        assert [(e["step"], e["boundary"], e["reason"]) for e in adv] == [(5, 5, "trigger"), (9, 9, "trigger")]
        assert adv[0]["metric"] == "heldout_content_loss/init" and adv[0]["boundaries"] == [5, 11]
        assert adv[1]["metric"] == "heldout_content_loss/mathlib" and adv[1]["boundaries"] == [5, 9]
        assert [(e["step"], e["phase_to"]) for e in _payloads(store, "held-a", "curriculum_phase")] == [(6, 1), (10, 2)]
        assert not _payloads(store, "held-a", "curriculum_metric_missing")
        assert st.boundaries == (5, 9) and st.phase == 2
        # Each checkpoint carries the plan as it stood: caps at 4, the first decision at 8, both at 12.
        plans = [C.load(C.stem_for(a.paths.ckpt, s)).meta.curriculum for s in (4, 8, 12)]
        assert [p["boundaries"] for p in plans] == [[6, 11], [5, 11], [5, 9]]
        assert [p["phase"] for p in plans] == [0, 1, 2]
        assert plans[1]["trigger"]["decided"] == [{"phase": 1, "boundary": 5, "reason": "trigger",
                                                   "metric": "heldout_content_loss/init",
                                                   "value": 1.0, "best": 1.0}]

        b = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="held-b")
        b.trainer.resume(C.stem_for(a.paths.ckpt, 8))
        b.handle.resume(8)
        assert b.trainer.stream.trigger.boundaries() == (5, 11), "restored, not re-decided"
        b.evaluator = _StubEval()
        b.fit(4)
        assert b.trainer.stream.boundaries == (5, 9)
        assert b.trainer.state_summary() == a.trainer.state_summary()
        for x, y in zip(b.trainer.model.parameters(), a.trainer.model.parameters()):
            assert torch.equal(x, y)
    finally:
        store.close()


class _Dying(_StubEval):
    def score(self, model, *, step, ema=None):
        raise RuntimeError("the evaluator died")


class _NanAtSecondRead(_StubEval):
    """V09-02's shape: one slice row of the SECOND read is NaN (e.g. a ~59-row slice under bf16)."""

    def rows(self, scored):
        rows = super().rows(scored)
        if len(self.steps) == 2:
            rows[1] = ("heldout_content_loss/mathlib", float("nan"), 8)
        return rows


class _Blind(_StubEval):
    def rows(self, scored):
        return [("heldout_loss", 1.0, 16)]          # WP-C's slice rows are not there


def test_a_failed_eval_stops_a_heldout_curriculum_run_and_the_store_says_why(runbox):
    """R22 / WP-M V09-01 option O2 (2026-10-25): in a run whose `[curriculum].advance` is
    "heldout" the in-loop eval is an INPUT to the data plan, so a read that raises — or that
    carries a non-finite row (V09-02, the same failure for this purpose) — ends the run with
    `HeldoutEvalFailed`, after an `eval_failed` event naming it. The rule this replaces dropped
    the evaluator and let every remaining boundary fall on its cap, silently, and a resume revived
    the evaluator mid-run: a mixed arm. Stopping before the step's checkpoint means no checkpoint
    ever carries a trigger state past a read it missed."""
    from scmd.train import metrics as M

    cfg, R, n = runbox
    spec = _cur_spec(n, _cur_table("heldout"), eval_on=True, model_tier="t_v5e_core")
    store = M.MetricStore.for_host(cfg)
    try:
        r = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="dead")
        r.evaluator = _Dying()
        with pytest.raises(R.HeldoutEvalFailed, match=r"step 1 .*advance = 'heldout'"):
            with r.handle:                          # what `cmd_run` wraps `fit` in
                r.fit(12)
        assert issubclass(R.HeldoutEvalFailed, R.RunError), "main() prints it and exits 2"
        assert r.trainer.step == 1, "the first read (every_steps 1) stopped the run"
        failed = _payloads(store, "dead", "eval_failed")
        assert len(failed) == 1 and failed[0]["step"] == 1 and failed[0]["stops_run"] is True
        assert "the evaluator died" in failed[0]["error"]
        assert _payloads(store, "dead", "exception")[0]["type"] == "HeldoutEvalFailed"
        assert not _payloads(store, "dead", "curriculum_phase")
        assert not _payloads(store, "dead", "curriculum_advance")

        r2 = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="nan")
        r2.evaluator = _NanAtSecondRead()
        with pytest.raises(R.HeldoutEvalFailed, match=r"non-finite.*heldout_content_loss/mathlib"):
            r2.fit(12)
        assert r2.trainer.step == 2
        failed = _payloads(store, "nan", "eval_failed")
        assert len(failed) == 1 and failed[0]["step"] == 2 and failed[0]["stops_run"] is True
        assert failed[0]["nonfinite"] == ["heldout_content_loss/mathlib"]
        # The rows are validated BEFORE any is written: the failed read leaves no partial read in
        # the append-only store (V09-02), and the good first read is untouched.
        at = {e.step for e in store.eval_points("nan")}
        assert at == {1}, at
        assert len(_payloads(store, "nan", "heldout_eval")) == 1
    finally:
        store.close()


def test_without_a_heldout_curriculum_a_failed_eval_is_still_only_a_diagnostic(runbox):
    """The inert half of R22's V09-01 rule: a run whose data plan does not read the eval (here a
    SCHEDULE curriculum with the eval on, as A1/A0 would be with a curriculum) keeps today's
    behaviour — the failure is an `eval_failed` event, the evaluator is dropped, and the run trains
    to its end with its phases on the schedule. A NaN row is the same today-path."""
    from scmd.train import metrics as M

    cfg, R, n = runbox
    spec = _cur_spec(n, _cur_table("schedule"), eval_on=True, model_tier="t_v5e_core")
    store = M.MetricStore.for_host(cfg)
    try:
        for run_id, stub in (("dead-s", _Dying()), ("nan-s", _NanAtSecondRead())):
            r = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id=run_id)
            r.evaluator = stub
            assert r.fit(12) == 12
            assert r.evaluator is None
            failed = _payloads(store, run_id, "eval_failed")
            assert len(failed) == 1 and failed[0]["stops_run"] is False
            assert [(e["step"], e["phase_to"]) for e in _payloads(store, run_id, "curriculum_phase")] == [(5, 1), (9, 2)]
    finally:
        store.close()


def test_a_blind_evaluator_leaves_the_cap_to_advance_the_phases(runbox):
    """A read that SUCCEEDS but carries no slice row is not a failure: the observer runs, finds no
    watched row, says so once (`curriculum_metric_missing`), and at each cap writes the forced
    decision down as "cap" rather than leaving the meta implicit."""
    from scmd.train import metrics as M

    cfg, R, n = runbox
    spec = _cur_spec(n, _cur_table("heldout"), eval_on=True, model_tier="t_v5e_core")
    store = M.MetricStore.for_host(cfg)
    try:
        r = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="blind")
        r.evaluator = _Blind()
        r.fit(12)
        assert [(e["step"], e["phase_to"]) for e in _payloads(store, "blind", "curriculum_phase")] == [(7, 1), (12, 2)]
        assert r.trainer.stream.boundaries == (6, 11)
        assert not _payloads(store, "blind", "eval_failed")
        missing = _payloads(store, "blind", "curriculum_metric_missing")
        assert len(missing) == 1 and missing[0]["metric"] == "heldout_content_loss/init"
        assert [(e["step"], e["boundary"], e["reason"]) for e in _payloads(store, "blind", "curriculum_advance")] == \
            [(6, 6, "cap"), (11, 11, "cap")]
    finally:
        store.close()


def test_a_curriculum_over_a_view_with_an_unmapped_or_never_added_family_is_refused(runbox):
    from scmd.train import metrics as M

    cfg, R, n = runbox
    store = M.MetricStore.for_host(cfg)
    try:
        unmapped = _cur_table()
        unmapped["families"] = {"M0": "init", "M1": "mathlib"}           # M2 under no family
        with pytest.raises(R.RunError, match="root 'M2' is mapped to no family"):
            R.build_runner(_cur_spec(n, unmapped), cfg, store=store, take_lease=False, supervise=False)
        never = _cur_table()
        never["phases"] = never["phases"][:2]                            # flt never added
        with pytest.raises(R.RunError, match=r"families \['flt'\] that no phase adds"):
            R.build_runner(_cur_spec(n, never), cfg, store=store, take_lease=False, supervise=False)
    finally:
        store.close()


def test_without_a_curriculum_table_build_runner_builds_the_plain_stream(runbox):
    """The inert half: no `[curriculum]` -> `IndexStream`, the same class, universe and digest as
    before this table existed, and no curriculum key in the TrainConfig or the start event."""
    from scmd.train import metrics as M
    from scmd.train.loop import IndexStream, PhasedIndexStream

    cfg, R, n = runbox
    spec = _run_spec(n, k_bucket=False)             # unbucketed, so the digest is the bare one
    assert not spec.curriculum_spec.enabled and spec.total_steps == spec.steps_per_epoch * spec.epochs
    store = M.MetricStore.for_host(cfg)
    try:
        r = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="plain")
        st = r.trainer.stream
        assert type(st) is IndexStream and not isinstance(st, PhasedIndexStream)
        assert st.index_sha256 == IndexStream(n, run_seed=spec.seed, epoch=0,
                                              universe=r.source.universe).index_sha256
        assert "curriculum" not in r.trainer.cfg.resolved()
        assert _payloads(store, "plain", "start")[0]["curriculum"] == {"enabled": False}
        assert st.position().phase is None
    finally:
        store.close()


# ── V6 `data.train_families` (WP-G, X-080): A1 as ONE knob on A0's view ─────────────────────────

#: The v6 stand-in's module of row `i` is `V6_MODULES[i % 5]`: mathlib, flt, ns_euler, init, std.
A1_FAMILIES = ["mathlib", "init", "std"]


def _fam_spec(n: int, fams, *, every_steps: int = 2, at_step_zero: bool = False, **data):
    """The v6 stand-in run, with or without the family filter: everything else equal, the
    schedule declared (`schedule_total_steps`, which the filter requires) and the in-loop eval on
    (at a cadence that never fires here: its DESIGN is what must be A0's)."""
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg["run"].update(model_tier="t_v5e_core", device="cpu", epochs=3)
    cfg["data"].update({"shard": "v5e_test", "view_id": VID, "n_examples": n, "split": V6_SPLIT,
                        **data})
    if fams is not None:
        cfg["data"]["train_families"] = list(fams)
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2, peak_lr=3e-3)
    cfg["optim"]["schedule_total_steps"] = 15
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": every_steps}
    cfg["eval"] = {"enabled": True, "every_steps": 1000, "limit": 0, "draws": 1, "micro_batch": 4,
                   "at_step_zero": at_step_zero}
    return R.RunSpec.from_resolved(cfg)


def test_at_step_zero_scores_the_initialised_model_and_moves_nothing_else(runbox_v6):
    """`[eval].at_step_zero` fires: a fresh run writes its held-out rows at step 0, before any step
    (WP-L found `_maybe_eval` ran only after a step, so no run ever had them). Its loss rows equal
    the same run's without the read, step for step: scoring draws nothing from the training
    generators. A second `fit` from a later step does not read step 0 again."""
    from scmd.train import metrics as M

    cfg, R, n = runbox_v6
    store = M.MetricStore.for_host(cfg)
    try:
        rz = R.build_runner(_fam_spec(n, None, at_step_zero=True), cfg, store=store,
                            take_lease=False, supervise=False, run_id="z1")
        r0 = R.build_runner(_fam_spec(n, None), cfg, store=store, take_lease=False,
                            supervise=False, run_id="z0")
        assert rz.fit(2) == 2 and r0.fit(2) == 2
        assert rz.fit(1) == 3
        steps_z = sorted({p.step for p in store.eval_points("z1")})
        assert steps_z == [0], steps_z
        assert store.eval_points("z0") == []
        names = {p.key.name for p in store.eval_points("z1")}
        assert any(nm.startswith("heldout_content_loss/") for nm in names), sorted(names)
        lz = [r.loss for r in store.step_rows("z1")][:2]
        l0 = [r.loss for r in store.step_rows("z0")]
        assert lz == l0 and len(l0) == 2
        assert [e for e in store.events("z1", kind="heldout_eval")]
    finally:
        store.close()


def test_the_real_view_s_bucketed_epochs_are_the_serial_ones_through_the_pool(runbox_v6, monkeypatch):
    """`build_runner` keys the stream through `EpochBuckets`; forced into a 2-worker fork pool on the
    real (stand-in) view, every epoch's order and digest equal the serial `final_k` stream's."""
    from scmd.train import metrics as M
    from scmd.train.buckets import ENV, EpochBuckets

    monkeypatch.setenv(ENV, "2")
    cfg, R, n = runbox_v6
    spec = _fam_spec(n, None)
    store = M.MetricStore.for_host(cfg)
    try:
        r = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="bk")
        st = r.trainer.stream
        assert isinstance(st.bucket_of, EpochBuckets)
        ref = IndexStream_like(st, r.source.final_k)
        for e in range(3):
            st.set_epoch(e)
            ref.set_epoch(e)
            assert st._index == ref._index and st.index_sha256 == ref.index_sha256, e
        assert st.bucket_of.n_parallel_epochs + st.bucket_of.n_prefetched_hits >= 3
        st.bucket_of.close()
    finally:
        store.close()


def IndexStream_like(st, fn):
    from scmd.train.loop import IndexStream
    return IndexStream(st.n_examples, run_seed=st.run_seed, universe=list(st.universe),
                       bucket_of=fn, micro_batch=st.micro_batch)


def _kept(universe, fams=A1_FAMILIES) -> list[int]:
    fam = ("mathlib", "flt", "ns_euler", "init", "std")
    return sorted(i for i in universe if fam[i % 5] in fams)


def test_a_family_filter_restricts_the_stream_and_nothing_else(runbox_v6):
    """X-080's one-knob claim, through `build_runner`: the stream iterates the kept rows (its
    epoch is a pass over them, its digest covers them), while the source's universe — the
    distractor pool — n_examples, the in-loop eval design and the step counts are A0's, and the
    assembly of a given (epoch, row) is BIT-IDENTICAL with and without the key."""
    from scmd.train import metrics as M
    from scmd.train.curriculum import family_rows_sha
    from scmd.train.loop import IndexStream

    cfg, R, n = runbox_v6
    a1, a0 = _fam_spec(n, A1_FAMILIES), _fam_spec(n, None)
    assert (a1.total_steps, a1.steps_per_epoch, a1.schedule_steps) == \
        (a0.total_steps, a0.steps_per_epoch, a0.schedule_steps)
    store = M.MetricStore.for_host(cfg)
    try:
        ra = R.build_runner(a1, cfg, store=store, take_lease=False, supervise=False, run_id="a1")
        r0 = R.build_runner(a0, cfg, store=store, take_lease=False, supervise=False, run_id="a0")
        kept = _kept(ra.source.universe)
        assert 0 < len(kept) < n and kept == _kept(r0.source.universe)
        st = ra.trainer.stream
        assert type(st) is IndexStream and list(st.universe) == kept and st.n_examples == len(kept)
        assert st.index_sha256 == IndexStream(len(kept), run_seed=a1.seed, epoch=0, universe=kept,
                                              bucket_of=ra.source.final_k,
                                              micro_batch=a1.micro_batch).index_sha256
        assert st.index_sha256 != r0.trainer.stream.index_sha256
        # the source is A0's: universe (= distractor pool), n_examples, eval design
        assert ra.source.universe == r0.source.universe and ra.source.n_examples == n
        assert _eval_identity(ra.evaluator) == _eval_identity(r0.evaluator)
        # the record: the TrainConfig and the start event name the filter and the kept rows
        rec = ra.trainer.cfg.resolved()["train_families"]
        assert rec == {"families": A1_FAMILIES, "n_rows": len(kept),
                       "rows_sha": family_rows_sha(A1_FAMILIES, kept)}
        assert "train_families" not in r0.trainer.cfg.resolved()
        assert ra.trainer.cfg.resolved()["derived"] == r0.trainer.cfg.resolved()["derived"]
        start = _payloads(store, "a1", "start")[0]["train_families"]
        assert start == {"enabled": True, "families": A1_FAMILIES, "n_rows": len(kept),
                         "rows_sha": rec["rows_sha"], "n_universe": n}
        assert _payloads(store, "a0", "start")[0]["train_families"] == {"enabled": False}
        # the assembly of (epoch, row) does not know the filter exists
        for e in (0, 1, 4):
            ra.source.set_epoch(e)
            r0.source.set_epoch(e)
            for rows in (tuple(kept[:4]), tuple(kept[-3:])):
                ba, b0 = ra.source(list(rows)), r0.source(list(rows))
                assert set(ba) == set(b0) and sum(isinstance(v, torch.Tensor) for v in ba.values()) >= 5
                for k in ba:
                    if isinstance(ba[k], torch.Tensor):
                        assert torch.equal(ba[k], b0[k]), (e, rows, k)
                assert [ra.source.final_k(e, r) for r in rows] == [r0.source.final_k(e, r) for r in rows]
        ra._drain_shapes()
        r0._drain_shapes()
    finally:
        store.close()


def test_a_family_filtered_run_resumes_bitwise_and_refuses_another_filter(runbox_v6):
    """Straight 6 steps against 4 + checkpoint + a FRESH runner + 2 (the resume lands inside the
    stream's second pass over the kept rows); and a checkpoint of the filtered run is refused by
    a config without the filter (`ConfigDrift`), so the knob cannot be dropped mid-run."""
    from scmd.train import ckpt as C
    from scmd.train import metrics as M

    cfg, R, n = runbox_v6
    spec = _fam_spec(n, A1_FAMILIES)
    store = M.MetricStore.for_host(cfg)
    try:
        a = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="fa")
        per_pass = -(-len(a.trainer.stream.universe) // spec.effective_batch)
        assert per_pass < 4 < 6, "the resume point is inside the second pass"
        a.fit(6)
        assert a.trainer.stream.epoch == 1
        stem4 = C.stem_for(a.paths.ckpt, 4)
        assert C.load(stem4).meta.data_position.epoch == 1
        b = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="fb")
        b.trainer.resume(stem4)
        b.handle.resume(4)
        b.fit(2)
        assert b.trainer.state_summary() == a.trainer.state_summary()
        for x, y in zip(b.trainer.model.parameters(), a.trainer.model.parameters()):
            assert torch.equal(x, y)
        c = R.build_runner(_fam_spec(n, None), cfg, store=store, take_lease=False, supervise=False,
                           run_id="fc")
        with pytest.raises(C.ConfigDrift, match="train_families"):
            c.trainer.resume(stem4)
        d = R.build_runner(_fam_spec(n, ["mathlib", "init"]), cfg, store=store, take_lease=False,
                           supervise=False, run_id="fd")
        with pytest.raises(C.ConfigDrift, match="train_families"):
            d.trainer.resume(stem4)
    finally:
        store.close()


def test_a_family_filter_over_an_unmapped_root_or_keeping_nothing_is_refused(runbox):
    """The toy view's roots (`M0`/`M1`/`M2`) are under no `module_root_v1` family: refused rather
    than silently filtered out. And a filter that keeps no row is refused by `family_rows`."""
    from scmd.train import metrics as M
    from scmd.train.curriculum import CurriculumError, family_rows

    cfg, R, n = runbox
    spec = _fam_spec(n, ["mathlib"], split="file,novel_premises")
    store = M.MetricStore.for_host(cfg)
    try:
        with pytest.raises(R.RunError, match="root 'M0' is mapped to no family"):
            R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False)
    finally:
        store.close()
    with pytest.raises(CurriculumError, match="keeps 0 of the 3"):
        family_rows(["flt"], ["Mathlib.A", "Init.B"], [0, 1, 0], None)
    assert family_rows(["init"], ["Mathlib.A", "Init.B"], [0, 1, 0, 1], [0, 1, 3]) == (1, 3)


def test_curriculum_families_and_subsample_refuse_a_source_without_modules():
    """WP-M X3-g04: `[curriculum]`, `data.train_families` and `data.train_subsample` read the view's
    per-row module (the first two) or const id (the third); a source that carries none — no shard, a
    shard with no module / modules, or no const — is refused by name, never run over the whole
    stream."""
    from types import SimpleNamespace as NS

    from scmd.train import run as R

    spec = NS(shard="v")
    no_shard, bare = NS(), NS(shard=NS())
    no_const = NS(shard=NS(modules=["Mathlib.A"], module=np.zeros(3, dtype=np.int64)))
    no_module = NS(shard=NS(const=np.arange(3)))
    for fn, needle, refused in (
            (R._phase_universes, r"\[curriculum\] needs a v5e/v6 view \(rows carry a module\)",
             (no_shard, bare, no_module)),
            (R._family_universe, r"data.train_families needs a v5e/v6 view \(rows carry a module\)",
             (no_shard, bare, no_module)),
            (R._subsample_universe, r"data.train_subsample needs a v5e/v6 view \(rows carry a const id\)",
             (no_shard, bare, no_const))):
        for src in refused:
            with pytest.raises(R.RunError, match=needle + r"; data.shard = 'v' loaded as SimpleNamespace"):
                fn(spec, src)


# ── V6 `data.train_subsample` (X-088, A1b; ruling R12): A0's population at A1's row count ───────────

def _sub_spec(n: int, sub, **kw):
    """`_fam_spec` without a family filter, with or without the subsample."""
    spec = _fam_spec(n, None, **kw)
    if sub is None:
        return spec
    from scmd.train import run as R
    cfg = dict(spec.resolved)
    cfg["data"] = {**cfg["data"], "train_subsample": dict(sub)}
    return R.RunSpec.from_resolved(cfg)


def test_a_subsample_restricts_the_stream_and_nothing_else(runbox_v6):
    """X-088's one-knob claim, through `build_runner` (the A1 test's shape): the stream iterates a
    seeded uniform subsample of n rows — keyed by const id, so the same seed keeps the same rows —
    while the source (universe = distractor pool, n_examples, eval design) and the step counts are
    A0's and the assembly of (epoch, row) is bit-identical; the record names the rule and the rows."""
    from scmd.train import metrics as M
    from scmd.train.curriculum import subsample_rows, subsample_rows_sha
    from scmd.train.loop import IndexStream

    cfg, R, n = runbox_v6
    k = 9
    a1b, a0 = _sub_spec(n, {"n": k, "seed": 7}), _sub_spec(n, None)
    assert (a1b.total_steps, a1b.steps_per_epoch, a1b.schedule_steps) == \
        (a0.total_steps, a0.steps_per_epoch, a0.schedule_steps)
    store = M.MetricStore.for_host(cfg)
    try:
        rb = R.build_runner(a1b, cfg, store=store, take_lease=False, supervise=False, run_id="b")
        r0 = R.build_runner(a0, cfg, store=store, take_lease=False, supervise=False, run_id="z")
        uni = list(r0.source.universe)
        kept = list(subsample_rows(k, 7, uni, rb.source.shard.const.tolist()))
        assert len(kept) == k < len(uni) and set(kept) <= set(uni)
        assert kept != list(subsample_rows(k, 8, uni, rb.source.shard.const.tolist())), "the seed moves it"
        st = rb.trainer.stream
        assert type(st) is IndexStream and list(st.universe) == kept and st.n_examples == k
        assert rb.source.universe == r0.source.universe and rb.source.n_examples == n
        assert _eval_identity(rb.evaluator) == _eval_identity(r0.evaluator)
        rec = rb.trainer.cfg.resolved()["train_subsample"]
        assert rec == {"n": k, "seed": 7, "n_rows": k, "rows_sha": subsample_rows_sha(k, 7, kept),
                       "n_universe": n}
        assert "train_subsample" not in r0.trainer.cfg.resolved()
        assert rb.trainer.cfg.resolved()["derived"] == r0.trainer.cfg.resolved()["derived"]
        start = _payloads(store, "b", "start")[0]
        assert start["train_subsample"] == {"enabled": True, "n": k, "seed": 7, "n_rows": k,
                                            "rows_sha": rec["rows_sha"], "n_universe": n}
        assert start["train_families"] == {"enabled": False}
        assert _payloads(store, "z", "start")[0]["train_subsample"] == {"enabled": False}
        for e in (0, 3):
            rb.source.set_epoch(e)
            r0.source.set_epoch(e)
            ba, b0 = rb.source(kept[:4]), r0.source(kept[:4])
            for key in ba:
                if isinstance(ba[key], torch.Tensor):
                    assert torch.equal(ba[key], b0[key]), (e, key)
        rb._drain_shapes()
        r0._drain_shapes()
    finally:
        store.close()


def test_a_subsampled_run_resumes_bitwise_and_refuses_another_subsample(runbox_v6):
    from scmd.train import ckpt as C
    from scmd.train import metrics as M

    cfg, R, n = runbox_v6
    spec = _sub_spec(n, {"n": 9, "seed": 7})
    store = M.MetricStore.for_host(cfg)
    try:
        a = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="sa")
        per_pass = -(-len(a.trainer.stream.universe) // spec.effective_batch)
        assert per_pass < 4 < 6, "the resume point is inside the second pass"
        a.fit(6)
        stem4 = C.stem_for(a.paths.ckpt, 4)
        b = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="sb")
        b.trainer.resume(stem4)
        b.handle.resume(4)
        b.fit(2)
        assert b.trainer.state_summary() == a.trainer.state_summary()
        for x, y in zip(b.trainer.model.parameters(), a.trainer.model.parameters()):
            assert torch.equal(x, y)
        for other, rid in ((None, "sc"), ({"n": 9, "seed": 8}, "sd"), ({"n": 10, "seed": 7}, "se")):
            c = R.build_runner(_sub_spec(n, other), cfg, store=store, take_lease=False, supervise=False,
                               run_id=rid)
            with pytest.raises(C.ConfigDrift, match="train_subsample"):
                c.trainer.resume(stem4)
        with pytest.raises(R.RunError, match="above the"):
            R.build_runner(_sub_spec(n, {"n": n + 1, "seed": 7}), cfg, store=store, take_lease=False,
                           supervise=False, run_id="sf")
    finally:
        store.close()


def _eval_identity(ev) -> dict:
    """An evaluator's description less its build wall-clock: `build_wall_s` is a timing, and two
    builds of the same evaluator round it differently on a loaded host (0.01 vs 0.0, 2026-10-23)."""
    d = dict(ev.as_dict())
    d.pop("build_wall_s", None)
    return d


# ── WPM-069 (WP-O): the launch checks the split's identity, not only its trainable count ─────────

def _splits_sha(root: Path) -> str:
    import hashlib

    return hashlib.sha256((root / "splits.json").read_bytes()).hexdigest()


def test_identity_refuses_a_view_whose_splits_moved_under_a_pinned_sha(view):
    """A same-count re-partition (one train row and one test row swap sides) keeps `n_examples` and
    `corpus_id`; only the pinned `data.splits_sha256` sees it."""
    n = _source(view).n_examples
    sha = _splits_sha(view / "v")
    ident = V.identity(_Host(view), _Spec(n_examples=n, splits_sha256=sha))
    assert ident["splits_sha"] == sha and ident["splits_sha_pinned"] is True
    sp = json.loads((view / "v" / "splits.json").read_text())
    side = sp["assignment_by_id"]
    tr = next(c for c, v in side.items() if all(x == "train" for x in v.values()))
    te = next(c for c, v in side.items() if v["file"] == "test" and v["novel_premises"] == "train")
    side[tr], side[te] = dict(side[te]), dict(side[tr])
    (view / "v" / "splits.json").write_text(json.dumps(sp))
    assert V.identity(_Host(view), _Spec(n_examples=n))["n_examples"] == n, "the count cannot see it"
    with pytest.raises(V.V5eError, match="splits_sha256"):
        V.identity(_Host(view), _Spec(n_examples=n, splits_sha256=sha))


def test_a_gate_run_on_the_v6_slices_refuses_an_unpinned_split_and_accepts_the_pinned_one(tmp_path):
    from scmd.common.schemas import V6_SLICES

    build_view(tmp_path / "v", stage="encode", v6_slices=True)
    u, _ = V.train_universe(tmp_path / "v", Shard2(tmp_path / "v"), V6_SLICES)
    n = len(u)
    with pytest.raises(V.V5eError, match="data.splits_sha256"):
        V.identity(_Host(tmp_path), _Spec(split=V6_SPLIT, n_examples=n), gate=True)
    ident = V.identity(_Host(tmp_path), _Spec(split=V6_SPLIT, n_examples=n), gate=False)
    assert ident["splits_sha_pinned"] is False and ident["splits_sha"] == _splits_sha(tmp_path / "v")
    ok = V.identity(_Host(tmp_path), _Spec(split=V6_SPLIT, n_examples=n,
                                           splits_sha256=_splits_sha(tmp_path / "v")), gate=True)
    assert ok["splits_sha_pinned"] is True


def test_a_held_row_never_trains_and_is_in_the_runs_held_out_complement(tmp_path):
    """Design A's `held` side (`doc/v6b-holdout-2026-10-24.md` §2): not in the train universe, in
    `heldout_rows` (the complement), and in no in-loop design."""
    from scmd.common.schemas import V6_SLICES

    root = build_view(tmp_path / "v", v6_slices=True)
    sp = json.loads((root / "splits.json").read_text())
    side = sp["assignment_by_id"]
    held = [c for c, v in side.items() if all(x == "train" for x in v.values())][:3]
    for c in held:
        side[c] = {s: "held" for s in V6_SLICES}
    (root / "splits.json").write_text(json.dumps(sp))
    sh = Shard2(root)
    u, doc = V.train_universe(root, sh, V6_SLICES)
    rows_of = {str(int(c)): i for i, c in enumerate(sh.const.tolist())}
    assert not {rows_of[c] for c in held} & set(u) and len(u) == 36 - 3
    assert {rows_of[c] for c in held} <= set(V.heldout_rows(doc, sh, V6_SLICES))
    assert len(u) + len(V.heldout_rows(doc, sh, V6_SLICES)) == len(sh)


def test_the_run_records_the_splits_sha_in_its_provenance_and_start_event(runbox_v6):
    from scmd.train import metrics as M

    cfg, R, n = runbox_v6
    sha = _splits_sha(cfg.shard_root / "v5e_test")
    spec = _run_spec(n, split=V6_SPLIT)
    prov = R.build_provenance(spec, cfg)
    assert f"splits_sha256={sha}" in prov.notes
    store = M.MetricStore.for_host(cfg)
    try:
        runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False)
        assert runner.source.describe()["splits_sha256"] == sha
    finally:
        store.close()


def test_the_run_spec_reads_data_splits_sha256_and_an_absent_one_hashes_as_before():
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    base = R.RunSpec.from_resolved(cfg)
    assert base.splits_sha256 == ""
    cfg2 = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg2["data"]["splits_sha256"] = "5" * 64
    pinned = R.RunSpec.from_resolved(cfg2)
    assert pinned.splits_sha256 == "5" * 64 and pinned.config_hash() != base.config_hash()
    assert "splits_sha256" not in base.resolved["data"], "an absent pin leaves every existing hash alone"
