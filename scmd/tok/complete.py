"""Merge-splice completion: every frozen base tactic becomes one token. Stdlib only.

The mechanism, and why it is merges rather than `added_tokens`
─────────────────────────────────────────────────────────────
A BPE vocabulary entry is reachable only through the merge table (HF and `PureTokenizer` both
produce tokens by applying merges in rank order), with one exception — HF's `added_tokens`, which
match on RAW input before pre-tokenization. That exception is structurally broken in this repo
three ways: the first added id is `V`, which `render_proof` cannot distinguish from pointer slot 0
(`scmd/tok/render.py`); `PureTokenizer.from_doc` reads only `model.vocab`/`model.merges`, so node1
would silently tokenize differently from the laptop; and `check_vocab_layout` reads only
`model.vocab`, so the mutation would pass the layout gate while emitting ids past `V`.

So completion is ordinary merges: each missing tactic's current piece decomposition is chained
left-to-right — `▁f + oc -> ▁foc`, `▁foc + us -> ▁focus` — with every intermediate and final
string added as an ordinary vocab entry and every pair appended to the merge table. Appended
merges carry the highest rank numbers (lowest priority), so they fire only after the learned
merges have assembled their pieces — which is exactly where the pieces sit in any text containing
the tactic. Both implementations then reach the new tokens through the one code path they already
share, and `verify_completion` proves it against the completed document itself, through the pure
path — the implementation node1 runs.

The budget, and the fixed point
───────────────────────────────
Adding `B` entries while `check_vocab_layout` demands exactly `V` means the base is trained at
`V - B` — but `B` depends on the base's decompositions, which depend on the training size. The
loop in `train_bpe.train_one` retrains until the budget stops moving; it converges immediately in
practice (the ~B rarest merges do not participate in any tactic's decomposition) and a bound
guards the claim.

What an intermediate costs, priced not forbidden
────────────────────────────────────────────────
A chained merge like `▁f + oc` fires wherever its pieces are adjacent — including inside unrelated
words (" focal") — changing their decomposition, never their round-trip. That is one of the two
reasons completion lands as NEW artifact keys beside byte-frozen originals; the other is that any
byte change to a shipped artifact moves its `tokenizer_id`, which folds into every committed
`corpus_id` and run row. `[S26]` in `config/gates.toml` carries the gates.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Final, Sequence

from scmd.tok.codec import CODEC, METASPACE, LayoutCodec

#: The frozen base-tactic list — `scmd.lean.ambient`'s `AUTOMATION_TACTICS | STRUCTURAL_TACTICS`,
#: transcribed rather than imported: M4 does not import M1, and the transcription is pinned by
#: `test_the_completion_list_is_the_frozen_ambient_union`, which imports both and fails on drift.
#: Query-form tactics (`exact?`, `apply?`, `rw?`) are deliberately absent — they are not in the
#: frozen sets, and extending THIS tuple (with the cross-check test updated in the same commit) is
#: how the completion scope grows; the ambient sets themselves are digest-frozen and never move.
COMPLETION_TACTICS: Final[tuple[str, ...]] = (
    "abel", "absurd", "aesop", "all_goals", "any_goals", "apply", "apply_fun", "assumption",
    "bound", "by_cases", "by_contra", "calc", "cases", "change", "clear", "congr", "constructor",
    "constructorm", "continuity", "contradiction", "conv", "convert", "decide", "done", "exact",
    "exact_mod_cast", "exists", "ext", "field_simp", "first", "focus", "fun_prop", "funext",
    "gcongr", "group", "have", "induction", "interval_cases", "intro", "intros", "left", "let",
    "linarith", "measurability", "nlinarith", "norm_cast", "norm_num", "nth_rewrite", "nth_rw",
    "obtain", "omega", "polyrith", "positivity", "push_cast", "rcases", "refine", "refine'",
    "rename", "repeat", "replace", "rfl", "rfl'", "right", "ring", "rintro", "rw", "rwa", "set",
    "show", "simp", "simp_all", "simpa", "skip", "specialize", "split", "subst", "suffices",
    "swap", "tauto", "trivial", "try", "unfold", "use",
)


class CompletionError(ValueError):
    """The splice cannot complete a tactic, or the completed document fails its own check."""


@dataclass(frozen=True)
class SplicePlan:
    """One tactic's route into the vocabulary."""

    tactic: str                 #: the bare word, as `COMPLETION_TACTICS` spells it
    surface: str                #: the leading-space (metaspace) form the guarantee is scoped to
    pieces: tuple[str, ...]     #: its decomposition in the BASE document, length >= 2
    adds: tuple[str, ...]       #: vocab entries this splice introduces (intermediates + final)


def _decompose(doc: dict[str, Any], tactic: str, *,
               codec: LayoutCodec = CODEC) -> tuple[str, ...]:
    """`tactic`'s leading-space token spellings under `doc`, via the pure implementation.

    `vocab_size=None` on purpose: the budget loop decomposes against an INTERMEDIATE base trained
    at `V - B`, which `check_vocab_layout` would rightly refuse as a shippable artifact. The FINAL
    document is layout-checked where it is saved (`train_bpe.train_one`), not here.
    """
    from scmd.tok.pure import PureTokenizer

    tok = PureTokenizer.from_doc(doc, vocab_size=None)
    inv = {v: k for k, v in doc["model"]["vocab"].items()}
    return tuple(inv[i] for i in tok.encode_codec(codec.encode(tactic)))


def plan_completion(doc: dict[str, Any],
                    tactics: Sequence[str] = COMPLETION_TACTICS) -> list[SplicePlan]:
    """The splices `doc` needs, computed against `doc` unmodified. Already-single tactics: no plan."""
    vocab = doc["model"]["vocab"]
    planned_adds: set[str] = set()
    out: list[SplicePlan] = []
    for tactic in tactics:
        surface = METASPACE + tactic
        pieces = _decompose(doc, tactic)
        if len(pieces) == 1:
            continue
        if "".join(pieces) != surface:
            raise CompletionError(
                f"{tactic!r}: pieces {pieces!r} do not reassemble {surface!r} — the decomposition "
                "crossed the pre-tokenizer, and a merge spliced over that boundary can never fire")
        adds = []
        cur = pieces[0]
        for nxt in pieces[1:]:
            cur = cur + nxt
            if cur not in vocab and cur not in planned_adds:
                adds.append(cur)
                planned_adds.add(cur)
        out.append(SplicePlan(tactic=tactic, surface=surface, pieces=pieces, adds=tuple(adds)))
    return out


def completion_budget(doc: dict[str, Any], tactics: Sequence[str] = COMPLETION_TACTICS) -> int:
    """How many vocab entries `complete_doc` would add. The `B` in `train at V - B`."""
    return sum(len(p.adds) for p in plan_completion(doc, tactics))


def complete_doc(doc: dict[str, Any],
                 tactics: Sequence[str] = COMPLETION_TACTICS) -> tuple[dict[str, Any],
                                                                       list[SplicePlan]]:
    """A deep-copied document with every tactic completed, and the plans that did it.

    Verification is part of construction: the completed document re-decomposes every tactic to
    exactly one token through `PureTokenizer`, or this raises.
    """
    plans = plan_completion(doc, tactics)
    new = copy.deepcopy(doc)
    vocab, merges = new["model"]["vocab"], new["model"]["merges"]
    for plan in plans:
        cur = plan.pieces[0]
        for nxt in plan.pieces[1:]:
            merged = cur + nxt
            if merged not in vocab:
                vocab[merged] = len(vocab)
            pair = [cur, nxt]
            if pair not in merges:
                merges.append(pair)
            cur = merged
    verify_completion(new, tactics)
    return new, plans


def verify_completion(doc: dict[str, Any], tactics: Sequence[str] = COMPLETION_TACTICS) -> None:
    """Every tactic's leading-space form is ONE token under `doc`, checked via the pure path."""
    still = [t for t in tactics if len(_decompose(doc, t)) != 1]
    if still:
        head = ", ".join(still[:5])
        raise CompletionError(
            f"{len(still)} tactic(s) still multi-token after completion: {head}"
            f"{' …' if len(still) > 5 else ''}")
