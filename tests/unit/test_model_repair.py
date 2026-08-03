"""C3's locality: exactly the enclosing span re-masked, all else bitwise unchanged, four rounds.

WHAT MAKES THE LOCALITY TEST NON-TRIVIAL
────────────────────────────────────────
A repair loop that re-denoised the whole proof would still improve pass@1 and would still need no
second model — and it would not be C3, whose claim is "the absence of a second model **and the
locality of the edit**". So the locality assertion cannot be run against a model that happens to
agree with the surviving proof: it would pass whether or not carry-over held.

`WantsEverything` therefore predicts a token nobody asked for at every ALREADY-RESOLVED position and
the right one only inside the hole. If carry-over were applied by copying the tensor after sampling
rather than by constraining the logits, or if the re-mask spilled by one position, the surviving
proof would move and the bitwise comparison would say so.

THE HARD RULE, TESTED HERE
──────────────────────────
`scmd.model` must NEVER import `scmd.lean` — "not even in a type annotation". That is checked two
ways here: by importing every M3 module in a FRESH interpreter and reading its `sys.modules`, and by
reading the sources with `ast`. Both are needed. The runtime check cannot run in-process, because
`sys.modules` is global and half this suite imports M1 for its own reasons; and it would still miss
an import hidden inside a function body, which is exactly where a Lean call would be put — so the
AST check is what covers the case the runtime one cannot reach until that function runs.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.noise import Span  # noqa: E402
from scmd.model.repair import (  # noqa: E402
    DEFAULT_ROUNDS,
    RepairError,
    RepairLoop,
    Verdict,
    enclosing_span,
    remask,
    spans_from_pairs,
)
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 16
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
MINI = FIXTURES / "corpus_mini" / "decls.jsonl"

GOLD = torch.arange(9, 9 + LY, dtype=torch.long).unsqueeze(0).repeat(2, 1)
SPANS = [[Span(0, 4), Span(4, 9), Span(9, 16)] for _ in range(2)]


class _Cfg:
    def __init__(self) -> None:
        self.causal, self.ly, self.vocab_size, self.k_max = False, LY, V, K


class WantsEverything:
    """Predicts GOLD inside a hole and a token nobody asked for at every resolved position.

    The second half is what makes the locality assertion mean something: a stub that agreed with the
    surviving proof would satisfy "all else bitwise unchanged" without carry-over doing anything.
    """

    OTHER = 40

    def __init__(self) -> None:
        self.cfg = _Cfg()

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        b = int(y.shape[0])
        lg = torch.full((b, LY, V + K), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for i in range(b):
            for j in range(LY):
                if int(y[i, j]) == MASK_ID:
                    lg[i, j, int(GOLD[i, j])] = 5.0
                else:
                    lg[i, j, self.OTHER] = 9.0
        return lg


class NeverSettles(WantsEverything):
    """Fills a hole with a STRICTLY new token each repair round, so the loop cannot stall and has to
    spend its whole budget. Without it `repair_rounds_max` would only ever be tested against a loop
    that stopped early for the stall reason instead.

    The round counter is advanced by the VERIFIER, not by `decode`: the sampler calls `decode` once
    per denoising step, so a counter here would change the fill inside a round and the repair would
    be re-denoising a moving target rather than a fixed model.
    """

    def __init__(self) -> None:
        super().__init__()
        self.round = 0

    def decode(self, enc, y, **k):
        lg = super().decode(enc, y)
        fill = 20 + self.round
        lg[..., fill] = torch.where(y == MASK_ID, torch.full_like(y, 12, dtype=lg.dtype),
                                    torch.full_like(y, -8, dtype=lg.dtype))
        return lg


def make_batch(b: int = 2, *, seed: int = 0) -> dict:
    g = torch.Generator().manual_seed(seed)
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": GOLD[:b]}


def loop(rounds: int = DEFAULT_ROUNDS) -> RepairLoop:
    return RepairLoop(ConfidenceSampler(SamplerConfig(steps=8)), rounds=rounds)


def first_mismatch(gold: torch.Tensor):
    def verify(proof, *, example: int) -> Verdict:
        bad = (proof != gold[example]).nonzero().flatten()
        return Verdict(True) if bad.numel() == 0 else Verdict(False, int(bad[0]), "mismatch")
    return verify


# ── the hard rule ────────────────────────────────────────────────────────────────────────────────
def test_scmd_model_never_imports_scmd_lean():
    """`plan/P4-model/objective.md`: "Must not import M1 … The model never learns that Lean exists."

    Both directions. The subprocess catches a top-level import; the AST catches one hidden inside a
    function body, which the runtime check would not see until that function ran — and the function
    that would call Lean is exactly the one nobody runs in the `unit` tier.
    """
    root = Path(__file__).resolve().parent.parent.parent / "scmd" / "model"
    # A FRESH interpreter, because `sys.modules` is global and half the suite imports M1 for its own
    # reasons — checking it in-process would report every other test file's imports as this one's
    # leak, which is a test that fails for a true statement about the wrong module.
    probe = subprocess.run(
        [sys.executable, "-c",
         "import importlib, sys\n"
         "for n in ('layers','encoder','heads','scmd','noise','objective','sample','repair'):\n"
         "    importlib.import_module('scmd.model.' + n)\n"
         "print([m for m in sys.modules if m.startswith('scmd.lean')])\n"],
        cwd=root.parent.parent, capture_output=True, text=True, timeout=180)
    assert probe.returncode == 0, probe.stderr[-2000:]
    assert probe.stdout.strip() == "[]", f"importing scmd.model pulled in {probe.stdout.strip()}"

    for path in sorted(root.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            mod = (node.module if isinstance(node, ast.ImportFrom) else None)
            names = [a.name for a in getattr(node, "names", [])] if isinstance(
                node, (ast.Import, ast.ImportFrom)) else []
            assert not (mod or "").startswith("scmd.lean"), f"{path.name} imports {mod}"
            assert not any(n.startswith("scmd.lean") for n in names), f"{path.name}: {names}"


def test_the_verifier_seam_carries_no_lean_type():
    """`Verdict` is declared in M3 over TOKEN indices. Characters are M1's coordinate and
    character-token alignment is M4's; doing either here would be a second implementation of
    something already measured at 0.996722."""
    v = Verdict(False, 7, "unknown identifier")
    assert isinstance(v.error_pos, int) and v.ok is False


# ── the lookup ───────────────────────────────────────────────────────────────────────────────────
def test_the_innermost_span_wins_so_a_combinator_does_not_swallow_its_siblings():
    """`scmd.lean.tactics.enclosing_span`'s rule, restated in token coordinates: "re-masking its
    enclosing combinator would discard sibling tactics that were fine — a larger edit than the error
    justifies, and C3's whole claim is about locality"."""
    parent = Span(0, 12, depth=0)
    child = Span(4, 7, depth=1)
    assert enclosing_span([parent, child], 5) == child
    assert enclosing_span([parent, child], 9) == parent


def test_equal_depth_ties_break_to_the_smaller_span():
    assert enclosing_span([Span(0, 10), Span(2, 5)], 3) == Span(2, 5)


def test_a_position_inside_no_span_returns_none_rather_than_the_nearest_one():
    """"The nearest span" is a guess, and the loop's documented degradation depends on being told
    there was none."""
    assert enclosing_span([Span(0, 4), Span(8, 12)], 6) is None


def test_remask_is_out_of_place_so_locality_can_be_compared_against_the_original():
    """An in-place write would make "all else bitwise unchanged" untestable: the comparison would
    be against a tensor that had already been modified."""
    y = GOLD[0].clone()
    before = y.clone()
    out = remask(y, Span(4, 9))
    assert torch.equal(y, before)
    assert int((out == MASK_ID).sum()) == 5
    assert torch.equal(out[:4], before[:4]) and torch.equal(out[9:], before[9:])


def test_remask_refuses_a_span_that_starts_past_the_proof_block():
    with pytest.raises(RepairError, match="past"):
        remask(GOLD[0].clone(), Span(LY + 2, LY + 5))


# ── the loop ─────────────────────────────────────────────────────────────────────────────────────
def test_repair_remasks_exactly_the_enclosing_span_and_leaves_everything_else_bitwise_unchanged():
    """`[S10.thresholds]`'s `repair_locality_exact = 1.0`, against a model that actively wants to
    rewrite every position it is allowed to."""
    cand = GOLD.clone()
    cand[0, 5] = 33
    cand[1, 11] = 34
    res = loop().run(WantsEverything(), make_batch(), cand, SPANS, first_mismatch(GOLD))
    assert res.locality_exact == 1.0
    assert res.n_rounds == 2 and res.max_rounds == 1
    assert [r.spans for r in res.records] == [[(4, 9)], [(9, 16)]]
    assert torch.equal(res.y, GOLD)
    assert all(r.changed_outside == 0 for r in res.records)


def test_an_example_that_needed_no_repair_is_left_untouched_by_another_example_s_round():
    """The batch is re-denoised together, so an untouched example's protection is carry-over and
    nothing else. `_round` compares those rows too, which is why a `-inf` bug in carry-over shows up
    here rather than as a silent edit somewhere else in the batch."""
    cand = GOLD.clone()
    cand[0, 5] = 33                                  # only example 0 is broken
    res = loop().run(WantsEverything(), make_batch(), cand, SPANS, first_mismatch(GOLD))
    assert torch.equal(res.y[1], GOLD[1])
    assert res.records[1].rounds == 0 and res.records[1].verified


def test_a_bogus_error_position_stops_the_example_rather_than_remasking_the_whole_proof():
    """The documented degradation. Lean can report at the declaration header, at a position S5's
    alignment marked inexact, or past the proof's end. Re-masking everything there would be the
    non-local edit C3 claims not to make, taken exactly where the position is least trustworthy."""
    cand = GOLD.clone()
    cand[0, 5] = 33
    res = loop().run(WantsEverything(), make_batch(), cand,
                     SPANS, lambda proof, *, example: Verdict(False, LY + 5, "past the block"))
    assert [r.reason for r in res.records] == ["no-enclosing-span"] * 2
    assert res.n_rounds == 0
    assert torch.equal(res.y, cand), "a stopped example must come back exactly as it went in"


def test_a_verifier_with_no_error_position_is_a_documented_stop_and_not_a_crash():
    """An axiom violation, a timeout, an admissibility rejection: real failures with no position.
    `None` is the honest answer and it must not be guessed at."""
    res = loop().run(WantsEverything(), make_batch(), GOLD.clone(), SPANS,
                     lambda proof, *, example: Verdict(False, None, "#print axioms"))
    assert [r.reason for r in res.records] == ["no-error-position"] * 2


def test_the_loop_terminates_within_the_pre_registered_round_budget(gates):
    """`repair_rounds_max = 4`. Measured against a model that never settles, so the loop cannot
    stop early for the stall reason and has to spend the whole budget."""
    cap = int(gates["S10"]["thresholds"]["repair_rounds_max"])
    assert DEFAULT_ROUNDS == cap
    model = NeverSettles()
    seen = {"n": 0}

    def never_happy(proof, *, example: int) -> Verdict:
        seen["n"] += 1
        model.round = seen["n"] // GOLD.shape[0]     # one bump per round, not per example
        return Verdict(False, 5, "never happy")

    res = loop(cap).run(model, make_batch(), GOLD.clone(), SPANS, never_happy)
    assert res.max_rounds == cap
    assert all(r.reason == "rounds-exhausted" for r in res.records)
    assert res.locality_exact == 1.0


def test_a_round_that_reproduces_its_own_span_is_recorded_as_stalled_rather_than_repeated():
    """`yu2026revise`'s preservation bias arriving inside the loop: the span comes back bitwise
    identical, so the remaining rounds would re-derive a fixed point. Recorded so a flat repair
    curve at S15 can be attributed rather than merely observed."""
    res = loop().run(WantsEverything(), make_batch(), GOLD.clone(), SPANS,
                     lambda proof, *, example: Verdict(False, 5, "never happy"))
    assert all(r.reason == "stalled" for r in res.records)
    assert res.max_rounds < DEFAULT_ROUNDS


def test_repair_refuses_a_candidate_that_still_contains_mask():
    """Repair starts from a COMPLETE proof. A masked position is an unfinished sample, and
    re-masking a span of it would mix two reverse trajectories into one."""
    bad = GOLD.clone()
    bad[0, 2] = MASK_ID
    with pytest.raises(RepairError, match="mask"):
        loop().run(WantsEverything(), make_batch(), bad, SPANS, first_mismatch(GOLD))


def test_repair_refuses_a_span_list_that_does_not_cover_the_batch():
    with pytest.raises(RepairError, match="span lists"):
        loop().run(WantsEverything(), make_batch(), GOLD.clone(), SPANS[:1], first_mismatch(GOLD))


def test_locality_is_a_fraction_of_rounds_and_not_of_examples():
    """An example that verified first time contributes no round. Counting it as a success would let
    a batch that needed no repair report `repair_locality_exact = 1.0` having re-masked nothing."""
    res = loop().run(WantsEverything(), make_batch(), GOLD.clone(), SPANS, first_mismatch(GOLD))
    assert res.n_rounds == 0 and res.locality_exact == 1.0 and res.verified_frac == 1.0


def test_spans_travel_as_pairs_through_the_collate_and_are_rebuilt_here():
    assert spans_from_pairs([[(0, 4), (4, 9)]]) == [[Span(0, 4), Span(4, 9)]]


# ══ the same rule, against the two implementations and the corpus's own spans ════════════════════
@pytest.mark.cpu_int
def test_the_token_space_enclosing_rule_agrees_with_m1_s_character_space_one(fixture_sha):
    """M3 reimplements `enclosing_span` because importing M1 is forbidden. This is the check that
    the second implementation is the same rule and not merely a similar one, run over every span
    the committed fixture carries — nested combinators included.

    `scmd.lean.tactics` is pure Python: no REPL, no mathlib, no `$data_root`.
    """
    from scmd.lean.tactics import TacticSpan, enclosing_span as lean_enclosing

    fixture_sha(MINI)
    checked = 0
    for line in MINI.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        raw = rec.get("spans") or []
        if len(raw) < 2:
            continue
        lean_spans = [TacticSpan(start=None, end=None, char_start=int(s["char_start"]),
                                 char_end=int(s["char_end"]), src_slice="", tactic_src="",
                                 depth=int(s.get("depth", 0))) for s in raw]
        mine = [Span(s.char_start, s.char_end, s.depth) for s in lean_spans]
        lo = min(s.char_start for s in lean_spans)
        hi = max(s.char_end for s in lean_spans)
        for pos in range(lo, hi, 3):
            want = lean_enclosing(lean_spans, pos)
            got = enclosing_span(mine, pos)
            if want is None:
                assert got is None, f"{rec['full_name']} at {pos}: M3 found {got}, M1 found none"
            else:
                assert got is not None and (got.start, got.end) == (want.char_start, want.char_end), \
                    f"{rec['full_name']} at {pos}: M3 {got} vs M1 [{want.char_start}, {want.char_end})"
            checked += 1
    assert checked > 500, f"only {checked} positions compared; the fixture may have changed"
