"""Frames from a trajectory — THE ONE DEFINITION of the absorbing identity, and the byte layout a
trajectory is stored in.

`frame(s)[i] = y[i] if 0 < resolved_at[i] <= s else <mask>` (`scmd.model.sample.Sampled`). The
reverse process is absorbing — `take` is a subset of `masked` — so a resolved position is never
written again and the state at every step is recoverable from `(y, resolved_at)` alone. A step at
which nothing in the live region resolved yields the same frame as the step before it, so the states
are the DISTINCT values of `resolved_at` over the live region, the final one excluded: it is a
finished proof and `render_proof` already covers it. Measured: ~2.6 intermediate frames per draw
under the shipped sampler, not 31.

`tools/measure/partial_render_audit.py`, `scmd.db.ingest` and `tools/measure/partial_verify.py` all
call `frames_of`. Before this module the audit carried its own copy, and three readers of one
identity with two definitions is how a state count and a check count stop joining.
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass
from typing import Any, Sequence

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID


@dataclass(frozen=True)
class Frame:
    step: int
    ids: tuple[int, ...]
    mask_at: tuple[bool, ...]

    @property
    def sha(self) -> bytes:
        return frame_sha(self.ids)


def live_len(ids: Sequence[int]) -> int:
    """`scmd.eval.trace._live_len` over a FINALISED sequence — the region a proof occupies: up to a
    resolved `<eos>`, else to the last position that is neither `<pad>` nor `<mask>`."""
    for i, t in enumerate(ids):
        if t == EOS_ID:
            return i
    for i in range(len(ids) - 1, -1, -1):
        if ids[i] not in (PAD_ID, MASK_ID):
            return i + 1
    return 0


def frames_of(ids: Sequence[int], resolved_at: Sequence[int],
              live: int | None = None) -> list[Frame]:
    """Every distinct intermediate state of one trajectory, in step order."""
    if len(ids) != len(resolved_at):
        raise ValueError(f"{len(ids)} ids against {len(resolved_at)} resolved_at entries")
    live = live_len(ids) if live is None else int(live)
    steps = sorted({int(r) for r in resolved_at[:live] if r > 0})[:-1]
    out = []
    for s in steps:
        mask_at = tuple(not (0 < resolved_at[i] <= s) for i in range(len(ids)))
        out.append(Frame(s, tuple(MASK_ID if m else int(t) for t, m in zip(ids, mask_at)),
                         mask_at))
    return out


# ── the stored byte layout: `denoise_traj.y` int32 LE, `denoise_traj.resolved_at` int16 LE ──────

def pack_i32(xs: Sequence[int]) -> bytes:
    return struct.pack(f"<{len(xs)}i", *xs)


def unpack_i32(b: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(b) // 4}i", b))


def pack_i16(xs: Sequence[int]) -> bytes:
    """`resolved_at` is a step index. A value outside int16 is a corrupted trajectory, and
    `struct` raising on it is the refusal."""
    return struct.pack(f"<{len(xs)}h", *xs)


def unpack_i16(b: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(b) // 2}h", b))


def frame_sha(ids: Sequence[int]) -> bytes:
    """`denoise_state.frame_sha`: sha256 over the frame's int32 LE bytes — the stored layout, so a
    reader can recompute it from `denoise_traj.y` without any other convention."""
    return hashlib.sha256(pack_i32(ids)).digest()


def state_fields(frame: Frame, *, live: int, base_names: Sequence[str], vocab_size: int,
                 tokenizer: Any) -> dict[str, Any]:
    """`denoise_state`'s derived columns for one frame. Raises `EmptyFrame` on a frame whose live
    region is all mask — the renderer's refusal, which the caller counts rather than stores."""
    from scmd.tok.render import render_partial

    r = render_partial(list(frame.ids), base_names, vocab_size, mask_at=list(frame.mask_at),
                       tokenizer=tokenizer)
    return {"step": frame.step, "n_masked": sum(frame.mask_at[:live]),
            "n_resolved_live": r.n_resolved_live, "n_holes": len(r.holes),
            "first_hole_char": r.first_hole_char, "prefix_end": r.prefix_end,
            "trailing_hole": r.trailing_hole, "frame_sha": frame.sha, "render": r}
