"""A6's sampler, end to end: an allocator example -> the collate -> sampled DV columns (D6, the l1
grammar mapped to declaration pointers) -> numbering DERIVED after decoding (`allocate`) -> Lean text
with a fresh canonical name per proof D-id (`decode2.decode_proof_dv`).

The first test drives the sampler with a FAKE model that knows the gold columns — so what is checked
is the machinery, not a model: the sampler must reproduce the gold exactly (which it can only do if
D6 and the confidence order let every use wait for its binder), and the decoder must turn it into
the expected text with the producer's own numbering. The second drives a real untrained
`small_v6_dv` at temperature 1: whatever it draws, D6 holds and the decode derives a valid numbering.

`unit` tier: CPU.
"""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import HOLE_ID, from_allocation  # noqa: E402

from scmd.common.schemas import EOS_ID, MASK_ID, N_SPECIAL, PAD_ID  # noqa: E402
from scmd.data.view.allocate import LocalOcc, Segment  # noqa: E402
from scmd.data.view.decode2 import decode_proof_dv, fresh_name  # noqa: E402
from scmd.data.view.standin import StandinTokenizer  # noqa: E402
from scmd.model.dv import DvLayout, proof_candidates  # noqa: E402
from scmd.model.dv_sample import DvSampler, DvSamplerConfig, dv_grammar  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.model.syntax import BAD, EOS, NAME, TEMPLATE, TRANSPARENT, ViewGrammar  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

V_OUT = 2560
SYMS = ["intro ", "\n  exact ", " ", ":", "∀", ",", "→", "theorem"]
NAMES = {100: (("s", "Foo"), ("s", "bar")), 200: (("s", "Baz"),), 7: (("s", "Main"), ("s", "thm"))}


def tok_id(sym: str) -> int:
    return N_SPECIAL + 1 + SYMS.index(sym)          # the stand-in: specials, ⟨self⟩, then symbols


def example():
    """context:0 ⟨200⟩ (stub) · slot:1 ⟨100⟩ : ∀ x , ⟨200⟩ x · target ∀ h : ⟨200⟩ , h ·
    proof `intro y\\n  exact ⟨100⟩ y h <eos>` (y a proof binder, h the statement's)."""
    t = tok_id
    segs = [Segment("context:0", 1, {0: 200}, (), head=200),
            Segment("slot:1", 7, {0: 100, 5: 200},
                    [LocalOcc(3, ("e", "x"), True, "term"), LocalOcc(6, ("e", "x"), False, "term")],
                    head=100),
            Segment("target", 6, {3: 200},
                    [LocalOcc(1, ("t", "h"), True, "hyp"), LocalOcc(5, ("t", "h"), False, "hyp")]),
            Segment("proof", 9, {3: 100},
                    [LocalOcc(1, ("p", "y"), True, "term"), LocalOcc(5, ("p", "y"), False, "term"),
                     LocalOcc(7, ("t", "h"), False, "hyp")])]
    toks = [[HOLE_ID],
            [HOLE_ID, t(":"), t("∀"), HOLE_ID, t(","), HOLE_ID, HOLE_ID],
            [t("∀"), HOLE_ID, t(":"), HOLE_ID, t(","), HOLE_ID],
            [t("intro "), HOLE_ID, t("\n  exact "), HOLE_ID, t(" "), HOLE_ID, t(" "), HOLE_ID, EOS_ID]]
    return from_allocation(segs, toks, ["stub", "gold"], proof_spans=[(14, 16), (16, 23)])


def static_grammar() -> ViewGrammar:
    kind = [TEMPLATE] * V_OUT
    for i in range(N_SPECIAL):
        kind[i] = BAD
    kind[PAD_ID], kind[EOS_ID] = TRANSPARENT, EOS
    kind[N_SPECIAL] = NAME                                # ⟨self⟩ stays a static name (P-1)
    return ViewGrammar.of(kind, [0] * V_OUT)


class GoldModel:
    """Knows each row's gold columns; scores them +12 and everything else 0, under the model's own
    training rule for the proof block (`proof_candidates`) and `<mask>` forbidden."""

    def __init__(self, gold: torch.Tensor):
        self.gold = gold

    def encode_dv(self, batch):
        class E:
            pooled = torch.zeros(batch["premise"].shape[0], batch["premise"].shape[1], 1)
            target_states = torch.zeros(batch["target"].shape[0], batch["target"].shape[1], 1)
        return E()

    def dv_layout(self, denc, ly):
        return DvLayout(V_OUT, int(denc.pooled.shape[1]), int(denc.target_states.shape[1]), int(ly))

    def decode_dv(self, denc, y):
        lay = self.dv_layout(denc, y.shape[1])
        lg = torch.zeros(*y.shape, lay.n_out)
        lg.scatter_(-1, self.gold.unsqueeze(-1), 12.0)
        lg[..., MASK_ID] = float("-inf")
        prf = lg[..., lay.proof_base:lay.alloc_base]
        prf.masked_fill_(~proof_candidates(y, lay, resolved_only=False), float("-inf"))
        return lg


def test_the_sampler_reproduces_the_gold_and_the_decoder_derives_the_numbering_and_the_text():
    ex = example()
    assert ex.dyn[14:] == [-1, 4, -1, 1, -1, 4, -1, 3, -1] and ex.k_pre == 4
    b = collate_dv([ex], v_out=V_OUT, ly=12, dynamic_size=2048)
    lay = DvLayout(*b["dv_layout"])
    s = DvSampler(DvSamplerConfig(steps=12)).sample(GoldModel(b["proof"]), b,
                                                    grammar=static_grammar())
    assert torch.equal(s.y, b["proof"]), (s.y, b["proof"])
    # D6, as the sampler committed it: the use of y (position 5) after its binder (position 1)
    assert int(s.resolved_at[0, 5]) > int(s.resolved_at[0, 1])
    assert s.layout == lay
    tok = StandinTokenizer(SYMS, frozen=True)
    out = decode_proof_dv(s.y[0].tolist(), example=ex, v_out=V_OUT, k=lay.k, lt=lay.lt, tok=tok,
                          name_parts=NAMES.__getitem__, target=7, stmt_names={3: "h"})
    y_name = fresh_name("term", 4)
    assert y_name == "x₄"
    assert out.text == f"intro {y_name}\n  exact _root_.Foo.bar {y_name} h"
    assert out.dyn == (-1, 4, -1, 1, -1, 4, -1, 3)     # derived after decoding = the producer's
    assert (out.k, out.k_pre) == (ex.k, ex.k_pre)
    assert [n[2:] for n in out.names] == [(4, "x₄"), (1, "_root_.Foo.bar"), (4, "x₄"), (3, "h")]


def test_the_grammar_maps_entity_placeholders_to_bad_and_every_dv_column_to_a_name():
    lay = DvLayout(V_OUT, 3, 6, 12)
    g = dv_grammar(static_grammar(), lay, entity_ids=[N_SPECIAL + 1])
    assert int(g.kind[N_SPECIAL + 1]) == BAD and int(g.kind[N_SPECIAL]) == NAME
    assert bool((g.kind[V_OUT:] == NAME).all()) and g.kind.shape[0] == lay.n_out


def test_a_fresh_name_avoids_the_statements_names():
    assert fresh_name("hyp", 12) == "h₁₂"
    assert fresh_name("hyp", 12, frozenset({"h₁₂"})) == "h₁₂'"
    assert fresh_name("type", 0) == "α₀"


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_an_untrained_model_samples_under_D6_and_every_draw_decodes_to_a_valid_numbering(seed):
    ex = example()
    b = collate_dv([ex], v_out=V_OUT, ly=12, dynamic_size=2048)
    m = build("small_v6_dv").eval()
    s = DvSampler(DvSamplerConfig(steps=6, temperature=1.0)).sample(
        m, b, grammar=static_grammar(), generator=torch.Generator().manual_seed(seed))
    lay = s.layout
    y = s.y[0]
    assert not bool((y == MASK_ID).any())
    at = s.resolved_at[0]
    for t, x in enumerate(y.tolist()):
        if lay.proof_base <= x < lay.alloc_base:
            q = x - lay.proof_base
            assert q < t and lay.alloc_base <= int(y[q]) < lay.n_out, "a use of a declaration"
            assert int(at[q]) < int(at[t]), "D6: the binder was committed in an EARLIER step"
    tok = StandinTokenizer(SYMS + [f"s{i}" for i in range(V_OUT)], frozen=True)
    out = decode_proof_dv(y.tolist(), example=ex, v_out=V_OUT, k=lay.k, lt=lay.lt, tok=tok,
                          name_parts=lambda c: NAMES.get(c, (("s", f"c{c}"),)), target=7)
    proof_ids = [d for d in out.dyn if d >= ex.k_pre]
    firsts = list(dict.fromkeys(proof_ids))
    assert firsts == list(range(ex.k_pre, out.k)), "DV4 on the derived numbering"
