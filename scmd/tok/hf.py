"""`LeanTokenizer` — the `tokenizers`-backed path. Laptop and offline tooling only.

Same surface as `PureTokenizer`, same codec, and the two are asserted equal over the whole holdout.
This one exists because it is 50-100x faster and is what S6 tokenises 182,250 statements and proofs
with; `PureTokenizer` is what node1 renders a sampled proof with. Neither is the "real" one — the
artifact is, and both read the same bytes.

`import tokenizers` happens inside the constructor, not at module scope, so `import scmd.tok` still
works on an interpreter that has never heard of it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from scmd.common.schemas import UNK_ID
from scmd.tok.artifacts import artifact, artifact_path, check_vocab_layout, load_artifact
from scmd.tok.codec import CODEC, LayoutCodec


class TokenizersMissing(ImportError):
    """`tokenizers` is not installed. Use `PureTokenizer` — that is what it is for."""


class LeanTokenizer:
    """A thin, codec-aware wrapper. Everything structural is asserted at construction."""

    def __init__(self, path: str | Path, *, vocab_size: int | None = None,
                 codec: LayoutCodec = CODEC):
        try:
            from tokenizers import Tokenizer
        except ImportError as exc:  # pragma: no cover - exercised only where it is absent
            raise TokenizersMissing(
                "`tokenizers` is not installed here. node1 deliberately does not have it; use "
                "`scmd.tok.pure.PureTokenizer`, which reads the same artifact.") from exc
        self.path = Path(path)
        self.codec = codec
        self._tok = Tokenizer.from_file(str(self.path))
        if vocab_size is not None:
            import json
            check_vocab_layout(json.loads(self.path.read_text(encoding="utf-8")),
                               vocab_size=vocab_size)

    @classmethod
    def from_artifact(cls, key: str, *, codec: LayoutCodec = CODEC) -> LeanTokenizer:
        spec = artifact(key)
        load_artifact(key)  # raises ArtifactMissing with the retrain instruction, not FileNotFound
        return cls(artifact_path(key), vocab_size=spec.vocab_size, codec=codec)

    # ── the same four methods `PureTokenizer` has ────────────────────────────────────────────────
    def encode_codec(self, codec_text: str) -> list[int]:
        return self._tok.encode(codec_text).ids

    def encode_codec_with_offsets(self, codec_text: str) -> tuple[list[int], list[tuple[int, int]]]:
        enc = self._tok.encode(codec_text)
        return enc.ids, [tuple(o) for o in enc.offsets]

    def decode_codec(self, ids: Sequence[int]) -> str:
        """`skip_special_tokens=False`, deliberately — HF defaults it to True.

        Dropping specials here would make this path disagree with `PureTokenizer` on any sequence
        containing one, and it would hide an `<unk>` inside a decoded proof rather than leaving it
        visible for `render_proof` to refuse. Where a special is meaningful — `<eos>` terminating a
        proof — cutting on it is `render_proof`'s job, not the decoder's.
        """
        return self._tok.decode(list(ids), skip_special_tokens=False)

    def encode(self, text: str) -> list[int]:
        return self.encode_codec(self.codec.encode(text))

    def decode(self, ids: Sequence[int]) -> str:
        return self.codec.decode(self.decode_codec(ids))

    def id_to_token(self, i: int) -> str:
        return self._tok.id_to_token(i)

    def token_to_id(self, tok: str) -> int | None:
        return self._tok.token_to_id(tok)

    @property
    def vocab_size(self) -> int:
        return self._tok.get_vocab_size()

    def count_unk(self, ids) -> int:
        return sum(1 for i in ids if i == UNK_ID)

    @property
    def raw(self) -> Any:
        """The underlying `tokenizers.Tokenizer`, for the trainer and the parity test only."""
        return self._tok
