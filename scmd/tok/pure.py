"""`PureTokenizer` — BPE encode and decode in the standard library, nothing else.

WHY THIS EXISTS
───────────────
node1 trains and evaluates in a conda env that has torch and no `tokenizers`, and it is not going
to get one: §2.2's throughput figures are only comparable while the interpreter and its packages
stay pinned by the project, so adding a build dependency to the training host to read a JSON file
is the wrong trade. Every part of the pipeline that runs *there* — `render_proof` on sampled ids,
the eval harness turning a candidate into Lean source — needs decode, and some of it needs encode.

So this is a second implementation of the same function, which is a liability unless it is checked.
It is: `test_tok_parity` runs both paths over the whole 408-file holdout and asserts identical id
sequences and identical decoded text. A divergence is a test failure, not a subtly worse model.

THE ALGORITHM, AND THE THREE PLACES IT COULD SILENTLY DIVERGE
─────────────────────────────────────────────────────────────
1. **Metaspace pre-tokenisation.** Replace every space with `▁`, then start a new pre-token at each
   `▁`. `prepend_scheme="never"`, so nothing is prefixed — the artifact records that, and
   `from_artifact` refuses any other scheme rather than assuming the default.
2. **BPE.** Symbols start as characters; repeatedly apply the lowest-ranked applicable merge across
   the whole word, left to right, until none applies. A character absent from the vocabulary is
   `<unk>` on its own (`fuse_unk` is false in the artifact, and that is asserted too).
3. **Decode.** Concatenate the token strings and put the spaces back. No `▁` may survive, because
   `▁` occurs zero times in mathlib and any left over would mean a merge table the codec never saw.

Merge results are memoised per pre-token. Lean's effective word vocabulary is small and heavily
repeated, so the cache turns a pure-Python inner loop into something that tokenises the corpus in
minutes rather than hours.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Iterable, Sequence

from scmd.common.schemas import SPECIAL_TOKENS, UNK_ID
from scmd.tok.artifacts import artifact, check_vocab_layout, load_artifact
from scmd.tok.codec import CODEC, LayoutCodec

_SUPPORTED_PRE_TOKENIZER: Final[str] = "Metaspace"


class ArtifactShapeError(ValueError):
    """The artifact is not one this implementation can reproduce exactly."""


@dataclass
class PureTokenizer:
    """Stdlib-only encode/decode over an HF `tokenizer.json`.

    Constructed through `from_artifact` / `from_file`, never by hand: the constructor takes the
    already-validated tables and does no checking of its own.
    """

    vocab: dict[str, int]
    ranks: dict[tuple[str, str], int]
    replacement: str
    codec: LayoutCodec = CODEC
    _inv: list[str] = field(default_factory=list, repr=False)
    _cache: dict[str, list[int]] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not self._inv:
            self._inv = [""] * len(self.vocab)
            for tok, i in self.vocab.items():
                self._inv[i] = tok

    # ── construction ─────────────────────────────────────────────────────────────────────────────
    @classmethod
    def from_doc(cls, doc: dict[str, Any], *, vocab_size: int | None = None,
                 codec: LayoutCodec = CODEC) -> PureTokenizer:
        pre = doc.get("pre_tokenizer") or {}
        if pre.get("type") != _SUPPORTED_PRE_TOKENIZER:
            raise ArtifactShapeError(
                f"pre_tokenizer is {pre.get('type')!r}, not {_SUPPORTED_PRE_TOKENIZER!r}. The "
                "legacy WhitespaceSplit artifact is NOT decodable (GAP-TOK-001) and this class "
                "will not pretend otherwise.")
        if pre.get("prepend_scheme") != "never":
            raise ArtifactShapeError(
                f"prepend_scheme is {pre.get('prepend_scheme')!r}; 'never' is the only scheme that "
                "round-trips a text that may legitimately start with a space.")
        model = doc["model"]
        if model.get("type") != "BPE":
            raise ArtifactShapeError(f"model is {model.get('type')!r}, not BPE")
        for flag in ("dropout", "continuing_subword_prefix", "end_of_word_suffix"):
            if model.get(flag) not in (None, ""):
                raise ArtifactShapeError(f"model.{flag}={model[flag]!r} is not reproduced here")
        if model.get("fuse_unk") or model.get("byte_fallback") or model.get("ignore_merges"):
            raise ArtifactShapeError("fuse_unk / byte_fallback / ignore_merges must all be false")
        if vocab_size is not None:
            check_vocab_layout(doc, vocab_size=vocab_size)
        merges = model["merges"]
        ranks = {}
        for i, m in enumerate(merges):
            a, b = (m[0], m[1]) if isinstance(m, (list, tuple)) else m.split(" ", 1)
            ranks[(a, b)] = i
        return cls(vocab=dict(model["vocab"]), ranks=ranks,
                   replacement=pre.get("replacement", "▁"), codec=codec)

    @classmethod
    def from_artifact(cls, key: str, *, codec: LayoutCodec = CODEC) -> PureTokenizer:
        spec = artifact(key)
        return cls.from_doc(load_artifact(key), vocab_size=spec.vocab_size, codec=codec)

    @classmethod
    def from_file(cls, path: str | Path, *, vocab_size: int | None = None,
                  codec: LayoutCodec = CODEC) -> PureTokenizer:
        import json
        return cls.from_doc(json.loads(Path(path).read_text(encoding="utf-8")),
                            vocab_size=vocab_size, codec=codec)

    # ── pre-tokenisation ─────────────────────────────────────────────────────────────────────────
    def pre_tokenize(self, codec_text: str) -> list[str]:
        """Metaspace: space -> `▁`, and every `▁` opens a pre-token."""
        r = self.replacement
        out: list[str] = []
        cur = ""
        for ch in codec_text:
            if ch == " " or ch == r:
                if cur:
                    out.append(cur)
                cur = r
            else:
                cur += ch
        if cur:
            out.append(cur)
        return out

    # ── BPE ──────────────────────────────────────────────────────────────────────────────────────
    def _bpe(self, word: str) -> list[int]:
        hit = self._cache.get(word)
        if hit is not None:
            return hit
        syms = list(word)
        while len(syms) > 1:
            best = None
            best_rank = None
            for i in range(len(syms) - 1):
                rank = self.ranks.get((syms[i], syms[i + 1]))
                if rank is not None and (best_rank is None or rank < best_rank):
                    best, best_rank = i, rank
            if best is None:
                break
            merged = syms[best] + syms[best + 1]
            syms[best:best + 2] = [merged]
        ids = [self.vocab.get(s, UNK_ID) for s in syms]
        self._cache[word] = ids
        return ids

    # ── the public surface ───────────────────────────────────────────────────────────────────────
    def encode_codec(self, codec_text: str) -> list[int]:
        out: list[int] = []
        for w in self.pre_tokenize(codec_text):
            out.extend(self._bpe(w))
        return out

    def decode_codec(self, ids: Sequence[int]) -> str:
        n = len(self._inv)
        return "".join(self._inv[i] if 0 <= i < n else SPECIAL_TOKENS[UNK_ID]
                       for i in ids).replace(self.replacement, " ")

    def encode(self, text: str) -> list[int]:
        """Source text -> ids. The codec is applied here so no caller has to know it exists."""
        return self.encode_codec(self.codec.encode(text))

    def decode(self, ids: Sequence[int]) -> str:
        """Ids -> source text, layout included. The inverse of `encode` on anything `encode` made."""
        return self.codec.decode(self.decode_codec(ids))

    def id_to_token(self, i: int) -> str:
        return self._inv[i]

    def token_to_id(self, tok: str) -> int | None:
        return self.vocab.get(tok)

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)

    def count_unk(self, ids: Iterable[int]) -> int:
        return sum(1 for i in ids if i == UNK_ID)
