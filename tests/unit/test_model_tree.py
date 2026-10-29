"""The tree decoder (`ScmdConfig.tree`, `Scmd.decode_tree`): pairing, equivariance, the batch contract.

`doc/tree-train/workload-2026-10-12.md` §5 gates the model row's merge on three properties, and this
file carries the two that are about the TREE model (the third — the flat tiers unchanged with
`tree` off — is `test_model_tree_inert.py`, against a golden taken before the code existed):

  * **PAIRING (D15).** At one `init_seed` every parameter the tree model shares with its flat twin,
    and `ptr.balance`, is bitwise the flat model's, and building it consumes the same global RNG.
  * **EQUIVARIANCE.** Permuting the canvas's STORAGE order (with `parent_pos` remapped) permutes
    `decode_tree`'s logits, fp32 relative error < 1e-5 (`[S9]`'s `perm_rel_err_fp32_max`), under both
    PEs and with the ancestor bias — the negative control (every sibling order reversed: a
    different tree in the same storage) moves the logits, so the check is not vacuous.

plus the shape/dtype contract and a backward pass reaching every tree table. They run at a width
that builds in milliseconds; `micro_tree` itself is checked in the `cpu` tier at the bottom.

Every size below is chosen away from `K = 11`, because `k_axis_offenders` flags any axis of length
`K`, and away from each other.
"""

from __future__ import annotations

import random
from dataclasses import replace
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, N_SPECIAL  # noqa: E402
from scmd.model.encoder import ROLE_FIRST_KIND, ROLE_PAD  # noqa: E402
from scmd.model.scmd import (  # noqa: E402
    MICRO_TREE,
    MICRO_V5E,
    MICRO_V6,
    MICRO_V6_TREE,
    PILOT_TREE,
    PILOT_TREE_ANC,
    PILOT_TREE_PE,
    PILOT_V5E,
    PILOT_V6,
    PILOT_V6_TREE,
    TIERS,
    TREE_INPUT_KEYS,
    TREE_MAX_CHILD,
    TREE_MAX_DEPTH,
    TREE_N_REL,
    TREE_PATH_LEN,
    Scmd,
    ScmdConfig,
    build,
    tree_shapes_of,
    tree_structure,
)

V, K, H, ROLES, N_CONS, N_SLOTS = 64, 11, 16, 5, 9, 5
#: The built sidecar's vocabulary (`/data/scmd/scratch/tree-train/sidecar/manifest.json`, vocab_sha
#: f88228ea…): what a registered tree tier is supplied with at a real build (D25). Here only as
#: OVERRIDES that make the registered tiers buildable in a test; any positive pair would do, and the
#: model never reads these from a constant.
SIDECAR_N_CONS, SIDECAR_N_SLOTS = 587, 4674


def supplied(tier: ScmdConfig, **kw: Any) -> ScmdConfig:
    return replace(tier, n_cons=SIDECAR_N_CONS, n_slots=SIDECAR_N_SLOTS, **kw)


def cfg(**kw: Any) -> ScmdConfig:
    base: dict[str, Any] = {"vocab_size": V, "d": 24, "h": 2, "n_enc": 1, "n_dec": 2,
                            "lt": 12, "ly": 10, "lp": 6, "k_max": K, "index_pool": H,
                            "n_roles": ROLES, "init_seed": 3, "tree": True, "n_cons": N_CONS,
                            "n_slots": N_SLOTS, "ln": 20}
    base.update(kw)
    return ScmdConfig(**base)


def flat_of(c: ScmdConfig) -> ScmdConfig:
    return replace(c, tree=False, n_cons=0, n_slots=0, ln=0, tree_pe="struct", anc_bias=False)


def enc_batch(c: ScmdConfig, *, b: int = 2, real: int = 5, seed: int = 0) -> dict[str, Any]:
    """The encoder half of a v5e batch: `real` slots each opening with its own handle."""
    g = torch.Generator().manual_seed(seed)
    lens = torch.zeros(b, c.k_max, dtype=torch.long)
    lens[:, :real] = torch.randint(3, c.lp + 1, (b, real), generator=g)
    prem = torch.randint(N_SPECIAL, c.v_out, (b, c.k_max, c.lp), generator=g)
    target = torch.randint(N_SPECIAL, c.v_out, (b, c.lt), generator=g)
    perm = torch.argsort(torch.rand(b, c.index_pool, generator=g), dim=1)
    handle = torch.full((b, c.k_max), -1, dtype=torch.long)
    handle[:, :real] = perm[:, :real]
    prem[:, :real, 0] = c.index_base + perm[:, :real]
    prem = torch.where(torch.arange(c.lp) < lens.unsqueeze(-1), prem, torch.zeros_like(prem))
    role = torch.full((b, c.k_max), ROLE_PAD, dtype=torch.long)
    role[:, :real] = torch.randint(ROLE_FIRST_KIND, c.n_roles, (b, real), generator=g)
    out = {"target": target, "target_mask": torch.ones(b, c.lt, dtype=torch.bool),
           "premise": prem, "premise_len": lens, "premise_mask": lens > 0,
           "slot_handle": handle, "premise_role": role}
    if c.pool_own:
        out["premise_own_len"] = lens.clone()
    return out


def encode(m: Scmd, bt: dict[str, Any], q_len: int | None = None):
    return m.encode(bt["target"], bt["premise"], target_mask=bt["target_mask"],
                    premise_len=bt["premise_len"], premise_mask=bt["premise_mask"],
                    slot_handle=bt["slot_handle"], premise_role=bt["premise_role"],
                    premise_own_len=bt.get("premise_own_len"), q_len=q_len)


def random_tree(rng: random.Random, n: int) -> list[int]:
    """Parent pointers of a random tree in PRE-ORDER: node v's parent is on the rightmost path of
    nodes `0..v-1`, which is exactly the set of nodes a pre-order walk can still be inside."""
    parent, stack = [-1], [0]
    for v in range(1, n):
        cut = rng.randint(1, len(stack))
        del stack[cut:]
        parent.append(stack[-1])
        stack.append(v)
    return parent


def tree_batch(c: ScmdConfig, *, b: int = 2, n: int = 14, ln: int = 18, real_slots: int = 5,
               seed: int = 0) -> dict[str, Any]:
    """A `TREE_INPUT_KEYS` batch over random pre-order trees, pads at the tail as `collate_tree`
    writes them. Inner nodes are constructors; leaves mix tokens, pointers, holes and childless
    constructors, so every input range is read."""
    rng = random.Random(seed)
    out = {k: torch.zeros(b, ln, dtype=torch.long) for k in TREE_INPUT_KEYS if k != "path"}
    out["canvas_mask"] = torch.zeros(b, ln, dtype=torch.bool)
    out["parent_pos"].fill_(-1)
    out["path"] = torch.zeros(b, ln, TREE_PATH_LEN, dtype=torch.long)
    for e in range(b):
        par = random_tree(rng, n - e)                       # unequal lengths: real padding
        kids: dict[int, int] = {}
        child, depth = [], []
        for v, p in enumerate(par):
            child.append(0 if p < 0 else kids.get(p, 0))
            if p >= 0:
                kids[p] = kids.get(p, 0) + 1
            depth.append(0 if p < 0 else depth[p] + 1)
        cons_of: dict[int, int] = {}
        for v, p in enumerate(par):
            out["canvas_mask"][e, v] = True
            out["parent_pos"][e, v] = p
            out["child"][e, v] = min(child[v], TREE_MAX_CHILD - 1)
            out["depth"][e, v] = min(depth[v], TREE_MAX_DEPTH - 1)
            out["slot"][e, v] = rng.randrange(c.n_slots)
            if v in kids or rng.random() < 0.2:
                cons_of[v] = rng.randrange(c.n_cons)
                out["canvas"][e, v] = c.cons_base + cons_of[v]
            else:
                out["canvas"][e, v] = rng.choice(
                    [MASK_ID, rng.randrange(N_SPECIAL, c.v_out),
                     c.v_out + rng.randrange(real_slots)])
            out["parent_cons"][e, v] = 0 if p < 0 else cons_of[p] + 1
            u, lvl = v, 0
            while par[u] >= 0 and lvl < TREE_PATH_LEN:
                out["path"][e, v, lvl] = child[u] + 1
                u, lvl = par[u], lvl + 1
    return out


def permute_storage(tb: dict[str, Any], perm: Any) -> dict[str, Any]:
    """Store position `perm[i]` at `i`, and remap `parent_pos` through the inverse permutation."""
    inv = torch.empty_like(perm)
    inv[perm] = torch.arange(perm.numel())
    out = {k: v[:, perm] for k, v in tb.items()}
    pp = out["parent_pos"]
    out["parent_pos"] = torch.where(pp >= 0, inv[pp.clamp(min=0)], pp)
    return out


def logits_of(m: Scmd, bt: dict[str, Any], tb: dict[str, Any]) -> Any:
    return m.decode_tree(encode(m, bt), tb)


# ── constants and contract ──────────────────────────────────────────────────────────────────────
def test_the_model_copies_of_the_tree_contract_equal_the_contract():
    """M3 does not import M2, so the caps are literals in `scmd.model.scmd`; this pins them."""
    from scmd.data.tree import types as T

    assert (TREE_MAX_DEPTH, TREE_MAX_CHILD, TREE_PATH_LEN) == (T.MAX_DEPTH, T.MAX_CHILD, T.PATH_LEN)
    assert set(TREE_INPUT_KEYS) == set(T.TREE_BATCH_KEYS) - {"target_id", "weight"}
    c = cfg()
    lay = T.TreeLayout(vocab_size=c.vocab_size, n_core=c.n_core, k_max=c.k_max, H=c.index_pool,
                       n_cons=c.n_cons)
    assert c.cons_base == lay.cons_base and c.v_out == lay.v_out
    m = Scmd(c)
    out = logits_of(m, enc_batch(c), tree_batch(c))
    kb = 3                                               # any batch pointer width
    assert lay.cons_output(4, kb) == c.v_out + kb + 4
    assert out.shape[-1] == c.v_out + c.k_max + c.n_cons


@pytest.mark.parametrize("bad,match", [
    ({"tree": False, "n_cons": 9, "n_slots": 0, "ln": 0}, "does nothing"),
    ({"tree": False, "n_cons": 0, "n_slots": 0, "ln": 0, "tree_pe": "preorder"}, "does nothing"),
    ({"tree": False, "n_cons": 0, "n_slots": 0, "ln": 0, "anc_bias": True}, "does nothing"),
    ({"tree": False, "n_cons": 0, "n_slots": 0, "ln": 30}, "does nothing"),
    ({"n_cons": 0}, "supplied together"),
    ({"n_slots": 0}, "supplied together"),
    ({"index_pool": 0, "n_roles": 0}, "index_pool > 0"),
    ({"ptr_gate": True}, "ptr_gate"),
    ({"tree_pe": "bfs"}, "must be one of"),
    ({"n_cons": K}, "K-sized axis"),
    ({"n_slots": K - 1}, "K-sized axis"),
    ({"ln": -1}, ">= 0"),
])
def test_the_config_refuses_a_tree_knob_that_does_nothing_or_cannot_work(bad, match):
    with pytest.raises(ValueError, match=match):
        cfg(**bad)


N_CORE = 4


def _core_models() -> tuple[Scmd, Scmd]:
    """One set of weights with and without `core_shown` (both `anchor="late"`, `n_core = 4`), in
    float64 so a difference of inputs is the added vector to 1e-12."""
    on = Scmd(cfg(n_core=N_CORE, anchor="late", core_shown=True)).double().eval()
    off = Scmd(cfg(n_core=N_CORE, anchor="late")).double().eval()
    res = off.load_state_dict(on.state_dict(), strict=True)
    assert res.missing_keys == [] and res.unexpected_keys == []
    return on, off


def _core_tree_batches(c: ScmdConfig) -> tuple[dict[str, Any], dict[str, Any], list[int], list[int]]:
    """`enc_batch` / `tree_batch` with no stray core id, then: slot 0 SHOWS core constant 1 (it opens
    with core id `V+1`, handle −1); in each canvas one leaf is core id `V+1` (shown) and one is
    `V+2` (shown by no slot); no leaf points at slot 0. Returns the two leaf positions per row."""
    bt, tb = enc_batch(c, real=5), tree_batch(c, real_slots=5)

    def strip(x: Any) -> Any:
        return torch.where((x >= c.vocab_size) & (x < c.v_out), torch.full_like(x, c.vocab_size - 1), x)
    bt["target"], bt["premise"] = strip(bt["target"]), strip(bt["premise"])
    bt["premise"][:, 0, 0] = c.vocab_size + 1
    bt["slot_handle"][:, 0] = -1
    canvas = tb["canvas"]
    canvas = torch.where(canvas >= c.cons_base, canvas, strip(canvas))
    # a pointer to slot 0 (the core-headed slot, handle −1) reads no index row under `core_shown`
    # and row 0 without it (`test_model_v5e_core_shown.py`); point those leaves at slot 1 so the
    # comparison isolates `core_input`
    canvas = torch.where(canvas == c.v_out, torch.full_like(canvas, c.v_out + 1), canvas)
    shown, unshown = [], []
    for e in range(canvas.shape[0]):
        leaves = [v for v in range(canvas.shape[1])
                  if bool(tb["canvas_mask"][e, v]) and int(canvas[e, v]) < c.cons_base]
        canvas[e, leaves[0]], canvas[e, leaves[1]] = c.vocab_size + 1, c.vocab_size + 2
        shown.append(leaves[0])
        unshown.append(leaves[1])
    tb["canvas"] = canvas
    return bt, tb, shown, unshown


def test_a_core_leaf_reads_the_showing_slots_content_in_the_tree_decoder():
    """Maintainer ruling R20 (2026-10-25): A4 = A0 + tree, so the tree decoder applies the shown
    ambient core — `tree_with core_shown`, refused by WP-M V13-01 while `tree_decoder_input` skipped
    `core_input`, is admitted, and a CORE LEAF's tree-decoder input gains exactly `ptr_in(pooled[0])`
    for the slot showing its constant (the flat `decoder_input`'s term), while every other position —
    a core leaf no slot shows, a token, a pointer, a constructor, a pad — is bit for bit the input
    without the switch. The natural A4 construction (a v6 tier with the tree canvas) is a valid
    config."""
    replace(TIERS["pilot_v6"], tree=True, ln=PILOT_TREE.ln)          # no longer refused
    on, off = _core_models()
    c = on.cfg
    assert c.tree and c.core_shown
    bt, tb, shown, unshown = _core_tree_batches(c)
    with torch.no_grad():
        enc = encode(on, bt)
        xa = on.tree_decoder_input(enc, tb)
        xb = off.tree_decoder_input(replace(enc, slot_core=None), tb)
        vec = on.ptr.ptr_in(enc.pooled)
    assert torch.equal(enc.slot_core[:, 0], torch.full((2,), c.vocab_size + 1))
    d = xa - xb
    for e in range(2):
        assert torch.allclose(d[e, shown[e]], vec[e, 0], rtol=0, atol=1e-12)
        keep = [v for v in range(d.shape[1]) if v != shown[e]]
        assert torch.equal(d[e, keep], torch.zeros_like(d[e, keep])), "a non-core position moved"
        assert torch.equal(d[e, unshown[e]], torch.zeros_like(d[e, unshown[e]]))
    assert float(vec[:, 0].abs().max()) > 0, "a zero content vector would make the check vacuous"
    # the decoder output moves only through it: the same canvas without the shown core leaf
    # decodes identically under the two switches
    tb2 = dict(tb)
    tb2["canvas"] = tb["canvas"].clone()
    for e in range(2):
        tb2["canvas"][e, shown[e]] = c.vocab_size - 1
    with torch.no_grad():
        assert torch.equal(on.decode_tree(enc, tb2), off.decode_tree(replace(enc, slot_core=None), tb2))
        assert not torch.equal(on.decode_tree(enc, tb), off.decode_tree(replace(enc, slot_core=None), tb))


def test_a_tree_model_without_core_shown_reads_no_core_input():
    """The other side of R20: with the switch off (every pre-v6 tree tier), `core_input` is never
    called — its `slot_core` precondition would raise on an `Encoded` carrying none."""
    _, off = _core_models()
    c = off.cfg
    bt, tb, _s, _u = _core_tree_batches(c)
    with torch.no_grad():
        enc = encode(off, bt)
        assert enc.slot_core is None
        off.tree_decoder_input(enc, tb)


def test_the_tree_fields_default_off_and_a_flat_model_has_no_tree_table():
    c = ScmdConfig(vocab_size=V, d=24, h=2, n_enc=1, n_dec=1)
    assert (c.tree, c.n_cons, c.n_slots, c.ln, c.tree_pe, c.anc_bias) == (
        False, 0, 0, 0, "struct", False)
    m = Scmd(flat_of(cfg()))
    assert not [k for k in m.state_dict() if k.startswith("tree_")]
    assert "tree" not in m.summary()
    with pytest.raises(ValueError, match="tree=False"):
        logits_of(m, enc_batch(m.cfg), tree_batch(cfg()))


@pytest.mark.parametrize("over", [{}, {"tree_pe": "preorder"}, {"anc_bias": True},
                                  {"tree_pe": "preorder", "anc_bias": True}, {"causal": True}])
def test_the_parameter_count_matches_the_formula_in_every_tree_mode(over):
    m = Scmd(cfg(**over))
    assert m.n_params() == m.cfg.expected_params()
    m.assert_no_k_axis()
    names = {k.split(".")[0] for k in m.state_dict() if k.startswith("tree_")}
    want = {"tree_cons"} | ({"tree_depth", "tree_child", "tree_slot", "tree_path"}
                            if m.cfg.tree_pe == "struct" else set())
    assert names == want | ({"tree_anc"} if m.cfg.anc_bias else set())


def test_the_registered_tree_tiers_are_their_v5e_base_plus_the_tree_fields_only():
    for tree, base in ((MICRO_TREE, MICRO_V5E), (PILOT_TREE, PILOT_V5E)):
        assert flat_of(tree) == base
        assert (tree.tree_ln, tree.tree_pe, tree.anc_bias) == (1024, "struct", False)
    assert TIERS["micro_tree"] is MICRO_TREE and TIERS["pilot_tree"] is PILOT_TREE
    # X-070's arms are PILOT_TREE with ONE field moved each.
    assert TIERS["pilot_tree_pe"] is PILOT_TREE_PE and TIERS["pilot_tree_anc"] is PILOT_TREE_ANC
    assert replace(PILOT_TREE_PE, tree_pe="struct") == PILOT_TREE
    assert replace(PILOT_TREE_ANC, anc_bias=False) == PILOT_TREE
    # D16-D17 priced at the SUPPLIED vocabulary: constructor rows plus the struct tables.
    assert supplied(PILOT_TREE).expected_params() - PILOT_V5E.expected_params() == 512 * (
        SIDECAR_N_CONS + 64 + 80 + SIDECAR_N_SLOTS + 1 + 16 * 8)


def test_the_v6_tree_tiers_are_the_v6_tiers_plus_the_tree_fields_only():
    """A4 on v6 (X-082; R20, 2026-10-25: A4 = A0 + tree): `pilot_v6_tree` / `micro_v6_tree` are
    `PILOT_V6` / `MICRO_V6` — the shown ambient500 core, H = 1,024 — with the tree decoder and
    nothing else, so the tree costs exactly what it costs on v5e and the core stays shown."""
    for tree, base in ((MICRO_V6_TREE, MICRO_V6), (PILOT_V6_TREE, PILOT_V6)):
        assert flat_of(tree) == base
        assert (tree.tree_ln, tree.tree_pe, tree.anc_bias) == (1024, "struct", False)
        assert (tree.n_core, tree.core_shown, tree.index_pool, tree.anchor) == (500, True, 1024, "late")
        # WP-P4's R21 knob is the DV tiers' only: the tree tiers keep the shared init (None, inert)
        assert tree.cross_att_init_std is None and base.cross_att_init_std is None
    assert TIERS["micro_v6_tree"] is MICRO_V6_TREE and TIERS["pilot_v6_tree"] is PILOT_V6_TREE
    assert supplied(PILOT_V6_TREE).expected_params() - PILOT_V6.expected_params() == \
        supplied(PILOT_TREE).expected_params() - PILOT_V5E.expected_params()


@pytest.mark.parametrize("tier", ["micro_tree", "pilot_tree", "pilot_tree_pe", "pilot_tree_anc",
                                  "pilot_v6_tree", "micro_v6_tree"])
def test_a_registered_tree_tier_carries_no_vocabulary_and_refuses_to_build_without_one(tier):
    """D25: `n_cons` / `n_slots` come from the sidecar's `TreeVocab`, never from a constant —
    stage 1's 586 / 2,024 did not match the built sidecar's 587 / 4,674. The registered tier is a
    valid config that no model is built from until the vocabulary is supplied."""
    c = TIERS[tier]
    assert c.tree and (c.n_cons, c.n_slots) == (0, 0) and not c.tree_vocab_supplied
    with pytest.raises(ValueError, match="MUST BE SUPPLIED"):
        build(tier)
    with pytest.raises(ValueError, match="MUST BE SUPPLIED"):
        c.expected_params()
    with pytest.raises(ValueError, match="MUST BE SUPPLIED"):
        c.require_tree_vocab(n_cons=SIDECAR_N_CONS, n_slots=SIDECAR_N_SLOTS)
    assert supplied(c).tree_vocab_supplied
    supplied(c).require_tree_vocab(n_cons=SIDECAR_N_CONS, n_slots=SIDECAR_N_SLOTS)


def test_tree_shapes_are_read_off_a_state_dict_and_a_flat_one_has_none():
    sd = Scmd(cfg()).state_dict()
    assert tree_shapes_of(sd) == {"n_cons": N_CONS, "n_slots": N_SLOTS}
    pre = Scmd(cfg(tree_pe="preorder")).state_dict()
    assert tree_shapes_of(pre) == {"n_cons": N_CONS}          # no slot table under preorder PE
    assert tree_shapes_of({"model/" + k: v for k, v in sd.items()}, prefix="model/") == \
        {"n_cons": N_CONS, "n_slots": N_SLOTS}
    assert tree_shapes_of(Scmd(flat_of(cfg())).state_dict()) == {}


def test_a_checkpoint_load_rebuilds_at_its_own_shapes_and_checks_them_against_the_vocab(monkeypatch):
    """`scmd.eval.smoke.tree_overrides`: the shapes are the checkpoint's, and a vocab that
    disagrees is refused rather than silently re-sized."""
    from types import SimpleNamespace

    from scmd.eval.smoke import tree_overrides

    monkeypatch.setitem(TIERS, "t_tree", replace(cfg(), n_cons=0, n_slots=0))
    monkeypatch.setitem(TIERS, "t_tree_pre", replace(cfg(tree_pe="preorder"), n_cons=0, n_slots=0))
    sd = {"model/" + k: v for k, v in Scmd(cfg()).state_dict().items()}
    assert tree_overrides(sd, "t_tree") == {"n_cons": N_CONS, "n_slots": N_SLOTS}
    vocab = SimpleNamespace(n_cons=N_CONS, n_slots=N_SLOTS)
    assert tree_overrides(sd, "t_tree", vocab) == {"n_cons": N_CONS, "n_slots": N_SLOTS}
    with pytest.raises(ValueError, match="another vocabulary"):
        tree_overrides(sd, "t_tree", SimpleNamespace(n_cons=N_CONS + 1, n_slots=N_SLOTS))
    pre = {"model/" + k: v for k, v in Scmd(cfg(tree_pe="preorder")).state_dict().items()}
    with pytest.raises(ValueError, match="pass tree_vocab"):
        tree_overrides(pre, "t_tree_pre")
    assert tree_overrides(pre, "t_tree_pre", vocab) == {"n_cons": N_CONS, "n_slots": N_SLOTS}
    assert tree_overrides(sd, "micro_v5e") == {}
    with pytest.raises(ValueError, match="not a tree checkpoint"):
        tree_overrides({}, "t_tree")


def test_require_tree_vocab_refuses_a_sidecar_that_disagrees():
    c = cfg()
    c.require_tree_vocab(n_cons=N_CONS, n_slots=N_SLOTS)
    with pytest.raises(ValueError, match="sidecar"):
        c.require_tree_vocab(n_cons=N_CONS, n_slots=N_SLOTS + 1)
    with pytest.raises(ValueError, match="tree=False"):
        flat_of(c).require_tree_vocab(n_cons=1, n_slots=1)


# ── (b) pairing ──────────────────────────────────────────────────────────────────────────────────
def _assert_paired(c: ScmdConfig) -> tuple[Scmd, Scmd]:
    torch.manual_seed(11)
    flat = Scmd(flat_of(c))
    after_flat = torch.get_rng_state()
    torch.manual_seed(11)
    tree = Scmd(c)
    after_tree = torch.get_rng_state()
    assert torch.equal(after_flat, after_tree), "building the tree tables drew from the global RNG"
    fs, ts = flat.state_dict(), tree.state_dict()
    assert set(fs) <= set(ts) and all(k.startswith("tree_") for k in set(ts) - set(fs))
    for k, v in fs.items():
        assert torch.equal(v, ts[k]), f"{k} differs between the flat and tree model"
    assert torch.equal(flat.ptr.balance, tree.ptr.balance)
    assert flat.r9_calibration == tree.r9_calibration
    return flat, tree


@pytest.mark.parametrize("over", [{}, {"tree_pe": "preorder", "anc_bias": True}])
def test_every_shared_parameter_and_the_r9_balance_equal_the_flat_models_bitwise(over):
    _assert_paired(cfg(**over))


def test_the_flat_decode_of_a_tree_model_is_the_flat_models_decode_bitwise():
    flat, tree = _assert_paired(cfg())
    bt = enc_batch(cfg())
    y = torch.randint(N_SPECIAL, V, (2, 10))
    y[:, 3] = MASK_ID
    y[:, 5] = V + 2
    assert torch.equal(flat.decode(encode(flat, bt), y), tree.decode(encode(tree, bt), y))


def test_the_tree_tables_come_from_their_own_derived_seed_and_tree_anc_starts_at_zero():
    from scmd.common.rng import derive

    a, b, c3 = Scmd(cfg(anc_bias=True)), Scmd(cfg(anc_bias=True)), Scmd(cfg(anc_bias=True,
                                                                              init_seed=4))
    for k, v in a.state_dict().items():
        assert torch.equal(v, b.state_dict()[k]), k            # two constructions, one model
    assert not torch.equal(a.tree_cons.weight, c3.tree_cons.weight)
    assert torch.count_nonzero(a.tree_anc) == 0
    # the first drawn table, in sorted-name order, is exactly derive(init_seed, "tree")'s stream
    g = torch.Generator().manual_seed(derive(3, "tree"))
    want = torch.empty_like(a.tree_child.weight).normal_(0.0, a.cfg.init_std, generator=g)
    assert torch.equal(a.tree_child.weight, want)


# ── (c) equivariance ─────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("over", [{}, {"tree_pe": "preorder"}, {"anc_bias": True},
                                  {"tree_pe": "preorder", "anc_bias": True}])
def test_permuting_the_canvas_storage_permutes_the_logits(over):
    c = cfg(**over)
    m = Scmd(c).eval()
    if c.anc_bias:
        with torch.no_grad():                                # a zero bias would test nothing
            m.tree_anc.normal_(0.0, 0.5, generator=torch.Generator().manual_seed(1))
    bt, tb = enc_batch(c), tree_batch(c)
    perm = torch.randperm(tb["canvas"].shape[1], generator=torch.Generator().manual_seed(5))
    with torch.no_grad():
        base = logits_of(m, bt, tb)
        moved = logits_of(m, bt, permute_storage(tb, perm))
    real = permute_storage(tb, perm)["canvas_mask"]
    want = base[:, perm][real]
    got = moved[real]
    fin = torch.isfinite(want)
    assert torch.equal(fin, torch.isfinite(got))
    rel = ((got[fin] - want[fin]).abs().max() / want[fin].abs().max()).item()
    assert rel < 1e-5, rel
    # NEGATIVE CONTROL: the same storage with every sibling order REVERSED is a different tree
    # (ranks and earlier/later relations change), and the logits must move — or the check above
    # would pass for a model that ignored the structure. (Leaving `parent_pos` un-remapped is not
    # usable as the control: it usually makes a cycle, which `tree_structure` refuses.)
    broken = permute_storage(tb, perm)
    broken["child"] = torch.where(real, (TREE_MAX_CHILD - 1) - broken["child"], broken["child"])
    with torch.no_grad():
        wrong = logits_of(m, bt, broken)[real]
    assert ((wrong[fin] - want[fin]).abs().max() / want[fin].abs().max()).item() > 1e-3


def test_pad_positions_reach_no_real_position():
    c = cfg(anc_bias=True)
    m = Scmd(c).eval()
    bt, tb = enc_batch(c), tree_batch(c)
    junk = {k: v.clone() for k, v in tb.items()}
    pad = ~tb["canvas_mask"]
    junk["canvas"][pad] = c.cons_base + 1
    junk["depth"][pad] = 7
    junk["slot"][pad] = 2
    junk["path"][pad] = 3
    with torch.no_grad():
        a, b = logits_of(m, bt, tb), logits_of(m, bt, junk)
    assert torch.allclose(a[tb["canvas_mask"]], b[tb["canvas_mask"]], rtol=0, atol=1e-6)


# ── the structure the PE and the bias read ───────────────────────────────────────────────────────
def test_the_preorder_rank_of_a_preorder_canvas_is_its_storage_index_and_clamps_at_ly():
    rng = random.Random(0)
    par = torch.tensor([random_tree(rng, 40)])
    child = torch.zeros_like(par)
    seen: dict[int, int] = {}
    for v, p in enumerate(par[0].tolist()):
        if p >= 0:
            child[0, v] = seen.get(p, 0)
            seen[p] = seen.get(p, 0) + 1
    mask = torch.ones_like(par, dtype=torch.bool)
    rank = tree_structure(par, child, mask, rank=True)["rank"]
    assert rank.tolist() == [list(range(40))]
    # stored in a shuffled order, the ranks follow the nodes, not the positions
    perm = torch.randperm(40, generator=torch.Generator().manual_seed(2))
    tb = permute_storage({"parent_pos": par, "child": child, "m": mask}, perm)
    assert torch.equal(tree_structure(tb["parent_pos"], tb["child"], tb["m"], rank=True)["rank"],
                       perm.unsqueeze(0))
    # D9: a canvas longer than ly is allowed under preorder and reads pos_dec at ly - 1
    c = cfg(tree_pe="preorder", ln=20)
    assert c.tree_ln > c.ly
    m = Scmd(c).eval()
    t = tree_batch(c, n=16, ln=18)
    with torch.no_grad():
        x = m.tree_decoder_input(encode(m, enc_batch(c)), t)
    assert x.shape == (2, 18, c.d) and torch.isfinite(x).all()


@pytest.mark.parametrize("n", [300, 1000])
def test_the_preorder_rank_is_exact_under_bf16_autocast_on_a_canvas_past_256_nodes(n):
    """Training and eval run under bf16 autocast (§8.1), where `bmm` is a lower-precision op on
    CPU and CUDA alike; bf16 rounds integers above 256, so a rank computed there is wrong for deep
    nodes with nothing raised (adversarial review of c581d2c: 34/259/559 wrong ranks at
    n = 300/600/1000). `tree_structure` takes the sums with autocast off."""
    rng = random.Random(n)
    # a pre-order tree of arity <= 3: a stack of (node, children still owed); when every owed
    # child is placed before n nodes exist, the last node is owed one more
    parent, stack = [-1], [[0, rng.randint(1, 3)]]
    for v in range(1, n):
        while stack and stack[-1][1] == 0:
            stack.pop()
        if not stack:
            stack.append([v - 1, 1])
        stack[-1][1] -= 1
        parent.append(stack[-1][0])
        stack.append([v, rng.randint(0, 3)])
    par = torch.tensor([parent])
    child = torch.zeros_like(par)
    seen: dict[int, int] = {}
    for v, p in enumerate(parent):
        if p >= 0:
            child[0, v] = seen.get(p, 0)
            seen[p] = seen.get(p, 0) + 1
    assert max(seen.values()) < 80              # below the child clamp: ranks must be a permutation
    assert tree_structure(par, child, torch.ones_like(par, dtype=torch.bool),
                          rank=True)["rank"].tolist() == [list(range(n))]      # fp32 reference
    mask = torch.ones_like(par, dtype=torch.bool)
    with torch.autocast("cpu", dtype=torch.bfloat16):
        rank = tree_structure(par, child, mask, rank=True)["rank"]
    assert rank.tolist() == [list(range(n))]


def test_the_relation_buckets_on_a_hand_tree():
    #     0
    #    / \\
    #   1   4          chain 0-1-2-3, 4 a later sibling of 1; position 5 is padding
    #   |
    #   2
    #   |
    #   3
    par = torch.tensor([[-1, 0, 1, 2, 0, 0]])
    child = torch.tensor([[0, 0, 0, 0, 1, 0]])
    mask = torch.tensor([[True] * 5 + [False]])
    st = tree_structure(par, child, mask, rank=True, relations=True)
    rel = st["rel"][0]
    assert rel[0, 0] == 1                       # self
    assert rel[1, 0] == 2 and rel[3, 0] == 4    # parent; ancestor at distance 3
    assert rel[0, 1] == 11 and rel[0, 3] == 13  # child; descendant at distance 3
    assert rel[4, 1] == 20 and rel[1, 4] == 21  # earlier / later sibling
    assert rel[2, 4] == 0                       # other
    assert (rel[5] == 0).all() and (rel[:, 5] == 0).all()
    assert st["rank"][0, :5].tolist() == [0, 1, 2, 3, 4]
    deep = torch.tensor([[-1] + list(range(11))])
    rel_d = tree_structure(deep, torch.zeros_like(deep), torch.ones_like(deep, dtype=torch.bool),
                           relations=True)["rel"][0]
    assert rel_d[9, 0] == 10 and rel_d[0, 9] == 19 and rel_d[8, 0] == 9
    assert int(rel_d.max()) < TREE_N_REL
    with pytest.raises(ValueError, match="cycle"):
        tree_structure(torch.tensor([[1, 0]]), torch.zeros(1, 2, dtype=torch.long),
                       torch.ones(1, 2, dtype=torch.bool))


# ── (d) the shape / dtype contract and a backward pass ──────────────────────────────────────────
def test_decode_tree_shape_dtype_and_the_hard_rules_of_the_output():
    c = cfg()
    m = Scmd(c).eval()
    tb = tree_batch(c)
    with torch.no_grad():
        out = logits_of(m, enc_batch(c, real=5), tb)
    assert out.shape == (2, 18, c.v_out + c.k_max + c.n_cons) and out.dtype == torch.float32
    assert torch.isneginf(out[..., MASK_ID]).all()                         # fix 3
    assert torch.isneginf(out[..., c.v_out + 5: c.v_out + c.k_max]).all()  # absent slots
    assert torch.isfinite(out[..., c.v_out + c.k_max:]).all()              # constructors: raw
    assert torch.isfinite(out[..., c.v_out: c.v_out + 5]).all()


@pytest.mark.parametrize("over", [{}, {"tree_pe": "preorder", "anc_bias": True}])
def test_a_backward_pass_reaches_every_tree_table_and_only_the_pe_in_use(over):
    c = cfg(**over)
    m = Scmd(c).train()
    tb = tree_batch(c)
    out = logits_of(m, enc_batch(c), tb)
    g = torch.Generator().manual_seed(0)
    real = tb["canvas_mask"]
    tgt = torch.randint(0, c.v_out + 5 + c.n_cons, real.shape, generator=g)
    tgt = torch.where(tgt >= c.v_out + 5, tgt + (c.k_max - 5), tgt)        # skip absent slots
    tgt = torch.where(tgt == MASK_ID, torch.full_like(tgt, N_SPECIAL), tgt)
    tgt = torch.where(real, tgt, torch.full_like(tgt, -100))
    loss = torch.nn.functional.cross_entropy(out.reshape(-1, out.shape[-1]), tgt.reshape(-1))
    assert torch.isfinite(loss)
    loss.backward()
    for name, p in m.named_parameters():
        if name.startswith("tree_") and name != "tree_anc":
            assert p.grad is not None and torch.count_nonzero(p.grad) > 0, name
    if c.anc_bias:
        assert torch.count_nonzero(m.tree_anc.grad) > 0     # zero-init, and still learns
    pos = m.pos_dec.weight.grad
    if c.tree_pe == "struct":
        assert pos is None or torch.count_nonzero(pos) == 0  # D9: built, gradient-free
    else:
        assert pos is not None and torch.count_nonzero(pos) > 0


def test_decode_tree_refuses_a_batch_it_cannot_read():
    c = cfg()
    m = Scmd(c)
    enc = encode(m, enc_batch(c))
    tb = tree_batch(c)
    with pytest.raises(ValueError, match="missing"):
        m.decode_tree(enc, {k: v for k, v in tb.items() if k != "path"})
    with pytest.raises(TypeError, match="bool"):
        m.decode_tree(enc, {**tb, "canvas_mask": tb["canvas_mask"].long()})
    big = tree_batch(c, ln=c.tree_ln + 1)
    with pytest.raises(ValueError, match="cap"):
        m.decode_tree(enc, big)
    with pytest.raises(ValueError, match="path"):
        m.decode_tree(enc, {**tb, "path": tb["path"][..., :3]})
    bad = {k: v.clone() for k, v in tb.items()}
    bad["canvas"][0, 0] = c.index_base                    # an index id is not a canvas id
    with pytest.raises(IndexError):
        m.decode_tree(enc, bad)


def test_the_tree_ar_control_is_causal_in_storage_order_and_survives_a_pad_first_row():
    c = cfg(causal=True)
    m = Scmd(c).eval()
    assert m.n_params() == Scmd(cfg()).n_params()
    bt, tb = enc_batch(c), tree_batch(c)
    alt = {k: v.clone() for k, v in tb.items()}
    alt["canvas"][:, 6:] = MASK_ID
    with torch.no_grad():
        a, b = logits_of(m, bt, tb), logits_of(m, bt, alt)
    assert torch.equal(a[:, :6], b[:, :6])                     # nothing later reaches earlier
    # a pad row stored FIRST has no real key at or before it under causality; it must stay finite
    perm = torch.cat([torch.tensor([17]), torch.arange(17)])
    with torch.no_grad():
        moved = logits_of(m, bt, permute_storage(tb, perm))
    assert torch.isfinite(moved[..., c.v_out + c.k_max:]).all()


def test_attn_bias_is_refused_on_the_cross_attention():
    from scmd.model.layers import MultiHeadAttention

    att = MultiHeadAttention(8, 2, cross=True)
    x = torch.zeros(1, 3, 8)
    with pytest.raises(ValueError, match="SELF-attention"):
        att(x, mem=x, key_padding_mask=None, attn_bias=torch.zeros(1, 2, 3, 3))


def test_a_tree_checkpoint_is_recovered_as_its_tier_from_its_weights():
    """`tier_of_checkpoint` separates a tree tier from its v5e base by the tree MODE its tables
    show — `tree_cons` present, `tree_depth` present (struct PE) or absent (preorder), `tree_anc`
    present — never by `n_cons` (D25). The keys are the ones a real tree model's `state_dict`
    carries, and `tier_key` gives each registered tree tier the mode its config says."""
    from scmd.eval.smoke import tier_key

    for over, mode in (({}, (True, "struct", False)), ({"tree_pe": "preorder"},
                                                         (True, "preorder", False)),
                       ({"anc_bias": True}, (True, "struct", True))):
        sd = Scmd(cfg(**over)).state_dict()
        assert tuple(sd["tree_cons.weight"].shape) == (N_CONS, 24)
        assert ("tree_depth.weight" in sd) == (mode[1] == "struct")
        assert ("tree_anc" in sd) == mode[2]
        assert tier_key(cfg(**over))[-1] == mode
    assert tier_key(MICRO_V5E)[-1] == ()
    assert tier_key(PILOT_TREE_PE)[-1] == (True, "preorder", False)


# ── the registered tier itself (cpu tier: a micro_v5e-shaped build is ~12 s on one thread) ───────
@pytest.mark.cpu_int
def test_micro_tree_pairs_with_micro_v5e_permutes_and_backpropagates():
    c = supplied(MICRO_TREE)
    flat, tree = _assert_paired(c)
    assert tree.n_params() == c.expected_params()
    tree.assert_no_k_axis()
    bt = enc_batch(c, real=6)
    tb = tree_batch(c, n=40, ln=48, real_slots=6)
    tree.eval()
    perm = torch.randperm(48, generator=torch.Generator().manual_seed(9))
    with torch.no_grad():
        base = tree.decode_tree(encode(tree, bt, q_len=48), tb)
        moved = tree.decode_tree(encode(tree, bt, q_len=48), permute_storage(tb, perm))
    real = permute_storage(tb, perm)["canvas_mask"]
    want, got = base[:, perm][real], moved[real]
    fin = torch.isfinite(want)
    assert ((got[fin] - want[fin]).abs().max() / want[fin].abs().max()).item() < 1e-5
    assert base.shape == (2, 48, c.v_out + c.k_max + c.n_cons)
    tree.train()
    out = tree.decode_tree(encode(tree, bt, q_len=48), tb)
    tgt = torch.where(tb["canvas_mask"], torch.full_like(tb["canvas"], c.v_out + c.k_max + 3),
                      torch.full_like(tb["canvas"], -100))
    torch.nn.functional.cross_entropy(out.reshape(-1, out.shape[-1]), tgt.reshape(-1)).backward()
    assert torch.count_nonzero(tree.tree_cons.weight.grad) > 0


@pytest.mark.cpu_int
def test_pilot_tree_builds_at_its_formula_and_has_no_K_axis():
    c = supplied(PILOT_TREE, r9_calibrate=False)
    m = Scmd(c)
    assert m.n_params() == c.expected_params()
    m.assert_no_k_axis()


@pytest.mark.cpu_int
def test_micro_v6_tree_pairs_with_micro_v6_permutes_and_backpropagates():
    """`micro_tree`'s checks on A4's v6 tier, whose canvas now carries core leaves the decoder reads
    through `core_input` (R20): every shared parameter and R9's balance are `micro_v6`'s bitwise
    (D15), and permuting the canvas STORAGE permutes the logits at `[S9]`'s fp32 bar — with real
    core-headed slots and core leaves in the canvas, so the core term is inside the check."""
    c = supplied(MICRO_V6_TREE)
    flat, tree = _assert_paired(c)
    assert tree.n_params() == c.expected_params()
    tree.assert_no_k_axis()
    bt = enc_batch(c, real=6)
    bt["premise"][:, 0, 0] = c.vocab_size + 7               # slot 0 shows core constant 7
    bt["slot_handle"][:, 0] = -1
    tb = tree_batch(c, n=40, ln=48, real_slots=6)
    for e in range(2):                                      # a shown and an unshown core leaf
        leaves = [v for v in range(48) if bool(tb["canvas_mask"][e, v])
                  and int(tb["canvas"][e, v]) < c.cons_base]
        tb["canvas"][e, leaves[0]], tb["canvas"][e, leaves[1]] = c.vocab_size + 7, c.vocab_size + 9
    tree.eval()
    perm = torch.randperm(48, generator=torch.Generator().manual_seed(9))
    with torch.no_grad():
        enc = encode(tree, bt, q_len=48)
        assert int((enc.slot_core == c.vocab_size + 7).sum()) == 2
        base = tree.decode_tree(enc, tb)
        moved = tree.decode_tree(encode(tree, bt, q_len=48), permute_storage(tb, perm))
    real = permute_storage(tb, perm)["canvas_mask"]
    want, got = base[:, perm][real], moved[real]
    fin = torch.isfinite(want)
    assert ((got[fin] - want[fin]).abs().max() / want[fin].abs().max()).item() < 1e-5
    assert base.shape == (2, 48, c.v_out + c.k_max + c.n_cons)
    tree.train()
    out = tree.decode_tree(encode(tree, bt, q_len=48), tb)
    tgt = torch.where(tb["canvas_mask"], torch.full_like(tb["canvas"], c.v_out + c.k_max + 3),
                      torch.full_like(tb["canvas"], -100))
    torch.nn.functional.cross_entropy(out.reshape(-1, out.shape[-1]), tgt.reshape(-1)).backward()
    assert torch.count_nonzero(tree.tree_cons.weight.grad) > 0


@pytest.mark.cpu_int
def test_pilot_v6_tree_builds_at_its_formula_and_has_no_K_axis():
    c = supplied(PILOT_V6_TREE, r9_calibrate=False)
    m = Scmd(c)
    assert m.n_params() == c.expected_params()
    m.assert_no_k_axis()


# ── A1: `compile_model` reaches the tree decoder (the X-067 smoke's OOM) ────────────────────────
def test_compile_model_reaches_decode_tree_and_leaves_a_flat_model_as_it_was():
    """The tree objectives call `encode` then `decode_tree`, never `decode`, so a `compile_model`
    that wrapped only `encode`/`decode` left the whole tree decoder eager — and with the flex
    cross-attention on, eager flex is torch's unfused reference, whose backward materialises the
    full score matrix per layer (`tt-gpusmoke-tree` OOMed in `sdpa_dense_backward`). Lazy: wrapping
    pays no Inductor, so this is a fast-tier check of WHICH methods are compiled."""
    from scmd.model.scmd import compile_model

    tree = compile_model(Scmd(cfg()), mode="default")
    assert "decode_tree" in vars(tree), "compile_model did not reach decode_tree"
    assert vars(tree)["decode_tree"] is not Scmd.decode_tree
    flat = compile_model(Scmd(flat_of(cfg())), mode="default")
    assert "decode_tree" not in vars(flat), "a flat model's compiled surface moved"
    assert {"encode", "decode"} <= set(vars(flat))


@pytest.mark.cpu_int
@pytest.mark.needs_accelerator
@pytest.mark.parametrize("over", [{}, {"tree_pe": "preorder", "anc_bias": True}])
def test_compiled_decode_tree_equals_eager_logits_and_grads_at_the_s9_bar(gates, over):
    """Mirrors `test_model_scmd.py::test_compile_model_really_compiles_and_moves_no_value_and_no_
    checkpoint_key` for the third entry point: Inductor really lowered a graph, the `-inf` pattern
    is identical, the finite logits AND the parameter gradients agree at `[S9]`'s pre-registered fp32
    bar, and `state_dict()` keys are untouched. Flex is off for the reason that test gives (Inductor's
    CPU backend does not lower it); the compiled-flex composition is the `gpu` test below."""
    from torch import _dynamo as dynamo

    from scmd.model.scmd import compile_model

    assert gates["S9"]["thresholds"]["impl_equiv_dtype"] == "fp32"
    bar = float(gates["S9"]["thresholds"]["impl_equiv_rel_err_max"])
    c = cfg(**over)
    bt, tb = enc_batch(c, real=5), tree_batch(c)

    def run(m: Scmd) -> tuple[Any, dict[str, Any]]:
        m.zero_grad(set_to_none=True)
        out = m.decode_tree(encode(m, bt, q_len=tb["canvas"].shape[1]), tb)
        fin = torch.isfinite(out)
        (out.masked_fill(~fin, 0.0) * tb["canvas_mask"].unsqueeze(-1)).square().mean().backward()
        return out.detach(), {k: p.grad.clone() for k, p in m.named_parameters()
                              if p.grad is not None}

    eager = Scmd(c)
    want, gw = run(eager)
    comp = Scmd(c)
    keys = list(comp.state_dict())
    before = int(dynamo.utils.counters["stats"]["unique_graphs"])
    compile_model(comp, mode="default")
    got, gg = run(comp)
    assert int(dynamo.utils.counters["stats"]["unique_graphs"]) > before, (
        "compile_model wrapped decode_tree without Inductor ever lowering a graph")
    fin = torch.isfinite(want)
    assert torch.equal(fin, torch.isfinite(got)), "the -inf output rules moved under compile"
    assert float((got[fin] - want[fin]).abs().max() / want[fin].abs().max()) < bar
    assert set(gg) == set(gw), "compile changed which parameters receive a gradient"
    for k in gw:
        scale = float(gw[k].abs().max())
        if scale > 0:
            assert float((gg[k] - gw[k]).abs().max()) / scale < bar, k
    assert list(comp.state_dict()) == keys


@pytest.mark.gpu
@pytest.mark.needs_accelerator
def test_on_cuda_compiled_flex_decode_tree_equals_dense_and_never_runs_the_unfused_path(
        gates, monkeypatch):
    """The composition the X-067 run uses — `compile_model` + the flex cross-attention BlockMask —
    on CUDA: logits equal the eager DENSE path at `[S9]`'s fp32 bar, the backward runs, and torch's
    unfused-flex warning (emitted on every eager `flex_attention` call) is never reached. And the
    A1 guard: an UNCOMPILED flex `decode_tree` under autograd on CUDA is refused by name."""
    import torch.nn.attention.flex_attention as fa

    if not torch.cuda.is_available():
        pytest.fail("gpu tier selected without CUDA")
    bar = float(gates["S9"]["thresholds"]["impl_equiv_rel_err_max"])
    # d/h >= 16: the fused flex kernel refuses a head dim below 16 (`cfg()`'s is 12)
    c = cfg(d=64, h=2)
    bt = {k: v.cuda() for k, v in enc_batch(c, real=5).items()}
    tb = {k: v.cuda() for k, v in tree_batch(c).items()}
    q = tb["canvas"].shape[1]
    dense_m = Scmd(c).cuda()
    with torch.no_grad():
        want = dense_m.decode_tree(encode(dense_m, bt, q_len=q), tb)
    eager_flex = Scmd(c).cuda().use_flex_cross_attention(True)
    with pytest.raises(RuntimeError, match="EAGER"):
        eager_flex.decode_tree(encode(eager_flex, bt, q_len=q), tb)
    from scmd.model.scmd import compile_model

    seen: list[str] = []
    real_warn = fa._warn_once
    monkeypatch.setattr(fa, "_warn_once", lambda warning_id, *a, **k: (
        seen.append(warning_id), real_warn(warning_id, *a, **k))[1])
    m = compile_model(Scmd(c).cuda().use_flex_cross_attention(True), mode="default")
    got = m.decode_tree(encode(m, bt, q_len=q), tb)
    got.masked_fill(~torch.isfinite(got), 0.0).square().mean().backward()
    assert "flex_attention_performance" not in seen, "an eager (unfused) flex call ran"
    got = got.detach()
    fin = torch.isfinite(want)
    assert torch.equal(fin, torch.isfinite(got))
    assert float((got[fin] - want[fin]).abs().max() / want[fin].abs().max()) < bar
