"""Per-load assembly of v5e examples (`scmd.data.view.assemble2`) over a hand-built `scmd-view/2` shard:
the id layout (design §4), Article 14 per arm, NC-17/NC-18, the context's independence of the proof
(NC-20), roles and handles in the batch (design §6)."""
from __future__ import annotations

import pytest

from scmd.data.view import roles as RL
from scmd.data.view.assemble2 import Arm, AssemblyError, V5eAssembler, collate_v5e, k_bucket
from scmd.data.view.shard2 import HOLE_ID as H_, ExampleRec, Shard2, ShardWriter, UniverseRec

V = 50          # a tokenizer of 50 ids; 7 = <unk>, 8 = <self>
SELF = 8


def _shard(tmp_path, n=24, w_extra=None, proof_variant=False, name="v"):
    w = ShardWriter(tmp_path / name)
    for i in range(n):
        target = 1000 + i
        gold = sorted({i % 10 + 1, (i + 3) % 10 + 1})
        if w_extra and i in w_extra:
            gold = sorted(set(gold) | set(w_extra[i]))
        w.add(ExampleRec(const_id=target, row=i, module=0, family=i % 2, alpha=bytes([i]) * 16,
                         target=[10, H_, 11, H_, 12], target_holes=[gold[0], 40 + i % 5],
                         proof=([13, H_, 30, 31, 14, H_, 15, H_] if proof_variant else [13, H_, 14, H_, 15, H_]),
                         proof_holes=[gold[0], gold[-1], target],
                         w=gold, spans=[0, 2, 2, 4], d1=[20 + i % 6, 21 + i % 6], trefs=[gold[0]]))
    uni = []
    for c in range(1, 31):
        uni.append(UniverseRec(const_id=c, view=[H_, 16, H_, 17], view_holes=[c, 40 + c % 7],
                               role=(RL.THEOREM if c < 20 else RL.DEFINITION), family=c % 2,
                               ncomp=int(c >= 20), comp=int(c >= 20), d1=[c + 1] if c < 30 else [],
                               trefs=[c + 1]))
    consts = {c: {"name": f"C{c}", "uid": f"{c:032x}", "module": "M", "package": "mathlib",
                  "role": RL.THEOREM, "kind": "thm"} for c in [*range(1, 60), *range(1000, 1000 + n)]}
    w.finish(uni, consts, ["Mathlib.M"], {"view": {"view_id": "t", "database_id": "d"},
                                          "tokenizer": {"tokenizer_id": "t"}, "stage": "symbols"})
    return Shard2(tmp_path / name, verify=True)


def _asm(shard, arm=Arm("none", ()), **kw):
    kw.setdefault("H", 512)
    return V5eAssembler(shard, arm, vocab_size=V, self_id=SELF, **kw)


def test_every_proof_hole_is_a_pointer_to_the_slot_showing_its_constant_or_self(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s)
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        holes = [int(x) for x in s.ex("proof_holes", i)]
        written = [x for x in a.proof if x >= V or x == SELF]
        assert len(written) == len(holes)
        for x, c in zip(written, holes):
            if c == a.const_id:
                assert x == SELF
            else:
                assert asm.ptr_base <= x < asm.ptr_base + len(a.slot_consts)
                assert a.slot_consts[x - asm.ptr_base] == c
        assert a.diag.get("write_set_missing", 0) == 0
        for c in s.ex("w", i):
            assert int(c) in a.slot_consts and a.tiers[a.slot_consts.index(int(c))] == "gold"


def test_reads_are_index_tokens_and_each_slot_begins_with_its_own_handle(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s)
    a = asm.assemble(3, seed=1, epoch=2)
    for x in a.target:
        assert x < V or asm.idx_base <= x < asm.idx_base + 512
    for j, toks in enumerate(a.premises):
        assert toks[0] == asm.idx_base + a.slot_handle[j]
        assert all(t < V or asm.idx_base <= t <= asm.overflow_id for t in toks)
    assert len(set(a.slot_handle)) == len(a.slot_handle)


def test_a_core_constant_is_a_core_token_everywhere_and_never_a_slot(tmp_path):
    s = _shard(tmp_path)
    core_c = 4                                  # gold of examples 3 and 1 (i % 10 + 1, (i + 3) % 10 + 1)
    asm = _asm(s, Arm("top1", (core_c,)))
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        assert core_c not in a.slot_consts
        holes = [int(x) for x in s.ex("proof_holes", i)]
        written = [x for x in a.proof if x >= V or x == SELF]
        for x, c in zip(written, holes):
            if c == core_c:
                assert x == V                   # the arm's first (only) core token
        assert asm.ptr_base == V + 1


def test_nc18_overflow_never_takes_a_shown_constant(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s, H=16, k_max=16, buckets=(16,), c_max=4)
    overflowed = 0
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        overflowed += a.diag.get("overflow", 0) > 0
        assert a.diag.get("anon_on_shown_constant", 0) == 0
        assert all(t != asm.overflow_id for toks in a.premises for t in toks[:1])
    assert overflowed                     # the pool of 16 is exceeded, and only unshown constants pay


def test_an_assembler_with_fewer_handles_than_slots_is_refused(tmp_path):
    """`k_max > H` is refused at construction: a slot with no index handle could not open with its
    own handle (WP-M X2-05). H == k_max is the smallest pool that gives every slot one."""
    s = _shard(tmp_path)
    with pytest.raises(AssemblyError, match="k_max 32 > H 16: a slot would have no handle"):
        _asm(s, H=16, k_max=32, buckets=(16, 32))
    asm = _asm(s, H=16, k_max=16, buckets=(16,))
    assert (asm.H, asm.k_max) == (16, 16)


def test_a_load_is_a_pure_function_of_seed_epoch_and_example_and_epochs_differ(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s)
    a1, a2 = asm.assemble(5, seed=0, epoch=1), asm.assemble(5, seed=0, epoch=1)
    assert (a1.target, a1.proof, a1.slot_consts, a1.slot_handle) == (a2.target, a2.proof, a2.slot_consts,
                                                                      a2.slot_handle)
    b = asm.assemble(5, seed=0, epoch=2)
    assert (b.slot_handle, b.slot_consts) != (a1.slot_handle, a1.slot_consts)


def test_strict_assembly_refuses_a_gold_constant_with_no_slot_view(tmp_path):
    s = _shard(tmp_path, w_extra={2: [55]})
    with pytest.raises(AssemblyError):
        _asm(s).assemble(2, seed=0, epoch=0)


def test_context_comes_from_the_target_and_base_alone(tmp_path):
    """NC-20 at assembly: two shards whose proofs differ (the same write-set) assemble the same
    context for every example, and the context never repeats a BASE row."""
    s1 = _shard(tmp_path, name="a")
    s2 = _shard(tmp_path, proof_variant=True, name="b")
    a1, a2 = _asm(s1), _asm(s2)
    for i in range(len(s1)):
        x, y = a1.assemble(i, seed=0, epoch=0), a2.assemble(i, seed=0, epoch=0)
        assert x.proof != y.proof
        cx = [c for c, t in zip(x.slot_consts, x.tiers) if t == "context"]
        cy = [c for c, t in zip(y.slot_consts, y.tiers) if t == "context"]
        assert cx == cy and cx
        assert not set(cx) & {c for c, t in zip(x.slot_consts, x.tiers) if t != "context"}


def test_the_batch_carries_roles_and_handles_padded_as_the_model_reads_them(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s)
    batch = [asm.assemble(i, seed=0, epoch=0) for i in range(4)]
    b = collate_v5e(batch, lt=8, ly=8, lp=4)
    K = max(a.k for a in batch)
    assert b["premise"].shape == (4, K, 4) and b["premise_role"].shape == (4, K)
    for r, a in enumerate(batch):
        n = len(a.premises)
        assert (b["premise_role"][r, :n] >= RL.THEOREM).all() and (b["premise_role"][r, n:] == RL.PAD).all()
        assert (b["slot_handle"][r, n:] == -1).all() and list(b["slot_handle"][r, :n]) == a.slot_handle
        assert b["premise_mask"][r].sum() == n
    assert k_bucket(17, (16, 32, 64, 128)) == 32


# ---- the batch the model reads (`doc/v5e-model-2026-10-04.md` §7, on corpus/v5e) --------------

def _batch(tmp_path, arm=Arm("none", ())):
    s = _shard(tmp_path)
    asm = _asm(s, arm)
    batch = [asm.assemble(i, seed=0, epoch=0) for i in range(6)]
    return asm, collate_v5e(batch, lt=8, ly=12, lp=6, layout=asm.layout)


def test_a_collated_batch_meets_the_models_value_rules(tmp_path):
    from scmd.data.view.assemble2 import check_v5e_batch
    import numpy as np
    for arm in (Arm("none", ()), Arm("one", (4,))):
        asm, b = _batch(tmp_path / arm.name, arm)
        check_v5e_batch(b, asm.layout)
        for key in ("target", "premise", "proof", "slot_handle", "premise_role", "premise_len"):
            assert b[key].dtype == np.int64, key
        lay = asm.layout
        assert lay.v_out == V + arm.n_core and lay.index_base == lay.v_out + 128
        assert lay.overflow_id == lay.index_base + 512


@pytest.mark.parametrize("breach", ["pointer_in_target", "index_in_proof", "overflow_in_proof",
                                    "pointer_past_real_slots", "handle_twice", "pad_role", "slot_opening",
                                    "pointer_in_slot"])
def test_each_value_rule_is_enforced(tmp_path, breach):
    from scmd.data.view.assemble2 import BatchContractError, check_v5e_batch
    asm, b = _batch(tmp_path)
    lay = asm.layout
    n_real = int(b["premise_mask"][0].sum())
    if breach == "pointer_in_target":
        b["target"][0, 0] = lay.v_out
    elif breach == "index_in_proof":
        b["proof"][0, 0] = lay.index_base
    elif breach == "overflow_in_proof":
        b["proof"][0, 0] = lay.overflow_id
    elif breach == "pointer_past_real_slots":
        b["proof"][0, 0] = lay.v_out + n_real
    elif breach == "handle_twice":
        b["slot_handle"][0, 1] = b["slot_handle"][0, 0]
    elif breach == "pad_role":
        b["premise_role"][0, n_real] = 3
    elif breach == "slot_opening":
        b["premise"][0, 0, 0] = 9
    elif breach == "pointer_in_slot":
        b["premise"][0, 0, 1] = lay.v_out
    with pytest.raises(BatchContractError):
        check_v5e_batch(b, lay)


def test_a_proof_decodes_by_name_and_an_index_id_in_a_proof_raises(tmp_path):
    from scmd.data.view.decode2 import decode_proof
    from scmd.data.view.standin import StandinTokenizer
    from scmd.tok.render import PointerError
    tok = StandinTokenizer([f"s{i}" for i in range(V - 9)])
    assert tok.vocab_size == V and tok.self_id == SELF
    s = _shard(tmp_path)
    asm = _asm(s, Arm("one", (4,)))
    parts = lambda c: (("s", "Ns"), ("s", f"c{c}"))
    a = asm.assemble(3, seed=0, epoch=0)
    d = decode_proof(a.proof, layout=asm.layout, tok=tok, slot_consts=a.slot_consts, core=(4,),
                     target=a.const_id, name_parts=parts)
    holes = [int(x) for x in s.ex("proof_holes", 3)]
    assert [c for _, _, c, _ in d.names] == holes
    assert {how for *_, how in d.names} <= {"pointer", "core", "self"}
    assert d.names[-1][3] == "self" and d.text.endswith(f"c{a.const_id}")
    for st, en, c, how in d.names:
        if how != "self":
            assert d.text[st:en] == f"_root_.Ns.c{c}"
    with pytest.raises(PointerError):
        decode_proof([asm.layout.index_base], layout=asm.layout, tok=tok, slot_consts=a.slot_consts,
                     core=(4,), target=a.const_id, name_parts=parts)


def test_the_target_first_cutoff_is_a_switch_and_shows_the_targets_references_first(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s, cutoff="p5", c_max=3)
    for i in range(6):
        a = asm.assemble(i, seed=0, epoch=0)
        ctx = [c for c, t in zip(a.slot_consts, a.tiers) if t == "context"]
        assert len(ctx) <= 3
        assert not set(ctx) & {c for c, t in zip(a.slot_consts, a.tiers) if t != "context"}
    with pytest.raises(AssemblyError):
        _asm(s, cutoff="nearest")


@pytest.mark.parametrize("strata", ["role_len", "role_len_refs", "role_family_len"])
def test_each_stratification_assembles_and_unknown_ones_are_refused(tmp_path, strata):
    s = _shard(tmp_path)
    asm = _asm(s, strata=strata)
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        assert a.diag.get("write_set_missing", 0) == 0 and a.diag["distractors"] >= 1
    if strata == "role_family_len":
        assert {k[0] for k in asm._stratum.values()} >= {2 * 2 + 0, 2 * 2 + 1}     # theorems of both families
    with pytest.raises(AssemblyError):
        _asm(s, strata="by_name")


def test_a_loads_plan_gives_its_k_and_assembly_from_the_plan_is_the_same_load(tmp_path):
    """`plan` is steps 1-5 (what is shown, in which order, K); `k_of` reads K off it without filling
    a stream; `assemble(..., plan=p)` realises exactly the load `assemble` alone would, and refuses
    another load's plan."""
    from scmd.data.view.assemble2 import AssemblyError
    s = _shard(tmp_path)
    asm = _asm(s, Arm("one", (4,)))
    for i in range(len(s)):
        for seed, epoch in ((0, 0), (5, 3)):
            p = asm.plan(i, seed=seed, epoch=epoch)
            assert asm.k_of(i, seed=seed, epoch=epoch) == p.k
            a, b = asm.assemble(i, seed=seed, epoch=epoch), asm.assemble(i, seed=seed, epoch=epoch, plan=p)
            assert (a.k, a.slot_consts, a.tiers, a.target, a.premises, a.proof, a.slot_handle, a.diag) == \
                   (b.k, b.slot_consts, b.tiers, b.target, b.premises, b.proof, b.slot_handle, b.diag)
            assert a.k == p.k and tuple(a.slot_consts) == p.slots and tuple(a.tiers) == p.tiers
    with pytest.raises(AssemblyError, match="plan"):
        asm.assemble(1, seed=0, epoch=0, plan=asm.plan(2, seed=0, epoch=0))
    with pytest.raises(AssemblyError, match="plan"):
        asm.assemble(1, seed=0, epoch=1, plan=asm.plan(1, seed=0, epoch=0))


def test_every_cut_stream_is_marked_per_example_and_counted(tmp_path):
    """Nothing is cut silently: `truncated` counts per batch, and `target_cut`, `proof_cut`,
    `premise_cut` mark each cut stream, with `premise_full_len` its length before the cut."""
    import numpy as np
    s = _shard(tmp_path)
    asm = _asm(s)
    batch = [asm.assemble(i, seed=0, epoch=0) for i in range(6)]
    b = collate_v5e(batch, lt=4, ly=5, lp=3, layout=asm.layout)
    for r, a in enumerate(batch):
        assert b["target_cut"][r] == (len(a.target) > 4) and b["proof_cut"][r] == (len(a.proof) > 5)
        for j, toks in enumerate(a.premises):
            assert b["premise_cut"][r, j] == (len(toks) > 3) and b["premise_full_len"][r, j] == len(toks)
        assert not b["premise_cut"][r, len(a.premises):].any()
    assert b["truncated"].get("slot", 0) == int(b["premise_cut"].sum()) > 0
    assert b["truncated"].get("target", 0) == int(b["target_cut"].sum())
    assert b["truncated"].get("proof", 0) == int(b["proof_cut"].sum())
    assert b["premise_cut"].dtype == np.bool_ and b["premise_full_len"].dtype == np.int64


def test_a_name_that_resolves_to_itself_is_written_bare_and_an_ambiguous_one_keeps_root(tmp_path):
    """`decode2.bare_resolver`: `_root_.N` becomes `N` only where no active namespace `ns` has a
    constant `ns.N` (the [S43e] oracle's `intro _root_.rfl`, 2026-10-05)."""
    from scmd.data.view.decode2 import bare_resolver, decode_proof
    from scmd.data.view.standin import StandinTokenizer
    tok = StandinTokenizer([f"s{i}" for i in range(V - 9)])
    s = _shard(tmp_path)
    asm = _asm(s, Arm("one", (4,)))
    parts = lambda c: (("s", "Ns"), ("s", f"c{c}"))
    a = asm.assemble(3, seed=0, epoch=0)
    holes = [int(x) for x in s.ex("proof_holes", 3)]
    shadowed = f"Ns.c{holes[0]}"
    names = {f"Open.{shadowed}"}                    # `Open.Ns.c…` exists: `Ns.c…` is ambiguous under `open Open`
    bare = bare_resolver(names.__contains__, ["Open", "Other"])
    assert not bare(shadowed) and bare("Ns.c999")
    d = decode_proof(a.proof, layout=asm.layout, tok=tok, slot_consts=a.slot_consts, core=(4,),
                     target=a.const_id, name_parts=parts, bare=bare)
    for st, en, c, how in d.names:
        if how != "self":
            want = f"_root_.Ns.c{c}" if f"Ns.c{c}" == shadowed else f"Ns.c{c}"
            assert d.text[st:en] == want
    assert bare_resolver(names.__contains__, [])(shadowed)      # no active namespace: bare is safe
