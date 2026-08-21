"""Retrain ms32k and ms16k. The only module here that imports `tokenizers`.

Kept out of `scmd/tok/__init__.py` and off every import path the trainer or node1 uses: `tokenizers`
is a laptop-only build dependency, and `PureTokenizer` exists precisely so nothing downstream needs
it. Run it, commit the artifact, and the package never reaches for it again.

WHAT IS PRE-REGISTERED, AND WHAT THAT COSTS
───────────────────────────────────────────
Every knob below was fixed in `config/gates.toml` before this ran:

  * **initial alphabet** — the 456 codepoints occurring >=20x in the TRAIN half, plus the codec's
    two markers. Character-level, not byte-level: §4 measured byte-level BPE 1.8 chars/token worse
    because it fragments `∀ ∃ ↦ ≤ ∈ 𝕜 ℝ` into three tokens each before any merge can happen.
  * **the split** — `scmd.tok.split.seed0_split`, byte-identical to the one §4's 4.809 was measured
    on. The alphabet is counted on the train half only, so a holdout-only codepoint is genuinely
    unseen.
  * **vocab size** — exactly 32,768 and 16,384, with the eight specials at ids 0..7 and no
    `<ptr:*>` token anywhere.
  * **the target** — 4.238 / 3.941 chars/token, +/-0.01, measured over the RAW holdout characters.
    Raw, not codec-encoded: the question is how many tokens a *source file* costs, and dividing by
    the codec's own expanded length would flatter the codec by counting its markers as content.

`min_frequency=2` is inherited from `train_tok2.py` unchanged, for the same reason as the split.

WHY THE TRAINING TEXT IS WRITTEN TO DISK FIRST
──────────────────────────────────────────────
`Tokenizer.train` takes file paths, and it must see codec-encoded text — training on raw source
would learn merges spanning newlines that the codec can never present at inference. So each train
file is encoded to a scratch directory and the trainer reads those. The scratch tree is derived,
never committed, and lives under `$data_root`.
"""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Final, Sequence

from scmd.common.schemas import SPECIAL_TOKENS
from scmd.tok.artifacts import (ARTIFACTS, CARD_FILE, TRAILING_DELIMS, TRAILING_SPLIT_PATTERN,
                                ArtifactSpec, check_vocab_layout)
from scmd.tok.codec import CODEC, METASPACE, NEWLINE_MARK, LayoutCodec
from scmd.tok.split import Split, seed0_split

#: A codepoint must occur at least this often in the train half to get its own initial token.
ALPHABET_MIN_COUNT: Final[int] = 20
#: Inherited from `train_tok2.py`, which produced the 4.809 the new artifacts are compared against.
BPE_MIN_FREQUENCY: Final[int] = 2


@dataclass
class TrainReport:
    """Everything `CARD.json` records, and everything the S4 gate reads."""

    key: str
    vocab_size: int
    initial_alphabet: int
    n_train_files: int
    n_holdout_files: int
    split_sha256: str
    holdout_chars: int
    holdout_tokens: int
    chars_per_token: float
    roundtrip_files: int
    unk_tokens: int
    n_merges: int
    train_wall_s: float
    mathlib_rev: str
    host: str
    tokenizer_id: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["codec"] = {"newline_mark": NEWLINE_MARK, "metaspace": METASPACE,
                      "trailing_delims": TRAILING_DELIMS}
        return d


def initial_alphabet(train_files: Sequence[Path], *, codec: LayoutCodec = CODEC,
                     min_count: int = ALPHABET_MIN_COUNT) -> list[str]:
    """The 456 + 2. Counted on RAW source, which is what §4's `initial_alphabet = 456` means.

    `\\n` and `' '` end up in it even though the codec removes both — they occur far above the
    threshold in raw source. That is deliberate rather than tolerated: if a newline ever survives
    into codec input it is then representable, and a representable mistake is a wrong proof rather
    than an `<unk>` that the round-trip check would have to explain.
    """
    from collections import Counter

    cnt: Counter[str] = Counter()
    for p in train_files:
        cnt.update(p.read_text(encoding="utf-8", errors="replace"))
    return sorted([c for c, k in cnt.items() if k >= min_count]
                  + [codec.newline_mark, codec.metaspace])


def _encode_train_text(train_files: Sequence[Path], out_dir: Path, *,
                       codec: LayoutCodec = CODEC,
                       on_progress: Callable[[str], None] | None = None) -> list[str]:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    paths = []
    for i, p in enumerate(train_files):
        q = out_dir / f"{i:06d}.txt"
        q.write_text(codec.encode(p.read_text(encoding="utf-8", errors="replace")),
                     encoding="utf-8")
        paths.append(str(q))
        if on_progress and (i + 1) % 1000 == 0:
            on_progress(f"encoded {i + 1}/{len(train_files)} train files")
    return paths


def measure_holdout(tok: Any, holdout: Sequence[Path], *,
                    codec: LayoutCodec = CODEC) -> tuple[int, int, int, int]:
    """`(chars, tokens, files_round_tripped, unk_tokens)` over the raw holdout text."""
    from scmd.common.schemas import UNK_ID

    chars = tokens = ok = unk = 0
    for p in holdout:
        text = p.read_text(encoding="utf-8", errors="replace")
        enc = tok.encode(codec.encode(text))
        chars += len(text)
        tokens += len(enc.ids)
        unk += sum(1 for i in enc.ids if i == UNK_ID)
        ok += codec.decode(tok.decode(enc.ids)) == text
    return chars, tokens, ok, unk


def _train_base(vocab_size: int, *, alphabet: Sequence[str], encoded_files: Sequence[str],
                codec: LayoutCodec = CODEC) -> Any:
    """One BPE training run at `vocab_size`, NOT saved and NOT layout-checked.

    Factored out for the completion loop: a completed artifact trains its base at `V - B`, a size
    `check_vocab_layout` rightly refuses as shippable, so the check belongs to the caller that
    saves the FINAL document.
    """
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers, trainers

    tok = Tokenizer(models.BPE(unk_token=SPECIAL_TOKENS[-1]))
    tok.pre_tokenizer = pre_tokenizers.Sequence([
        pre_tokenizers.Metaspace(replacement=codec.metaspace, prepend_scheme="never"),
        pre_tokenizers.Split(pattern=Regex(TRAILING_SPLIT_PATTERN), behavior="isolated")])
    tok.decoder = decoders.Metaspace(replacement=codec.metaspace, prepend_scheme="never")
    tok.train(list(encoded_files), trainers.BpeTrainer(
        vocab_size=vocab_size, special_tokens=list(SPECIAL_TOKENS),
        initial_alphabet=list(alphabet), min_frequency=BPE_MIN_FREQUENCY, show_progress=False))
    return tok


#: The completion budget loop's round bound. Convergence is immediate in practice — the ~B rarest
#: merges do not participate in any tactic's decomposition — and a bound turns "in practice" into
#: an error message rather than an infinite loop the day it stops being true.
COMPLETION_MAX_ROUNDS: Final[int] = 4


def train_one(spec: ArtifactSpec, *, split: Split, alphabet: Sequence[str],
              encoded_files: Sequence[str], mathlib_rev: str, host: str,
              codec: LayoutCodec = CODEC,
              on_progress: Callable[[str], None] | None = None) -> TrainReport:
    from tokenizers import Tokenizer

    if not spec.retrainable:
        raise ValueError(
            f"{spec.key} is not retrainable: {spec.why} Retraining it would destroy the provenance "
            "of a published [m] figure.")

    t0 = time.time()
    extra: dict[str, Any] = {}
    if spec.completed:
        from scmd.tok.artifacts import completion_list
        from scmd.tok.complete import complete_doc, completion_budget

        tactics = completion_list(spec)
        budget = 0
        for _ in range(COMPLETION_MAX_ROUNDS):
            tok = _train_base(spec.vocab_size - budget, alphabet=alphabet,
                              encoded_files=encoded_files, codec=codec)
            doc = json.loads(tok.to_str())
            need = completion_budget(doc, tactics)
            if on_progress:
                on_progress(f"{spec.key}: base at {spec.vocab_size - budget} needs {need} "
                            "spliced entries")
            if need == budget:
                break
            budget = need
        else:
            raise RuntimeError(
                f"{spec.key}: completion budget did not reach a fixed point in "
                f"{COMPLETION_MAX_ROUNDS} rounds — the dropped tail participates in a tactic's "
                "decomposition, which the splice design assumes it does not")
        completed, plans = complete_doc(doc, tactics)
        # Round-trip through HF's own serializer: proves the completed document is HF-loadable
        # and gives the saved artifact the same formatting a trained one gets.
        tok = Tokenizer.from_str(json.dumps(completed))
        extra = {"completed_tactics": [p.tactic for p in plans],
                 "n_spliced": budget,
                 "base_vocab_size": spec.vocab_size - budget,
                 "splices": {p.tactic: list(p.pieces) for p in plans}}
    else:
        tok = _train_base(spec.vocab_size, alphabet=alphabet, encoded_files=encoded_files,
                          codec=codec)
    wall = time.time() - t0
    if on_progress:
        on_progress(f"{spec.key}: trained in {wall:.0f}s, measuring the holdout")

    spec.path.parent.mkdir(parents=True, exist_ok=True)
    tok.save(str(spec.path))
    check_vocab_layout(json.loads(spec.path.read_text(encoding="utf-8")),
                       vocab_size=spec.vocab_size)

    chars, tokens, ok, unk = measure_holdout(tok, split.holdout, codec=codec)
    from scmd.common.ids import tokenizer_id as _tid
    rep = TrainReport(
        key=spec.key, vocab_size=spec.vocab_size, initial_alphabet=len(alphabet),
        n_train_files=len(split.train), n_holdout_files=len(split.holdout),
        split_sha256=split.sha256, holdout_chars=chars, holdout_tokens=tokens,
        chars_per_token=chars / tokens, roundtrip_files=ok, unk_tokens=unk,
        n_merges=len(json.loads(spec.path.read_text(encoding="utf-8"))["model"]["merges"]),
        train_wall_s=round(wall, 1), mathlib_rev=mathlib_rev, host=host,
        tokenizer_id=_tid(spec.path), extra=extra)
    spec.card_path.write_text(json.dumps(rep.as_dict(), indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
    return rep


def train_all(mathlib_root: str | Path, scratch: Path, *, keys: Sequence[str] = ("ms32k", "ms16k"),
              mathlib_rev: str = "", host: str = "",
              on_progress: Callable[[str], None] | None = None) -> list[TrainReport]:
    """Both artifacts from one encoded copy of the train half — the encode costs ~90 s, so share it."""
    split = seed0_split(mathlib_root)
    if on_progress:
        on_progress(f"split: {len(split.train)} train / {len(split.holdout)} holdout "
                    f"(sha {split.sha256[:16]})")
    alphabet = initial_alphabet(split.train)
    if on_progress:
        on_progress(f"initial alphabet: {len(alphabet)} codepoints "
                    f"(>= {ALPHABET_MIN_COUNT}x in train, plus the 2 codec markers)")
    encoded = _encode_train_text(split.train, scratch / "codec_train", on_progress=on_progress)
    out = []
    for key in keys:
        out.append(train_one(ARTIFACTS[key], split=split, alphabet=alphabet,
                             encoded_files=encoded, mathlib_rev=mathlib_rev, host=host,
                             on_progress=on_progress))
    shutil.rmtree(scratch / "codec_train", ignore_errors=True)
    return out
