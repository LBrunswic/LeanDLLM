"""Dynamo's two silent fallbacks, as run events (2026-10-28).

WHY. When a compiled frame meets more shape or global-state variants than `recompile_limit` allows,
dynamo logs ONE warning and runs that frame eager for the rest of the process; and once the decoder's
flex cross-attention runs eager, torch's unfused reference materialises the full score matrix and
warns once. Neither reaches the run's record. The first two v6 trunks (A0, A1 on 2026-10-28) ran 21%
and 38% slower than their pre-flights with +4 GB of VRAM for exactly this reason — the step-0
held-out eval under `no_grad` shares each frame's budget with training — and their pre-flights,
which read `metrics.jsonl` only, read `ok` (the V6b specialist's FINDING,
`/data/scmd/scratch/v6/place-top/trunk-watch/FINDING.md`).

`CompileWatch` listens on the `torch._dynamo` logger for "hit config.<limit>" and wraps
`warnings.showwarning` for the unfused-flex warning, keeping both as event dicts; the runner drains
them into the store (`drain_into`) after every held-out read and step, so a pre-flight's read-out
(`tools/v6_arm_queue.py read-preflight`) and anyone reading a run can see that it fell off the
compiled path, and when. It records; it never swallows a log record or a warning.

`flex_unfused` is a FIRST-OCCURRENCE flag, not a count: Python's default warning filter shows a given
warning once per location per process, so a run that fell back to unfused flex for hours records it
once (enough for `read-preflight`'s fail rule; the throughput rows say for how long). A
`dynamo_recompile_limit` event is one per frame that hit its budget.
"""
from __future__ import annotations

import logging
import threading
import warnings
from typing import Any, Callable

#: dynamo's message prefix (`torch/_dynamo/convert_frame.py`, torch 2.10 and 2.11)
LIMIT_PREFIX = "torch._dynamo hit config."
#: the unfused-flex UserWarning (`torch/nn/attention/flex_attention.py`)
FLEX_UNFUSED = "flex_attention called without torch.compile"
EVENT_LIMIT, EVENT_FLEX = "dynamo_recompile_limit", "flex_unfused"
#: the run events `read-preflight` fails on
EVENTS = (EVENT_LIMIT, EVENT_FLEX)


class _Handler(logging.Handler):
    def __init__(self, watch: "CompileWatch") -> None:
        super().__init__(level=logging.WARNING)
        self.watch = watch

    def emit(self, record: logging.LogRecord) -> None:
        msg = record.msg if isinstance(record.msg, str) else ""
        if not msg.startswith(LIMIT_PREFIX):
            return
        a = tuple(record.args or ()) if isinstance(record.args, tuple) else ()
        ev: dict[str, Any] = {"kind": EVENT_LIMIT}
        if len(a) >= 4:
            ev.update(limit_type=str(a[0]), limit=a[1], function=str(a[2])[:300],
                      last_reason=str(a[3])[:300])
        else:
            ev["message"] = record.getMessage()[:600]
        self.watch._add(ev)


class CompileWatch:
    """Install once per process (after `compile_model`), drain often."""

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._handler: _Handler | None = None
        self._show: Callable[..., Any] | None = None
        self._wrapped: Callable[..., Any] | None = None

    def _add(self, ev: dict[str, Any]) -> None:
        with self._lock:
            self._events.append(ev)

    def install(self) -> "CompileWatch":
        self._handler = _Handler(self)
        logging.getLogger("torch._dynamo").addHandler(self._handler)
        prev = warnings.showwarning

        def show(message, category, filename, lineno, file=None, line=None):
            if FLEX_UNFUSED in str(message):
                self._add({"kind": EVENT_FLEX, "message": str(message)[:300], "where": f"{filename}:{lineno}"})
            return prev(message, category, filename, lineno, file, line)

        self._show, self._wrapped = prev, show
        warnings.showwarning = show
        return self

    def uninstall(self) -> None:
        if self._handler is not None:
            logging.getLogger("torch._dynamo").removeHandler(self._handler)
            self._handler = None
        if self._wrapped is not None and warnings.showwarning is self._wrapped:
            warnings.showwarning = self._show
        self._show = self._wrapped = None

    def drain(self) -> list[dict[str, Any]]:
        with self._lock:
            out, self._events = self._events, []
        return out


def drain_into(watch: CompileWatch | None, handle: Any, *, step: int) -> int:
    """Write every pending fallback as a run event carrying the step it was seen by; the count written."""
    if watch is None:
        return 0
    evs = watch.drain()
    for ev in evs:
        handle.event(ev["kind"], {**ev, "step": int(step)})
    return len(evs)
