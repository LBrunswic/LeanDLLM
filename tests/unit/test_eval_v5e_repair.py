"""X-073's flat repair driver on stubs: Lean is a fake syntax/kernel checker, the model a lookup table.

The view is the stand-in tokenizer (one id per symbol) through the real `decode2.decode_proof` with
offsets, the sampler is the real `ConfidenceSampler`, and the re-denoising is the real
`RepairLoop._round`. What is checked:
  * a candidate whose second tactic is wrong is cut there, its tail re-denoised, and verified;
  * every phase of a round is ONE `verify_fn` call over every live candidate of every target;
  * nothing before the cut moves (locality), and the decoder rows spent are recorded;
  * the named stops: no-clean-prefix (after backing off item by item), stalled, syntax-clean,
    error-before-items, rounds-exhausted;
  * `sample_kwargs` reach the sampler (a seeded generator makes two runs identical).

`unit` tier: CPU, no Lean, no `$data_root`.
"""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402
from scmd.data.view.assemble2 import IdLayout  # noqa: E402
from scmd.data.view.decode2 import decode_proof  # noqa: E402
from scmd.data.view.standin import StandinTokenizer  # noqa: E402
from scmd.eval.v5e_repair import (  # noqa: E402
    CheckResult,
    RepairJob,
    TailRepair,
    TailRepairError,
    cut_item,
    cut_text,
)
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402

TOK = StandinTokenizer(["by", "\n  ", "simp", "exact", " ", "h", "bad", "ring", "oops"])
V = len(TOK._sym)
K = 4
LAY = IdLayout(V, 0, K, 8)
LY = 12
I = TOK._id
GOOD = {"simp", "exact h", "ring", "refine ?_"}


def canvas(*syms: str) -> list[int]:
    ids = [I[s] for s in syms] + [EOS_ID]
    return ids + [PAD_ID] * (LY - len(ids))


GOLD = canvas("by", "\n  ", "simp", "\n  ", "exact", " ", "h")


class TableModel:
    """Bidirectional; at every position the logits favour `rows[step % len(rows)]`'s id — the
    'model' a repair re-denoises with. One row is a model that knows the gold."""

    class cfg:  # noqa: D106
        causal, ly, vocab_size, k_max = False, LY, V, K

    def __init__(self, *rows: list[int], strength: float = 8.0) -> None:
        self.rows = rows
        self.strength = strength
        self.calls = 0
        self.sample_calls = 0

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        self.calls += 1
        row = self.rows[self.sample_calls % len(self.rows)]
        logits = torch.zeros(y.shape[0], y.shape[1], V + K)
        logits[:, torch.arange(LY), torch.tensor(row)] = self.strength
        logits[..., MASK_ID] = float("-inf")
        return logits


class CountingSampler(ConfidenceSampler):
    """The real sampler; counts its calls so a model can change between rounds."""

    def __init__(self, model: TableModel, **kw) -> None:
        super().__init__(SamplerConfig(steps=LY, **kw))
        self.model = model
        self.kwargs_seen: list[dict] = []

    def sample(self, model, batch, **kw):
        self.kwargs_seen.append({k: v for k, v in kw.items() if k != "y_init"})
        out = super().sample(model, batch, **kw)
        self.model.sample_calls += 1
        return out


def batch_fn(k: int) -> dict:
    return {"target": torch.full((k, 3), 9), "target_mask": torch.ones(k, 3, dtype=torch.bool),
            "premise": torch.full((k, K, 2), 9), "premise_len": torch.full((k, K), 2),
            "premise_mask": torch.ones(k, K, dtype=torch.bool),
            "proof": torch.full((k, LY), MASK_ID)}


def decode_fn(ids):
    return decode_proof(ids, layout=LAY, tok=TOK, slot_consts=(), core=(), target=-1,
                        name_parts=lambda c: (("s", f"c{c}"),), offsets=True)


def items_of(text: str) -> tuple[tuple[int, int], ...]:
    """The fake syntax tree: a proof is `by` then one tactic per `\\n  `-line."""
    out, at = [], text.index("by") + 2
    for line in text[at:].split("\n  ")[1:]:
        s = text.index(line, at)
        out.append((s, s + len(line)))
        at = s + len(line)
    return tuple(out)


class FakeLean:
    """Syntax mode: the first tactic not in `GOOD` is the error; a cut is clean when every tactic
    before its `refine ?_` is good (unless the target is in `dirty_prefix`). Kernel mode: accepted
    iff the text is the gold's."""

    def __init__(self, gold_text: str, *, dirty_prefix=(), no_items=()) -> None:
        self.gold = gold_text
        self.dirty = set(dirty_prefix)
        self.no_items = set(no_items)
        self.calls: list[tuple[str, int]] = []

    def __call__(self, reqs):
        self.calls.append((reqs[0].mode, len(reqs)))
        out = []
        for r in reqs:
            if r.mode == "kernel":
                out.append(CheckResult(ok=r.text == self.gold, status="checked"))
                continue
            items = () if r.target in self.no_items else items_of(r.text)
            bad = [a for a, b in items if r.text[a:b] not in GOOD]
            if r.text.endswith("refine ?_"):
                clean = not bad and r.target not in self.dirty
                out.append(CheckResult(ok=False, only_hole_errors=clean,
                                       error_pos=None if clean else (bad[0] if bad else 0),
                                       items=items))
            elif r.target in self.no_items:
                out.append(CheckResult(ok=False, error_pos=0, items=()))
            else:
                out.append(CheckResult(ok=not bad, error_pos=bad[0] if bad else None, items=items))
        return out


def job(target: str, *cands: list[int], **kw) -> RepairJob:
    return RepairJob(target=target, draws=list(range(len(cands))), ids=torch.tensor(cands),
                     batch_fn=batch_fn, decode_fn=decode_fn, **kw)


GOLD_TEXT = decode_fn(GOLD).text


# ── the pieces ───────────────────────────────────────────────────────────────────────────────────
def test_the_cut_item_holds_or_precedes_the_error():
    items = ((4, 8), (11, 14), (17, 20))
    assert cut_item(12, items) == 1
    assert cut_item(15, items) == 1, "between items: the one before"
    assert cut_item(2, items) is None
    text = "by\n  simp\n  bad\n  oops"
    its = items_of(text)
    assert cut_text(text, its, 1) == "by\n  simp\n  refine ?_"


# ── the round ────────────────────────────────────────────────────────────────────────────────────
def test_a_wrong_second_tactic_is_cut_redenoised_and_verified():
    m = TableModel(GOLD)
    s = CountingSampler(m)
    bad = canvas("by", "\n  ", "simp", "\n  ", "bad")
    res = TailRepair(s).run(m, [job("t", bad)], FakeLean(GOLD_TEXT))
    (rec,) = res.records
    assert rec.verified and rec.reason == "verified" and rec.rounds == 1
    assert rec.cuts == [(1, GOLD_TEXT.index("exact"), 4)], "cut at the second item, token 4"
    assert rec.locality_ok == [True] and rec.texts == [GOLD_TEXT]
    assert rec.decoded_rows > 0
    assert res.as_dict()["locality_exact"] == 1.0


def test_every_phase_is_one_verifier_call_over_every_target():
    m = TableModel(GOLD)
    lean = FakeLean(GOLD_TEXT)
    jobs = [job("a", canvas("by", "\n  ", "simp", "\n  ", "bad"),
                canvas("by", "\n  ", "simp", "\n  ", "oops")),
            job("b", canvas("by", "\n  ", "bad", "\n  ", "simp"))]
    res = TailRepair(CountingSampler(m)).run(m, jobs, lean)
    assert [r.verified for r in res.records] == [True, True, True]
    assert lean.calls == [("syntax", 3), ("syntax", 3), ("kernel", 3)]
    assert res.as_dict()["lean_calls"] == {"syntax": 2, "kernel": 1}


def test_a_dirty_prefix_backs_off_item_by_item_and_stops():
    m = TableModel(GOLD)
    lean = FakeLean(GOLD_TEXT, dirty_prefix={"t"})
    res = TailRepair(CountingSampler(m)).run(m, [job("t", canvas("by", "\n  ", "simp", "\n  ",
                                                                    "bad"))], lean)
    (rec,) = res.records
    assert rec.reason == "no-clean-prefix" and rec.backoffs == 2 and rec.rounds == 0
    assert lean.calls == [("syntax", 1), ("syntax", 1), ("syntax", 1)]


def test_a_tail_that_comes_back_identical_stalls():
    bad = canvas("by", "\n  ", "simp", "\n  ", "bad")
    m = TableModel(bad)
    res = TailRepair(CountingSampler(m)).run(m, [job("t", bad)], FakeLean(GOLD_TEXT))
    assert res.records[0].reason == "stalled" and res.records[0].rounds == 1


def test_a_model_that_never_finds_the_proof_exhausts_its_rounds():
    m = TableModel(canvas("by", "\n  ", "simp", "\n  ", "oops"),
                   canvas("by", "\n  ", "simp", "\n  ", "bad"))
    res = TailRepair(CountingSampler(m), rounds=3).run(
        m, [job("t", canvas("by", "\n  ", "simp", "\n  ", "bad"))], FakeLean(GOLD_TEXT))
    (rec,) = res.records
    assert rec.reason == "rounds-exhausted" and rec.rounds == 3 and not rec.verified
    assert all(rec.locality_ok) and len(rec.cuts) == 3


def test_the_unlocalisable_stops_are_named():
    m = TableModel(GOLD)
    res = TailRepair(CountingSampler(m)).run(
        m, [job("clean", GOLD), job("noitems", canvas("by", "\n  ", "bad"))],
        FakeLean("never", no_items={"noitems"}))
    assert [r.reason for r in res.records] == ["syntax-clean", "error-before-items"]


def test_sample_kwargs_reach_the_sampler_and_a_seed_reproduces_the_repair():
    def once():
        m = TableModel(GOLD, strength=0.5)                 # flat enough that T > 0 matters
        s = CountingSampler(m, temperature=1.0, max_take_per_step=1)
        g = torch.Generator().manual_seed(4)
        res = TailRepair(s, rounds=2).run(
            m, [job("t", canvas("by", "\n  ", "simp", "\n  ", "bad"), sample_kwargs={"generator": g})],
            FakeLean(GOLD_TEXT))
        return res, s
    (a, sa), (b, _sb) = once(), once()
    assert all("generator" in kw for kw in sa.kwargs_seen) and sa.kwargs_seen
    assert [r.texts for r in a.records] == [r.texts for r in b.records]


def test_a_candidate_holding_mask_or_decoded_without_offsets_is_refused():
    m = TableModel(GOLD)
    with pytest.raises(TailRepairError, match="mask"):
        TailRepair(CountingSampler(m)).run(m, [job("t", [MASK_ID] * LY)], FakeLean(GOLD_TEXT))

    def plain(ids):
        return decode_proof(ids, layout=LAY, tok=TOK, slot_consts=(), core=(), target=-1,
                            name_parts=lambda c: (("s", "x"),))
    bad = canvas("by", "\n  ", "simp", "\n  ", "bad")
    j = RepairJob(target="t", draws=[0], ids=torch.tensor([bad]), batch_fn=batch_fn,
                  decode_fn=plain)
    with pytest.raises(TailRepairError, match="offsets"):
        TailRepair(CountingSampler(m)).run(m, [j], FakeLean(GOLD_TEXT))
