"""X-063: the view decoder's hole grammar as a sampler constraint (`scmd.model.syntax`), CPU.

On a synthetic cst-style layout — real `Alphabet` / merge views, templates of arity 0..3, locals,
`⟨self⟩`, a core list with a missing constant, and a slot axis wider than the example's real slots:
  * the grammar is the decoder's: `ViewGrammar.accepts` agrees with `ids_to_symbols` (plus
    `decode_proof`'s name check) on random streams, both ways;
  * under a random-logit model, every l1 draw decodes, at one step (every take in one settle), at
    a few steps and at one take per step — while the same model unconstrained fails most draws;
  * a hole only ever receives a NAME id, and `<eos>` is never committed with a hole open, even when
    the model wants exactly that;
  * `grammar=None` and `DrawConfig(syntax="off")` are no-ops, bitwise.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402
from scmd.model.syntax import NAME, TEMPLATE, ViewGrammar  # noqa: E402
from scmd.tok.cst.decode import DecodeError, ids_to_symbols  # noqa: E402
from scmd.tok.cst.encode import NAME_CHAR, Alphabet  # noqa: E402
from scmd.tok.render import DROPPED, split_at_eos  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

SPECIALS = ["<pad>", "<mask>", "<target>", "<base>", "<premise>", "<proof>", "<eos>", "<unk>"]
# ids 8 ⟨self⟩, 9-10 locals, 11-13 plain symbols; then four merged tokens of arity 0..3
KEYS = SPECIALS + ["⟨self⟩", "xa", "xb", "s+", "s(", "s)"]
LT, LP, LY, K_AXIS = 4, 3, 24, 5


class Tok:
    def __init__(self) -> None:
        self.alphabet = Alphabet(list(KEYS), 8)
        ch = self.alphabet.char
        self.token_view = list(ch) + [ch[11] + ch[12], ch[12] + NAME_CHAR + ch[13],
                                      NAME_CHAR + ch[11] + NAME_CHAR, NAME_CHAR * 3]
        self.self_id = 8


TOK = Tok()
V = len(TOK.token_view)           # 18
N_CORE = 2
CORE = [101, None]                # core id V+1 names a constant this view does not have


class Layout:
    vocab_size = V
    v_out = V + N_CORE


SLOTS = [201, 202, 203]           # 3 real slots on a 5-wide slot axis
N_IDS = V + N_CORE + K_AXIS
GRAMMAR = D.view_grammar(TOK, Layout, SLOTS, CORE)


def decodes(ids) -> bool:
    """`decode_proof`'s acceptance, by the decoder's own code: cut, drop, parse, name the slots."""
    seq = [x for x in split_at_eos(list(ids)) if x not in DROPPED]
    try:
        _keys, slots = ids_to_symbols(seq, TOK.alphabet, TOK.token_view, TOK.self_id)
    except DecodeError:
        return False
    for j in slots:
        x = seq[j]
        if x == TOK.self_id or (V <= x < Layout.v_out and CORE[x - V] is not None):
            continue
        if Layout.v_out <= x < Layout.v_out + len(SLOTS):
            continue
        return False
    return True


def fillers(ids) -> list[int]:
    """The ids that sit in a hole, read left to right."""
    out, s = [], 0
    for x in split_at_eos(list(ids)):
        if x in DROPPED:
            continue
        if s:
            out.append(x)
            s -= 1
        elif 0 <= x < V and x != TOK.self_id and not (x < len(KEYS) and KEYS[x][0] == "x"):
            s = TOK.token_view[x].count(NAME_CHAR)
    return out


def test_the_grammar_table_is_the_decoder_s():
    kind, ar = GRAMMAR.kind.tolist(), GRAMMAR.arity.tolist()
    assert ar[V - 4:V] == [0, 1, 2, 3] and all(kind[i] == TEMPLATE for i in range(V - 4, V))
    assert [kind[i] for i in (8, 9, 10)] == [NAME] * 3
    assert kind[V] == NAME and kind[V + 1] != NAME                  # the missing core constant
    assert [kind[Layout.v_out + j] == NAME for j in range(3)] == [True] * 3
    assert GRAMMAR.kind.shape[0] == Layout.v_out + len(SLOTS)        # slots 3, 4 are past the table


def test_accepts_agrees_with_the_decoder_on_random_streams():
    rng = random.Random(0)
    # `<mask>` is the one id where l1 is deliberately STRICTER than the decoder (which drops it):
    # a committed `<mask>` would read as still-masked to `carry_over_unmask`, so l1 forbids it.
    pool = [i for i in range(N_IDS) if i != MASK_ID]
    weights = [3 if i in (PAD_ID, EOS_ID) else 1 for i in pool]
    agree = n_ok = 0
    for _ in range(6000):
        ids = rng.choices(pool, weights, k=rng.randint(0, 12))
        a, b = GRAMMAR.accepts(ids), decodes(ids)
        assert a == b, ids
        agree += 1
        n_ok += a
    assert 300 < n_ok < 5700        # both verdicts exercised


class RandomModel:
    """Fresh random logits on every decoder pass: a model with no idea of the grammar."""

    class cfg:
        causal, ly, vocab_size, k_max = False, LY, V, K_AXIS

    def __init__(self, seed: int, bias=None) -> None:
        self.g = torch.Generator().manual_seed(seed)
        self.bias = bias

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        lg = torch.randn((y.shape[0], LY, N_IDS), generator=self.g) * 2.0
        lg[..., MASK_ID] = float("-inf")
        lg[..., PAD_ID] -= 1.0
        if self.bias is not None:
            lg = lg + self.bias
        return lg


def batch(b: int) -> dict:
    return {"target": torch.randint(9, V, (b, LT)), "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(9, V, (b, K_AXIS, LP)),
            "premise_len": torch.full((b, K_AXIS), LP),
            "premise_mask": torch.ones(b, K_AXIS, dtype=torch.bool),
            "proof": torch.full((b, LY), PAD_ID, dtype=torch.long)}


def draw(steps: int, *, grammar, seed: int = 1, b: int = 32, temperature: float = 1.0, **kw):
    s = ConfidenceSampler(SamplerConfig(steps=steps, temperature=temperature, **kw))
    gen = torch.Generator().manual_seed(seed)
    return s.sample(RandomModel(seed), batch(b), generator=gen, grammar=grammar)


@pytest.mark.parametrize("steps", [1, 4, LY])
def test_every_l1_draw_decodes_where_unconstrained_draws_mostly_do_not(steps):
    for seed in range(3):
        off = draw(steps, grammar=None, seed=seed).y.tolist()
        on = draw(steps, grammar=GRAMMAR, seed=seed)
        assert all(decodes(r) for r in on.y.tolist()), [r for r in on.y.tolist() if not decodes(r)][:2]
        assert sum(decodes(r) for r in off) < len(off) // 2
        if steps == 1:
            # every take lands in one step: `settle` must have re-drawn jointly illegal takes
            assert on.grammar_redrawn > 0


def test_greedy_and_truncated_draws_are_constrained_too():
    for kw in ({"temperature": 0.0}, {"top_k": 3}, {"top_p": 0.5}, {"pad_draw_policy": "greedy"}):
        on = draw(4, grammar=GRAMMAR, **kw)
        assert all(decodes(r) for r in on.y.tolist()), kw


def test_a_hole_only_ever_receives_a_name():
    kind = GRAMMAR.kind.tolist()
    seen = 0
    for seed in range(4):
        for r in draw(3, grammar=GRAMMAR, seed=seed).y.tolist():
            for x in fillers(r):
                assert 0 <= x < len(kind) and kind[x] == NAME, (r, x)
                seen += 1
    assert seen > 50


def test_eos_cannot_close_a_proof_with_a_hole_open_even_when_the_model_wants_it():
    """The model is sure of a 3-hole template at 0 and of `<eos>` at 2: unconstrained, the proof is
    'template short of a filler at the end'; constrained, it is not."""
    bias = torch.zeros(LY, N_IDS)
    bias[0, V - 1] = 40.0          # arity 3
    bias[2, EOS_ID] = 40.0
    bias[3:, PAD_ID] = 30.0

    def run(g):
        s = ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0))
        return s.sample(RandomModel(3, bias), batch(16), generator=torch.Generator().manual_seed(3),
                        grammar=g).y

    off = run(None)
    assert bool((off[:, 0] == V - 1).all()) and not any(decodes(r) for r in off.tolist())
    on = run(GRAMMAR)
    assert all(decodes(r) for r in on.tolist())
    for r in on.tolist():
        if r[0] == V - 1:
            cut = split_at_eos(r)
            assert len([x for x in cut if x not in DROPPED]) >= 4


def test_none_is_bitwise_the_shipped_sampler():
    a = ConfidenceSampler(SamplerConfig(steps=4, temperature=0.7)).sample(
        RandomModel(9), batch(8), generator=torch.Generator().manual_seed(9))
    b = draw(4, grammar=None, seed=9, b=8, temperature=0.7)
    assert torch.equal(a.y, b.y) and b.grammar_redrawn == 0


def test_drawconfig_off_keeps_the_manifest_shape_and_refuses_a_typo():
    assert "syntax" not in D.DrawConfig().as_dict()
    assert D.DrawConfig(syntax="l1").as_dict()["syntax"] == "l1"
    with pytest.raises(D.DrawError):
        D.DrawConfig(syntax="L1")


def test_the_scans_on_a_hand_canvas():
    M = -1
    T2, T1 = V - 2, V - 3
    #        0   1   2   3   4   5
    y = [T2, M, M, T1, M, M]
    yt = torch.tensor([[MASK_ID if v == M else v for v in y]])
    masked = torch.tensor([[v == M for v in y]])
    m, bn, live = GRAMMAR.scan(yt, masked)
    assert m.tolist() == [[0, 2, 1, 0, 1, 0]]
    assert bn.tolist() == [[2, 1, 0, 2, 1, 0]]
    ok = GRAMMAR.allowed(yt, masked, N_IDS)
    kind = GRAMMAR.kind
    names = set(torch.nonzero(kind == NAME).flatten().tolist())
    # 1 and 2 are T2's holes with no room to spare: names only. 4 is T1's hole with one masked
    # position after it, so `<pad>` there is legal too (5 then fills the hole).
    for p in (1, 2):
        assert set(torch.nonzero(ok[0, p]).flatten().tolist()) == names
    assert set(torch.nonzero(ok[0, 4]).flatten().tolist()) == names | {PAD_ID}
    assert bool(ok[0, 5, EOS_ID]) and bool(ok[0, 5, V - 4]) and not bool(ok[0, 5, V - 3])


def test_allowed_at_is_allowed_at_one_position_bitwise():
    """`ViewGrammar.allowed_at` (the code-tree sampler's escape leaves ask about ONE position) is
    `allowed` gathered there — the same rule (`_ok`), on random partial canvases."""
    g = torch.Generator().manual_seed(5)
    for _ in range(40):
        b, L = 3, int(torch.randint(1, 12, (1,), generator=g))
        y = torch.randint(0, N_IDS, (b, L), generator=g)
        masked = torch.rand(b, L, generator=g) < 0.5
        y = torch.where(masked, torch.full_like(y, MASK_ID), y)
        pos = torch.randint(0, L, (b,), generator=g)
        full = GRAMMAR.allowed(y, masked, N_IDS)
        assert torch.equal(GRAMMAR.allowed_at(y, masked, pos, N_IDS), full[torch.arange(b), pos])
