"""Where the tokenizer artifacts live, and what each one is for. Stdlib only.

Five artifacts. The difference between the first three is the whole of GAP-TOK-001; the last two
are S26's tactic-complete twins:

| key      | vocab  | pre-tokenizer            | decode      | status |
|----------|--------|--------------------------|-------------|--------|
| `legacy` | 32,768 | `WhitespaceSplit`        | **lossy**   | frozen evidence; never trained on |
| `ms32k`  | 32,768 | layout codec + Metaspace | byte-exact  | main-150M (§8.1); **byte-frozen since S26** |
| `ms16k`  | 16,384 | layout codec + Metaspace | byte-exact  | pilot-40M (§8.2); **byte-frozen since S26** |
| `ms32kt` | 32,768 | layout codec + Metaspace | byte-exact  | tactic-complete twin, built for symmetry |
| `ms16kt` | 16,384 | layout codec + Metaspace | byte-exact  | tactic-complete; corpus_v3's candidate |

`legacy` is kept, read-only, for exactly one reason: it is the artifact §4's published **4.809
chars/token** was measured on, and that figure is a load-bearing `[m]` number that the whitepaper
still carries. Deleting it would leave a measurement no one could reproduce. It is pinned by test
in both directions — the compression it earns *and* the whitespace it destroys — so the trade the
project accepted at S4 stays visible instead of becoming folklore.

`ms16kt`/`ms32kt` are `scmd.tok.complete`'s merge-splice completions ([S26]): the same trainer,
the base trained `B` entries short, and every frozen base tactic spliced in as ordinary merges so
its leading-space form is ONE token. They are NEW keys rather than retrains because a byte change
to `ms16k`/`ms32k` would move tokenizer_ids that are provenance for corpus_v1/v2, the S21c pilot
corpus and the s17 checkpoints — `[S26].frozen_artifacts_unchanged` is the negative test.

WHY THE NAMES LIVE HERE AND NOWHERE ELSE
────────────────────────────────────────
WR-21, one stage ago: three readers of the same corpus directory drifted onto two different
versions, and every gate row still printed PASS because the disagreement was in the fourth
significant figure. `scmd.lean.corpus.ARTIFACT_DIRS` is that lesson for the corpus passes and this
is the same lesson for the tokenizers. A test walks the AST of `scmd/` and `tools/` and fails on
any second spelling of these names.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from scmd.common.paths import repo_root
from scmd.common.schemas import N_SPECIAL, SPECIAL_TOKENS, VOCAB_SIZES

#: Every artifact directory sits under here. Committed, not generated into `$data_root`: a
#: `tokenizer_id` appears in every checkpoint and every `run` row, so the bytes it hashes have to
#: travel with the code or the identity means nothing to a second clone.
ARTIFACT_ROOT: Final[Path] = repo_root() / "scmd" / "tok" / "artifacts"

#: The filename inside every retrained artifact directory. `legacy` keeps its historical name so
#: the vendored bytes are recognisably the ones `research/scmd/lean_ws32k.json` shipped.
TOKENIZER_FILE: Final[str] = "tokenizer.json"
LEGACY_FILE: Final[str] = "lean_ws32k.json"
#: The measured facts about a retrained artifact, written beside it by `train_bpe`.
CARD_FILE: Final[str] = "CARD.json"


@dataclass(frozen=True)
class ArtifactSpec:
    key: str
    dirname: str
    filename: str
    vocab_size: int
    #: `False` for `legacy`: it is evidence, and re-training it would destroy the 4.809 provenance.
    retrainable: bool
    why: str
    #: `True` for the S26 twins: `train_bpe.train_one` trains the base `B` short and merge-splices
    #: `scmd.tok.complete.COMPLETION_TACTICS` to exactly `vocab_size` (the fixed-point loop).
    completed: bool = False
    #: The completion list, when it is not the default. `None` means `COMPLETION_TACTICS`; `ms16ks`
    #: extends it with `scmd.tok.sigatoms.SIG_COMPLETIONS` — resolved lazily by KEY, not stored
    #: here, so the frozen spec stays a value and the list stays one definition.
    completion_set: str = "tactics"

    @property
    def path(self) -> Path:
        return ARTIFACT_ROOT / self.dirname / self.filename

    @property
    def card_path(self) -> Path:
        return ARTIFACT_ROOT / self.dirname / CARD_FILE


ARTIFACTS: Final[dict[str, ArtifactSpec]] = {
    "ms32k": ArtifactSpec(
        "ms32k", "ms32k", TOKENIZER_FILE, 32768, True,
        "main-150M (§8.1). Layout codec + Metaspace, trained on the 7,761-file seed-0 train half."),
    "ms16k": ArtifactSpec(
        "ms16k", "ms16k", TOKENIZER_FILE, 16384, True,
        "pilot-40M (§8.2). Same codec, same split, half the vocabulary."),
    "legacy": ArtifactSpec(
        "legacy", "legacy", LEGACY_FILE, 32768, False,
        "GAP-TOK-001's exhibit and §4's 4.809 provenance. Read-only, never trained on."),
    "ms32kt": ArtifactSpec(
        "ms32kt", "ms32kt", TOKENIZER_FILE, 32768, True,
        "ms32k's tactic-complete twin ([S26]) — built for symmetry; gates nothing until a "
        "consumer stage names it.", completed=True),
    "ms16kt": ArtifactSpec(
        "ms16kt", "ms16kt", TOKENIZER_FILE, 16384, True,
        "ms16k's tactic-complete twin ([S26]) — every frozen base tactic is one token; "
        "corpus_v3's candidate artifact, maintainer ratification pending.", completed=True),
    "ms16ks": ArtifactSpec(
        "ms16ks", "ms16ks", TOKENIZER_FILE, 16384, True,
        "the S30 signature-channel artifact: ms16kt's recipe PLUS the sig splice list "
        "(`scmd.tok.sigatoms`) — `<sig>`, the six structural key atoms, the frozen top-256 head "
        "atoms. Serves both token-suffix arms; WHICH keys a shard renders is the build's choice, "
        "not the vocabulary's.", completed=True, completion_set="tactics+sig"),
    "ms16kv4": ArtifactSpec(
        "ms16kv4", "ms16kv4", TOKENIZER_FILE, 16384, True,
        "corpus_v4's artifact ([S32]): ms16kt's recipe trained on the UNION of every admitted "
        "source's own seed-0 train half MINUS linglib, instead of on mathlib alone. ms16k and "
        "ms32k stay byte-frozen so corpus_v1/v2/v3, the s17 checkpoints and every committed "
        "[S4]/[S5] figure keep re-deriving -- a NEW KEY is the only way to change an alphabet "
        "without orphaning them, which is the ms16kt precedent. WHY IT EXISTS: ms16k's alphabet "
        "was fitted to mathlib, so corpus_v3 shipped 6,376 <unk>, 818 of them inside PROOFS, and a "
        "gold proof carrying a character the tokenizer cannot represent is not recoverable from "
        "its own encoding and can never verify. Measured over v3d's 401,997 declaration texts: "
        "667 codepoints ms16k cannot represent, of which linglib is 564 -- so trained on the union "
        "MINUS linglib at the shipped ALPHABET_MIN_COUNT = 20 the gap falls to 103 codepoints and "
        "coverage rises 83.6% -> 96.1%, with the residue changing from CJK/Hiragana/Cyrillic to a "
        "handful of rare mathematical operators.", completed=True),
}

#: The two artifacts `[S4]`/`[S5]`'s measurement machinery is keyed to (`ms32k_chars_per_token`
#: and friends read thresholds BY KEY). `legacy` is deliberately absent, and so are the completed
#: twins: their rows live under `[S26]`, measured by their own pass, so the S4/S5 loops neither
#: KeyError on an unpinned key nor silently double their corpus cost.
TRAINABLE: Final[tuple[str, ...]] = ("ms32k", "ms16k")

#: The S26 twins. A model may train against these too — `run.tokenizer_identity` and the shard
#: builder resolve any `ARTIFACTS` key — but every `[S26]` row is theirs alone.
COMPLETED: Final[tuple[str, ...]] = ("ms32kt", "ms16kt")

#: The S30 signature-channel artifact. Its rows live under `[S30]`, measured by its own pass —
#: absent from `TRAINABLE` and `COMPLETED` so neither the S4/S5 loops nor the S26 pins double
#: their cost or their claims over it.
SIG: Final[tuple[str, ...]] = ("ms16ks",)

#: `completion_set` -> the splice list. One definition; `train_bpe.train_one` resolves through it.
def completion_list(spec: "ArtifactSpec") -> tuple[str, ...]:
    from scmd.tok.complete import COMPLETION_TACTICS
    if spec.completion_set == "tactics":
        return tuple(COMPLETION_TACTICS)
    if spec.completion_set == "tactics+sig":
        from scmd.tok.sigatoms import SIG_COMPLETIONS
        return tuple(COMPLETION_TACTICS) + tuple(SIG_COMPLETIONS)
    raise ValueError(f"unknown completion_set {spec.completion_set!r} on {spec.key!r}")

#: The delimiters split off a pre-token's TAIL, isolated after Metaspace.
#:
#: Measured at S5, and the reason is §6's masking. A tactic ends immediately before one of these
#: often enough that BPE merges the two — `▁ext;`, `▁simp)`, `▁simp⟩` — and the tactic's span then
#: ends one character inside its last token. Without this, span↔token alignment is 0.9609 against
#: the pre-registered 0.995 [m].
#:
#: TRAILING, not everywhere, and that distinction is worth 1.6% of the corpus's tokens: isolating
#: `)` unconditionally costs 5.00% and reaches 0.9978, isolating only a pre-token-final one costs
#: 3.40% and reaches 0.9963. `)` is the most common non-alphanumeric character in Lean, so the
#: middle of a pre-token is where nearly all of them are and nearly none of the misses are.
#:
#: The whole frontier is in `[S4.thresholds]`, because this is what moved §4's compression figure.
TRAILING_DELIMS: Final[str] = ";)⟩"
TRAILING_SPLIT_PATTERN: Final[str] = f"[{TRAILING_DELIMS}]$"

#: Where M4's measurement passes write, under `$data_root/`. Same discipline as
#: `scmd.lean.corpus.ARTIFACT_DIRS` and for the same reason (WR-21): one definition, and the
#: `Makefile` asks `cli tok-path` rather than spelling one.
TOK_SUBDIR: Final[str] = "tok"
HOLDOUT_DIR: Final[str] = "holdout_v1"
ROUNDTRIP_DIR: Final[str] = "roundtrip_v1"
ALIGN_DIR: Final[str] = "align_v1"
REPL_DIR: Final[str] = "repl_v1"
S26_DIR: Final[str] = "s26_v1"
S30_DIR: Final[str] = "s30_v1"
MEASURE_DIRS: Final[dict[str, str]] = {"holdout": HOLDOUT_DIR, "roundtrip": ROUNDTRIP_DIR,
                                       "align": ALIGN_DIR, "repl": REPL_DIR, "s26": S26_DIR,
                                       "s30": S30_DIR}


def measure_dir(key: str, data_root: str | Path) -> Path:
    try:
        return Path(data_root) / TOK_SUBDIR / MEASURE_DIRS[key]
    except KeyError:
        raise KeyError(f"unknown measurement pass {key!r}; known: {sorted(MEASURE_DIRS)}") from None


class ArtifactMissing(FileNotFoundError):
    """A tokenizer artifact is not on disk. Never fall back to another one."""


def artifact(key: str) -> ArtifactSpec:
    try:
        return ARTIFACTS[key]
    except KeyError:
        raise KeyError(
            f"unknown tokenizer artifact {key!r}; known: {sorted(ARTIFACTS)}. Pass the KEY, not a "
            "directory name or a path.") from None


def artifact_path(key: str) -> Path:
    return artifact(key).path


def load_artifact(key: str) -> dict[str, Any]:
    """The raw HF `tokenizer.json` as a dict. No `tokenizers` import — node1's interpreter lacks it."""
    p = artifact_path(key)
    if not p.is_file():
        raise ArtifactMissing(
            f"{p} is missing. Retrain with `python -m scmd.tok.cli train --which {key}`; do NOT "
            "substitute another artifact, because `tokenizer_id` would then describe bytes the "
            "shards were not built with.")
    return json.loads(p.read_text(encoding="utf-8"))


def tokenizer_id(key: str) -> str:
    """Content-addressed identity of the artifact bytes, as it appears in checkpoints and runs."""
    from scmd.common.ids import tokenizer_id as _tid
    return _tid(artifact_path(key))


def vocab_of(doc: dict[str, Any]) -> dict[str, int]:
    return doc["model"]["vocab"]


def check_vocab_layout(doc: dict[str, Any], *, vocab_size: int) -> None:
    """The four invariants §5.3 and the shard schema depend on. Raises on the first violation.

    Cheap enough to run at load time, and each one is a bug that would otherwise surface as a model
    that trains fine and emits nonsense: an off-by-eight in the special ids, a `<ptr:*>` token
    competing with the pointer head for probability mass, or a vocabulary whose size does not match
    the embedding matrix the checkpoint was built for.
    """
    vocab = vocab_of(doc)
    if len(vocab) != vocab_size:
        raise ValueError(f"vocab has {len(vocab)} entries, expected exactly {vocab_size}")
    if vocab_size not in VOCAB_SIZES:
        raise ValueError(f"{vocab_size} is not one of the frozen sizes {VOCAB_SIZES}")
    for i, tok in enumerate(SPECIAL_TOKENS):
        if vocab.get(tok) != i:
            raise ValueError(f"special {tok!r} is at id {vocab.get(tok)}, must be {i}")
    ptr = [t for t in vocab if t.startswith("<ptr:")]
    if ptr:
        raise ValueError(
            f"{len(ptr)} pointer tokens in the vocabulary (e.g. {ptr[0]!r}). §5.3 puts the K slots "
            "in the OUTPUT space only; one in the vocabulary would be a second, competing route to "
            "the same premise.")
    ids = sorted(vocab.values())
    if ids != list(range(vocab_size)):
        raise ValueError("vocab ids are not a contiguous 0..V-1 range")
    if len(vocab) <= N_SPECIAL:
        raise ValueError("a vocabulary of specials only")
