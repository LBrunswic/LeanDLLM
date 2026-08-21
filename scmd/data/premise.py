"""How a `BASE` slot is written. §5.2's `Lp`, and the F2 gate that decides it.

§3 defines an instance as `(TARGET τ, BASE B = ⟨β₁ … β_K⟩)` where each `βᵢ` is a full Lean statement
`name : type`. This module owns that rendering, because M2 decides *what* text is tokenised and M4
decides only how — the division that keeps `scmd.tok` free of any opinion about the corpus.

WHY THIS IS A GATE AND NOT A DETAIL
───────────────────────────────────
`Lp = 32` was sized in §5.2 from the MEAN statement length (28.9 tokens), which is the wrong
statistic for a truncation budget: half of everything is above the mean by construction. GAP-F2-001
records it. §5.3's whole claim is that "the only route to the right slot is through the type", so a
premise whose type is cut off is a slot the pointer head cannot distinguish from any other cut-off
slot — and it fails silently, as a model that learns to guess.

The gate is `premise_under_lp_frac_min = 0.90`: if canonical rendering does not fit 90% of premises
in 32 tokens, `Lp` moves to 40 and §5.4's throughput table is re-measured. Encoder cost is
`K × Lp` = 2,048 tokens at 32 and 2,560 at 40, so this is a 25% change to the dominant term.

THE PRETTY-PRINTER'S LINE BREAKS ARE NOT CONTENT
────────────────────────────────────────────────
`pp_type` arrives from the elaborator wrapped to a column width, and under the layout codec every
one of those breaks costs a `↵<n>` token. They carry no information a premise slot needs — the slot
is a type, not a listing — so `FLAT` normalises them away and `RAW` keeps them. Both are measured,
because the difference is the cost of a rendering choice rather than a fact about mathlib, and a
gate should not be met by a formatting decision nobody wrote down.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final, Iterable, Sequence

#: Collapse every whitespace run to one space. The pretty-printer's wrapping, undone.
_WS: Final[re.Pattern[str]] = re.compile(r"\s+")

#: The separator between a premise's name and its type. One space either side of the colon, as §3
#: writes it and as the corpus writes it.
SEP: Final[str] = " : "

#: the elaborator's `pp_type`, line wrapping kept
RAW: Final[str] = "raw"
#: the elaborator's `pp_type`, wrapping flattened
FLAT: Final[str] = "flat"
#: the SOURCE signature — what mathlib wrote — with attributes and docstrings stripped
SOURCE: Final[str] = "source"
#: a VERIFIED binder type from `scmd.lean.hypo`'s bank — the only rendering hypothesis-style
#: verification can use, because it is the only one Lean has confirmed re-elaborates to the
#: premise's own type in the scope the verifier will parse it in (GAP-M2-006).
HYP: Final[str] = "hyp"
STYLES: Final[tuple[str, ...]] = (FLAT, RAW, SOURCE, HYP)

#: `✝` marks an inaccessible name and never appears in a position Lean will read back.
_DAGGER: Final[str] = "✝"

#: `⋯` is what `pp.proofs`/`pp.deepTerms` elide a term to — but ONLY as a standalone term, and the
#: character is not the signal. Measured over the 109,370-premise bank: 15 accepted renderings carry
#: it inside mathlib's OWN notation for the iterated lower integral, `∫⋯∫⁻_s, f ∂μ`, and all 15
#: re-elaborate as their own premise's type. So the rule is "an elision is a DELIMITED `⋯`", which
#: separates `⟨1, ⋯⟩` from `∫⋯∫⁻_s` without appealing to the character alone.
#:
#: The gated threshold did not move. `hyp_unparseable_max = 0` says no slot may carry a marker the
#: verifier cannot parse, that is still the property, and it is still zero — what was wrong was this
#: module's claim to recognise one. The evidence that settles it is independent of the gate: every
#: flagged rendering passes `noncomputable example : β := @name`, which is a stronger check than the
#: string test and does not care what this constant says.
_ELISION: Final[re.Pattern[str]] = re.compile(r"(?:^|[\s(\[⟨,])⋯(?=$|[\s)\]⟩,])")

#: The declaration keywords a source signature opens with. Dropped, because a `BASE` slot presents
#: a fact and not a command: §3 writes `βᵢ` as `name : type`, and "theorem" in front of every one of
#: 64 slots is 64 tokens spent saying the same thing.
_KEYWORDS: Final[tuple[str, ...]] = ("theorem ", "lemma ", "def ", "abbrev ", "instance ",
                                     "structure ", "class ", "inductive ", "opaque ", "axiom ",
                                     "noncomputable def ", "protected theorem ", "private theorem ")


def render_premise(name: str, pp_type: str, *, style: str = FLAT,
                   stmt_source: str = "") -> str:
    """`name : type`. `FLAT` (the default) undoes the pretty-printer's line wrapping.

    The name is the RESOLVED full name, which is what the dep sets hold and what §5.3 presents. It
    is deliberately not the abbreviated form the proof happens to write: a slot serves every
    occurrence and cannot have two spellings (S5, GAP-M4-001).

    `SOURCE` renders mathlib's own signature instead of the elaborator's type, and the difference is
    not cosmetic — it is a factor of two. `pp_type` makes every implicit and every instance argument
    explicit (`∀ {M : Type u_1} [inst : AddCommGroup M] [inst_1 : LinearOrder M] …`), which the
    source writes as `[AddCommGroup M] [LinearOrder M]` in a binder list or not at all. §5.2 sized
    `Lp = 32` against §3.2's mean of 28.9 tokens, and that 28.9 is a measurement of the SOURCE
    statement — so `SOURCE` is the rendering the budget was actually written for.
    """
    if style not in STYLES:
        raise ValueError(f"unknown premise style {style!r}; known: {STYLES}")
    if style == SOURCE:
        return _from_source(name, stmt_source or pp_type)
    if style == HYP:
        return f"{name}{SEP}{_check_hyp(name, pp_type)}"
    body = _WS.sub(" ", pp_type).strip() if style == FLAT else pp_type.strip()
    return f"{name}{SEP}{body}"


def premise_rest(name: str, pp_type: str, *, style: str = FLAT, stmt_source: str = "") -> str:
    """`render_premise` minus its leading name — everything from the space before the binders on.

    THE SLOT'S NAME IS NOT A PROPERTY OF THE PREMISE SINCE S8b. Names are randomised per example
    (`scmd.data.names`), so the text that can be cached per premise is the REST, and the name is
    prepended at assembly from the pool. Splitting it here rather than at the tokenizer is what
    keeps `render_premise` the single definition of how a slot is written: this function is that
    function, cut at a known offset.

    The cut is exact because `render_premise` builds `f"{name}{SEP}{...}"` or `f"{name} {rest}"` —
    the name is a prefix in every style, and `name` is a resolved full name that contains no space.
    """
    whole = render_premise(name, pp_type, style=style, stmt_source=stmt_source)
    if not whole.startswith(name):
        raise ValueError(f"{name}: rendering does not begin with the premise name — {whole[:60]!r}")
    return whole[len(name):]


def _check_hyp(name: str, hyp_type: str) -> str:
    """The bank's binder type, whitespace-flattened, with the two markers that cannot re-parse
    rejected rather than passed on.

    `scmd.lean.hypo` accepts a rendering only after Lean confirms it, so neither marker should reach
    here — which is exactly why the check is cheap and worth keeping. A `⋯` in a `BASE` slot is a
    truncation that would fail at verification time, thousands of examples after it was introduced.
    """
    body = _WS.sub(" ", hyp_type).strip()
    if not body:
        raise ValueError(f"{name}: empty hypothesis type")
    if _DAGGER in body:
        raise ValueError(f"{name}: hypothesis type carries an inaccessible name (✝)")
    if _ELISION.search(body):
        raise ValueError(f"{name}: hypothesis type carries an elided term (⋯)")
    return body


def _from_source(name: str, stmt_source: str) -> str:
    """`name` plus the source signature's binders and type, keyword and own name removed.

    The declaration's own name is dropped and the RESOLVED one put in its place: the source may
    write `foo` under `namespace Bar`, and a slot that says `foo` names nothing the model can point
    at. Everything after the name — binders, colon, type — is kept verbatim, wrapping flattened.
    """
    from scmd.lean.verify import strip_attributes

    s = _WS.sub(" ", strip_attributes(stmt_source)).strip()
    for kw in _KEYWORDS:
        if s.startswith(kw):
            s = s[len(kw):].lstrip()
            break
    # Drop the written name, whatever it was: up to the first whitespace or binder/colon opener.
    k = 0
    while k < len(s) and not s[k].isspace() and s[k] not in "(:{[⦃":
        k += 1
    rest = s[k:].lstrip()
    if rest.startswith(":"):
        return f"{name} {rest}"
    return f"{name} {rest}" if rest else name


@dataclass
class LpStats:
    """Counts for one `(style, tokenizer, Lp)` cell of the F2 table."""

    n: int = 0
    n_under: int = 0
    n_tokens: int = 0
    p50: int = 0
    p90: int = 0
    p95: int = 0
    p99: int = 0
    p_max: int = 0

    @property
    def frac_under(self) -> float:
        return round(self.n_under / self.n, 6) if self.n else 1.0

    @property
    def mean(self) -> float:
        return round(self.n_tokens / self.n, 3) if self.n else 0.0

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["frac_under"] = self.frac_under
        d["mean"] = self.mean
        return d


def _percentiles(lengths: Sequence[int]) -> dict[str, int]:
    if not lengths:
        return {"p50": 0, "p90": 0, "p95": 0, "p99": 0, "p_max": 0}
    xs = sorted(lengths)
    def q(p: int) -> int:
        return xs[min(len(xs) - 1, int(len(xs) * p / 100))]
    return {"p50": q(50), "p90": q(90), "p95": q(95), "p99": q(99), "p_max": xs[-1]}


def measure_lp(premises: Iterable[tuple[str, tuple[str, str]]], tokenizer: Any, *, lp: int,
               style: str = FLAT) -> LpStats:
    """Token lengths of `name : type` over a premise universe.

    `premises` is `(full_name, pp_type)` pairs — DISTINCT premises, not occurrences. The gate is
    about whether a premise *can* be presented, and a premise cited a thousand times that does not
    fit is one premise that does not fit; weighting by citation count would let the long tail of
    rarely-used lemmas hide behind `Nat.succ_le_iff`. The occurrence-weighted figure is reported
    beside it, because that is the one that predicts how often a TRAINING example carries a
    truncated slot.
    """
    st = LpStats()
    lengths: list[int] = []
    for name, (pp_type, stmt_source) in premises:
        n = len(tokenizer.encode(render_premise(name, pp_type, style=style,
                                                stmt_source=stmt_source)))
        st.n += 1
        st.n_tokens += n
        st.n_under += n <= lp
        lengths.append(n)
    for k, v in _percentiles(lengths).items():
        setattr(st, k, v)
    return st


# ══ the S30 signature channel — `doc/graph-tokenizer-wl.md` §5's recommendation, as rendering ════
#: The two pre-registered key families. `d8` renders the conclusion path alone (C0's confirmed
#: channel); `tele` renders the conclusion THEN every binder's path in order (C4, the largest
#: measured effect). The caps are the export's own (`--keep 8 --tele-keep 4`), restated here only
#: as a ceiling — the artifact rows are already capped.
SIG_FAMILIES: Final[tuple[str, ...]] = ("d8", "tele")


def premise_sig_suffix(sig_row: Mapping[str, Any] | None, *, family: str) -> str:
    """`" <sig> atom atom …"` — what the build appends to a slot's REST before truncation.

    Space-joined atoms after the one `<sig>` separator, so under Metaspace every atom is its own
    pre-token and a spliced head atom is ONE token. Appended AFTER the rest and truncated from the
    END by the existing `lp - name_lp` budget, so a long premise loses key DEPTH, never text —
    pad-fill semantics, `[S30].thresholds.sig_tokens_kept_frac` measures the yield. An absent row
    renders the empty string; the caller counts it against `shard.sig_coverage`.
    """
    from scmd.tok.sigatoms import SIG_TOKEN

    if family not in SIG_FAMILIES:
        raise ValueError(f"unknown sig family {family!r}; pre-registered: {SIG_FAMILIES}")
    if not sig_row:
        return ""
    atoms = [a for a in (sig_row.get("conclusion_keys") or ()) if a]
    if family == "tele":
        for b in sig_row.get("binder_keys") or ():
            atoms.extend(a for a in b if a)
    if not atoms:
        return ""
    return " " + SIG_TOKEN + " " + " ".join(atoms)


def load_sig_suffixes(sigkeys_path: Any, *, family: str) -> dict[str, str]:
    """`name -> rendered suffix` over the whole sigkeys_v1 artifact. One load per build or run.

    Both the SHARD BUILD (gold slots) and the RUN (distractor slots, `run.py`'s rests) resolve
    through this, from the same artifact bytes — a sig-bearing shard whose distractors were
    rendered without the suffix would hand the model a gold/distractor separator worth more than
    the channel, which is exactly the leak `[S30].thresholds.sig_separability` watches for.
    """
    import json as _json
    from pathlib import Path as _Path

    out: dict[str, str] = {}
    with _Path(sigkeys_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = _json.loads(line)
            sfx = premise_sig_suffix(row, family=family)
            if sfx:
                out[row["name"]] = sfx
    return out
