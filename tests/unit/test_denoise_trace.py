"""The trace artifact and the page it draws, named after the failures each test excludes.

The failures worth a test here are the ones that produce a PICTURE rather than an exception. A
heatmap has no units on it and an animation has no axis, so a trajectory rendered from a field that
changed meaning, or a pointer rendered as the randomised name the model read rather than the real
constant Lean resolves, looks exactly as convincing as a correct one.
"""

from __future__ import annotations

import json

import pytest
import torch

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID
from scmd.eval.trace import (
    SCHEMA,
    ExampleTrace,
    TokenCell,
    TraceError,
    build_artifact,
    token_text,
    trace_batch,
)
from scmd.model.cli import synthetic_batch
from scmd.model.sample import ConfidenceSampler, SamplerConfig
from scmd.model.scmd import build
from scmd.report.denoise import RenderError, render

V = 2048


class _Tok:
    """A decoder over a toy id space, for the same reason `test_eval_harness` has one: these tests
    are about the trace's own logic and loading a 16k-merge BPE per test would spend the `unit`
    tier's budget on a component S4/S5 already pin."""

    WORDS = {MASK_ID: "<mask>", PAD_ID: "<pad>", EOS_ID: "<eos>", 10: "▁exact", 11: "▁simp",
             12: "↵2", 13: "▁rfl"}

    def id_to_token(self, i):
        return self.WORDS.get(int(i), f"t{int(i)}")

    def decode_codec(self, ids):
        return "".join(self.WORDS.get(int(i), "?").replace("▁", " ") for i in ids)


class _Spec:
    def __init__(self, decl="Scmd.t", base=("Nat.add_comm", "Nat.mul_comm"),
                 slots=("scmd_lemma_3", "scmd_lemma_9")):
        self.decl = decl
        self.base_names = tuple(base)
        self.slot_names = tuple(slots)
        self.gold_deps = ()
        self.context = {}


class _Assembled:
    def __init__(self, k=2):
        self.k = k
        self.tiers = ["gold"] + ["retrieval_hard"] * (k - 1)
        self.slot_of = [0]


def _model_and_batch(examples=2, seed=0):
    torch.manual_seed(seed)
    m = build("perm")
    m.eval()
    b = synthetic_batch(m.cfg, examples=examples, seed=seed)
    b["proof"] = b.pop("y_noisy")
    b["proof_mask"] = torch.ones_like(b["proof"], dtype=torch.bool)
    return m, b


# ══ the trajectory identity ══════════════════════════════════════════════════════════════════════
def test_tracing_does_not_change_the_trajectory_it_traces():
    """`trace=True` must be an observation, not an intervention.

    The whole artifact is a picture of what the R4 gate's own sampler does. If turning the recorder
    on moved a single finalisation, every frame would be of a trajectory that the ungated path never
    takes — and nothing downstream would show it, because there is no second trajectory to compare
    against.
    """
    m, b = _model_and_batch()
    s = ConfidenceSampler(SamplerConfig(steps=8))
    bare, traced = s.sample(m, b), s.sample(m, b, trace=True)
    assert torch.equal(bare.y, traced.y)
    assert torch.equal(bare.resolved_at, traced.resolved_at)
    assert (bare.would_revise, bare.forced) == (traced.would_revise, traced.forced)
    assert bare.confidence_at is None and bare.trace == ()


def test_the_frames_reconstruct_from_resolved_at_alone():
    """§6's reverse process is ABSORBING, which is why no frame is stored.

    `take` is a subset of `masked` and `masked` only ever shrinks, so a resolved position is never
    written twice. The consequence the artifact depends on: `frame(s)[i] = y[i] if 0 < step[i] <= s
    else <mask>`. If that identity broke, the animation would be a plausible-looking fiction — every
    frame would still render, and each would show a token at a position the sampler had not yet
    decided.
    """
    m, b = _model_and_batch()
    out = ConfidenceSampler(SamplerConfig(steps=6)).sample(m, b, trace=True)

    # Nothing is left masked, and nothing claims a step past the budget.
    assert int((out.resolved_at == 0).sum()) == 0
    assert int(out.resolved_at.max()) <= out.steps_taken
    # Every position is finalised exactly once: the per-step counts partition the block.
    per_example = [sum(r.taken[i] for r in out.trace) for i in range(out.batch)]
    assert per_example == [out.y.shape[1]] * out.batch
    # `remaining` is monotone non-increasing and ends at zero.
    for i in range(out.batch):
        rem = [r.remaining[i] for r in out.trace]
        assert rem == sorted(rem, reverse=True)
        assert rem[-1] == 0


def test_confidence_is_recorded_at_finalisation_not_at_the_end():
    """The end of a trajectory has no confidence, and a field that reported one would be a lie.

    `carry_over_unmask` collapses every resolved position onto its observed id — probability 1 by
    construction — so a confidence read after the loop is a measurement of the constraint rather
    than of the model. Recording at the moment of `take` is the only reading with content, and the
    tell that it happened is that the values are not all 1.0.
    """
    m, b = _model_and_batch()
    out = ConfidenceSampler(SamplerConfig(steps=6)).sample(m, b, trace=True)
    c = out.confidence_at
    assert c is not None and c.shape == out.y.shape
    assert float(c.min()) > 0.0
    assert float(c.max()) < 1.0, "every position at confidence 1.0 means carry-over was read back"


# ══ the cells ════════════════════════════════════════════════════════════════════════════════════
def test_a_pointer_renders_the_real_constant_not_the_name_the_model_read():
    """The single most misleading thing this file could do.

    §8b randomises every slot name, so `slot_names[k]` is `scmd_lemma_3` and `base_names[k]` is
    `Nat.add_comm`. Rendering the former would make every correct premise selection look like a
    hallucinated identifier — a page that reads as "the model invents lemma names" when the model
    did exactly the right thing. It is the same substitution `render_candidate`'s docstring calls
    the most damaging mistake available in the harness.
    """
    txt = token_text(V + 1, ("Nat.add_comm", "Nat.mul_comm"), V, tokenizer=_Tok())
    assert "Nat.mul_comm" in txt and "scmd_lemma" not in txt
    # An out-of-range slot is marked, not silently rendered as slot 0.
    assert "?" in token_text(V + 9, ("Nat.add_comm",), V, tokenizer=_Tok())


def test_the_live_region_matches_what_render_proof_keeps():
    """The corpus writes NO `<eos>`, and the first version of `gold_len` did not know that.

    `EOS_ID` exists in `schemas.py` and nothing under `scmd/data/` ever emits it: a shard's proof
    block is the proof followed by `<pad>` to `Ly`. So `split_at_eos` is a no-op on every real
    example and "everything before the first `<eos>`" returns the whole 384-token block — which is
    the scoring window collapsing to the artifact its own docstring warns about. Measured on the
    first real trace: all six targets reported `gold_len` 384 against true proof lengths of 4 to 58.

    This pins the region against `render_proof`'s own `DROPPED` set rather than against a second
    opinion about terminators.
    """
    from scmd.tok.render import DROPPED, render_proof

    assert frozenset({PAD_ID, MASK_ID}) == DROPPED
    ids = [10, V + 0, 11] + [PAD_ID] * 20
    e = ExampleTrace(decl="t", draw=0, k=1, tokens=[
        TokenCell(pos=p, id=i, text="", step=1, conf=0.5, gold=i, gold_text="")
        for p, i in enumerate(ids)])
    assert e.gold_len == 3 == e.pred_len
    # …and that is exactly the count of ids `render_proof` did not drop.
    kept = [i for i in ids if i not in DROPPED]
    assert len(kept) == 3
    assert render_proof(ids, ("Nat.add_comm",), V, tokenizer=_Tok())

    # An `<eos>` the MODEL emits still cuts, even though the corpus never taught it to.
    with_eos = [10, EOS_ID, 11, 12]
    e2 = ExampleTrace(decl="t", draw=0, k=1, tokens=[
        TokenCell(pos=p, id=i, text="", step=1, conf=0.5, gold=i, gold_text="")
        for p, i in enumerate(with_eos)])
    assert e2.gold_len == 1


def test_agreement_is_scored_over_the_gold_live_region_not_the_whole_block():
    """`Ly` is 384 and a mean proof is a small fraction of it.

    Scored over all `Ly` positions, a model that has learned nothing except "the tail is `<pad>`"
    reports ~95% agreement. That number would sit in a stat tile on the page and be read as skill.
    The live region is the gold proof up to its `<eos>`, and this test pins the distinction by
    making the two answers differ.
    """
    cells = [TokenCell(pos=0, id=10, text="a", step=1, conf=0.9, gold=10, gold_text="a"),
             TokenCell(pos=1, id=13, text="c", step=2, conf=0.5, gold=11, gold_text="b")]
    cells += [TokenCell(pos=p, id=PAD_ID, text="<pad>", step=4, conf=0.99,
                        gold=PAD_ID, gold_text="<pad>") for p in range(2, 40)]
    e = ExampleTrace(decl="Scmd.t", draw=0, k=2, tokens=cells)
    assert e.gold_len == 2
    assert e.n_match == 1
    assert e.token_acc == pytest.approx(0.5)
    # The whole-block reading, which is the one being excluded.
    whole = sum(1 for c in cells if c.match) / len(cells)
    assert whole > 0.9


def test_trace_batch_returns_one_row_per_example_with_both_name_lists():
    m, b = _model_and_batch(examples=2)
    specs = [_Spec(decl=f"Scmd.t{i}") for i in range(2)]
    got = trace_batch(m, b, specs, [_Assembled(), _Assembled()],
                      sampler=ConfidenceSampler(SamplerConfig(steps=4)), tokenizer=_Tok(),
                      vocab_size=m.cfg.vocab_size)
    assert [t.decl for t in got] == ["Scmd.t0", "Scmd.t1"]
    for t in got:
        assert len(t.tokens) == b["proof"].shape[1]
        assert t.base_names and t.slot_names and t.base_names != t.slot_names
        assert len(t.steps) == t.steps_taken


def test_trace_batch_refuses_a_sampler_that_ignored_the_trace_flag():
    """A silently-skipped diagnostic is indistinguishable from one that ran.

    The same shape as the `getattr(obj, "attr", None)` guard that let §9's AR arm draw `n` identical
    greedy proofs and report them as `n` samples. Here the symptom would be every cell reporting
    confidence 0.0, which draws as a uniformly pale heatmap and reads as a model with no opinion.
    """
    class _Deaf:
        cfg = SamplerConfig(steps=2)

        def sample(self, model, batch, **kw):
            return ConfidenceSampler(self.cfg).sample(model, batch)   # drops `trace=True`

    m, b = _model_and_batch(examples=1)
    with pytest.raises(TraceError, match="ignored `trace=True`"):
        trace_batch(m, b, [_Spec()], [_Assembled()], sampler=_Deaf(), tokenizer=_Tok(),
                    vocab_size=m.cfg.vocab_size)


def test_trace_batch_refuses_a_positional_mismatch():
    m, b = _model_and_batch(examples=2)
    with pytest.raises(TraceError, match="positional"):
        trace_batch(m, b, [_Spec()], [_Assembled()],
                    sampler=ConfidenceSampler(SamplerConfig(steps=2)), tokenizer=_Tok(),
                    vocab_size=m.cfg.vocab_size)


# ══ the artifact ═════════════════════════════════════════════════════════════════════════════════
def _artifact(**over):
    meta = {"run_id": "r", "step": 10, "epoch": 1, "host": "h", "arm": "scmd", "tier": "pilot",
            "sampler": {"steps": 4, "temperature": 0.7, "exclude_pad_from_ranking": True}}
    meta.update(over)
    cells = [TokenCell(pos=0, id=10, text="▁exact", step=1, conf=0.9, gold=10, gold_text="▁exact"),
             TokenCell(pos=1, id=V + 0, text="⟦0:Nat.add_comm⟧", step=2, conf=0.4,
                       gold=V + 1, gold_text="⟦1:Nat.mul_comm⟧", slot=0, gold_slot=1),
             TokenCell(pos=2, id=EOS_ID, text="<eos>", step=3, conf=0.8,
                       gold=EOS_ID, gold_text="<eos>")]
    e = ExampleTrace(decl="Scmd.t", draw=0, k=2, tokens=cells, steps_taken=3,
                     base_names=["Nat.add_comm", "Nat.mul_comm"],
                     slot_names=["scmd_a", "scmd_b"], gold_source="exact Nat.mul_comm",
                     pred_source="exact Nat.add_comm",
                     steps=[{"step": s, "taken": 1, "pad_blocked": 0, "remaining": 3 - s,
                             "mean_conf": 0.5, "unrankable": False} for s in (1, 2, 3)],
                     verdict={"verified": False, "admissible": True, "correct": False,
                              "status": "incorrect", "outside_base": [], "n_sorries": 0,
                              # A Lean message is arbitrary elaborator text. This one carries the
                              # exact sequence that can end the data element early.
                              "errors": ["type mismatch </script>"], "axioms_ok": True,
                              "elapsed_s": 1.5, "error_line": 2, "error_column": 6,
                              "error_char": 7})
    return build_artifact([e], meta=meta)


def test_an_artifact_without_provenance_is_refused():
    """A frame with no checkpoint on it will be compared with one 40,000 steps later."""
    with pytest.raises(TraceError, match="provenance"):
        build_artifact([], meta={"run_id": "r"})


def test_the_renderer_refuses_a_schema_it_does_not_know():
    art = _artifact()
    art["schema"] = SCHEMA + 1
    with pytest.raises(RenderError, match="Refused rather than drawn"):
        render(art)


def test_the_page_is_self_contained_and_escapes_its_own_payload():
    """`[S13].external_urls_max = 0`, applied to a page read over an `ssh -L` tunnel.

    The escaping half is not theoretical: a Lean error message is arbitrary text from the
    elaborator, and one containing `</script>` would end the data element early — the page would
    render with the payload's tail as visible garbage and every view empty.
    """
    from scmd.report.render import external_urls

    page = render(_artifact())
    assert external_urls(page) == []
    blob = page.partition('type="application/json">')[2].partition("</script>")[0]
    assert "<\\/script>" in blob, "the payload's own `</script>` was not escaped"
    # `\/` is a legal JSON escape for `/`, so the escape costs the parser nothing and the message
    # arrives intact — which is the half that matters: escaping by DELETING would be silent too.
    data = json.loads(blob)
    assert data["examples"][0]["decl"] == "Scmd.t"
    assert data["examples"][0]["verdict"]["errors"][0].endswith("</script>")


def test_the_page_names_itself_as_a_diagnostic_rather_than_a_measurement():
    """The artifact draws whatever it is pointed at and its `n` is a flag.

    `[S16]`'s `pass1_probe_targets` is pre-registered precisely so a probe cannot be widened until
    it returns a number someone likes. This page has none of that discipline and must say so on its
    face, or a screenshot of it becomes a rate in a slide.
    """
    page = render(_artifact())
    assert "Not a measurement" in page
    assert "required_measurement" in page


def test_every_view_the_request_asked_for_is_present():
    page = render(_artifact())
    for anchor in ("The denoising path", "The mask sequence across examples",
                   "Gold versus denoised", "What Lean said"):
        assert anchor in page
    # The Lean panel's content comes from the verdict, not from a placeholder.
    assert "type mismatch" in page
