"""Inline SVG drawn from Python, with the band the risk register is read from and no fetches.

WHY THIS EXISTS RATHER THAN A CHART LIBRARY
───────────────────────────────────────────
`[S13].external_urls_max = 0`, and the reason is not a preference about dependencies. A committed
report is *evidence*: it has to render the same way in 2036 as it does today, on a node1 that may be
egress-restricted, with no CDN, no npm registry and no font service reachable from either. A chart
library loaded from a URL is a report whose content is decided by whoever controls that URL later.
So every mark on every chart is a string this file builds, and the only fonts named are the ones an
operating system already has.

There is one consequence worth stating because it looks like an omission: **the `<svg>` elements
carry no `xmlns` attribute.** HTML5's parser puts `<svg>` into the SVG namespace by itself, and the
namespace declaration is a URL — `http://www.w3.org/2000/svg`. It would never be *fetched*, but the
gate counts URLs rather than fetches, and a test that has to special-case one allowed URL is a test
that will one day be special-cased twice. Inline is the only place these SVGs are used, so the
attribute costs nothing to omit and buys a gate with no exceptions in it.

MIN/MAX BAND PLUS MEAN, NEVER MEAN ALONE
────────────────────────────────────────
`band_chart` draws the min/max envelope as a filled polygon and the mean as a line ON TOP of it.
Drawing only the mean is the failure `[S13].downsample_preserves_envelope` exists to prevent: R8's
precursor is a spike train, and a 3M-step run reduced to 600 mean values has had every spike
averaged away — the chart then looks healthy through exactly the instability that would kill the
run. The band is drawn first and the mean second so the mean is never hidden by its own envelope.

A GAP IS A BREAK, NOT A LINE
────────────────────────────
A crash and a resume leave steps 0…99 and then 5000…5099 in the store. Joining those two islands
with a straight segment invents a trajectory that never happened, which is the same artifact S12's
JSONL rule exists to prevent one layer down. So a bucket whose step range does not adjoin its
predecessor's starts a NEW path, and the empty span is left empty.

NON-FINITE VALUES ARE NOT DRAWN, AND THE COUNT IS PRINTED
─────────────────────────────────────────────────────────
An infinity in a bound scales the axis to infinity and collapses every real point onto one line — a
chart that is empty for a reason the reader cannot see. `queries.Series` drops them to `None` and
counts them; this file prints the count in the chart's own subtitle rather than leaving the reader
to wonder why the line has a hole in it.

EVERY NUMBER IS ALSO A MACHINE-READABLE ATTRIBUTE
─────────────────────────────────────────────────
`data-lo` / `data-hi` / `data-mean` / `data-n` on the `<svg>`, and `data-k` / `data-v` on every
`num()` span. That is what makes `plan/P6-report/caveats.md` §3 testable: the primary test parses
the numbers back OUT of the rendered HTML and compares them to a direct SQL query, so a chart whose
axis is right and whose data is stale fails. A golden blob would only have said the bytes changed.
The attribute carries `repr(float)` — exact round-trip — while the visible text carries a rounded
form, so the display can be readable without the test having to reason about rounding.
"""

from __future__ import annotations

import html
import math
from dataclasses import dataclass
from typing import Any, Final, Iterable, Sequence

from scmd.report.queries import Bucket, Series

#: System fonts only. Every web font is a URL.
FONT_STACK: Final[str] = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

#: Chart geometry. Fixed rather than responsive because the output is a committed artifact: a chart
#: whose coordinates depend on a viewport would not be byte-stable.
WIDTH: Final[int] = 1120
HEIGHT: Final[int] = 220
PAD_L: Final[int] = 78
PAD_R: Final[int] = 148            # room for the reference-line labels, which sit outside the plot
PAD_T: Final[int] = 26
PAD_B: Final[int] = 28

#: Two consecutive buckets are "adjacent" if the gap between them is at most this many times the
#: median bucket span. Above it the path breaks. Two rather than one because the last bucket of a
#: run is usually short, and a short final bucket is not a gap.
GAP_FACTOR: Final[float] = 2.5

#: Coordinates are rounded to this many decimals before they reach the string. Byte-stability is
#: the reason: two processes computing the same float in the same order agree bit for bit, but
#: `repr()` of that float is 17 significant digits of noise in the diff of a committed report.
COORD_DP: Final[int] = 2


def esc(text: Any) -> str:
    """HTML/XML-escape, quotes included. Every caller-supplied string goes through this.

    Run ids, notes and rule text come out of a database this module does not own, and an `&` in a
    note would otherwise produce an XML parse error in the middle of a committed report.
    """
    return html.escape(str(text), quote=True)


def fmt(value: Any, *, dp: int | None = None) -> str:
    """The human-readable form of a number. `—` for absent, and no `nan`/`inf` ever reaches a page.

    A missing value and a zero are different facts, and `0.0` is what a naive formatter prints for
    both. The em dash is deliberately not a number so it cannot be misread as one.
    """
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return f"{value:,}"
    try:
        f = float(value)
    except (TypeError, ValueError):
        return esc(value)
    if not math.isfinite(f):
        return "non-finite"
    if dp is not None:
        return f"{f:.{dp}f}"
    if f != 0 and (abs(f) >= 1e6 or abs(f) < 1e-4):
        return f"{f:.4g}"
    return f"{f:.6g}"


def data_value(value: Any) -> str:
    """The machine-readable form: exact for a float, so the parse-back test compares numbers rather
    than rounded strings."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, str)):
        return esc(value)
    f = float(value)
    return "" if not math.isfinite(f) else repr(f)


def num(key: str, value: Any, *, dp: int | None = None, suffix: str = "") -> str:
    """One number, visible and parseable at once.

    `data-k` is a stable key and `data-v` is the exact value; the text is what a human reads. The
    test that makes this dashboard evidence rather than decoration walks every `data-k` in the
    rendered HTML and asserts the `data-v` beside it equals a direct SQL query — so a key here is a
    contract, and renaming one is a test failure by design.
    """
    return (f'<span class="num" data-k="{esc(key)}" data-v="{data_value(value)}">'
            f'{fmt(value, dp=dp)}{esc(suffix)}</span>')


def _c(v: float) -> str:
    """A coordinate, rounded and with a trailing `.0` trimmed — deterministic across processes."""
    s = f"{v:.{COORD_DP}f}"
    return s[:-3] if s.endswith(".00") else s


def _finite_window(lo: float, hi: float, fallback_lo: float, fallback_hi: float) -> tuple[float,
                                                                                          float]:
    """`(lo, hi)` if both are finite, else the unpadded pair the data itself supplied."""
    if math.isfinite(lo) and math.isfinite(hi) and math.isfinite(hi - lo):
        return lo, hi
    return fallback_lo, fallback_hi


@dataclass(frozen=True)
class Scale:
    """A linear map onto pixels that never divides by zero and never scales to an infinity.

    Zero variance is the case that matters: a constant series (`lr` before warm-up ends, `mfu` on a
    stalled run, every bucket of a one-step run) has `lo == hi`, and the obvious
    `(v - lo) / (hi - lo)` is a division by zero at exactly the moment a dashboard is most likely to
    be open. The band is padded to a visible height instead, and the axis labels still say the true
    constant.
    """

    lo: float
    hi: float
    px_lo: float
    px_hi: float

    @staticmethod
    def of(values: Iterable[float | None], px_lo: float, px_hi: float, *,
           pad_frac: float = 0.08) -> Scale:
        vals = [float(v) for v in values if v is not None and math.isfinite(float(v))]
        if not vals:
            return Scale(0.0, 1.0, px_lo, px_hi)
        lo, hi = min(vals), max(vals)
        if lo == hi:
            # A constant series still has to occupy the plot: give it a symmetric window whose size
            # is a fraction of the value itself, or 1.0 when the value is zero.
            delta = abs(lo) * 0.5 or 1.0
            return Scale(*_finite_window(lo - delta, hi + delta, lo, hi), px_lo, px_hi)
        pad = (hi - lo) * pad_frac
        # `(hi - lo)` can overflow to infinity for values near the float range — a single 1e308 in a
        # column is enough — and an infinite bound makes every pixel a NaN. Fall back to the
        # unpadded extremes, which are finite by construction because they came from the data.
        return Scale(*_finite_window(lo - pad, hi + pad, lo, hi), px_lo, px_hi)

    def px(self, value: float) -> float:
        span = self.hi - self.lo
        if span <= 0 or not math.isfinite(span):
            return (self.px_lo + self.px_hi) / 2.0
        t = (float(value) - self.lo) / span
        out = self.px_lo + (self.px_hi - self.px_lo) * t
        # The last line of defence: a coordinate a browser cannot parse silently drops the whole
        # path, so an unplottable value must become a point in the middle rather than a hole.
        return out if math.isfinite(out) else (self.px_lo + self.px_hi) / 2.0

    def clamped(self, value: float) -> float:
        p = self.px(value)
        return min(max(p, min(self.px_lo, self.px_hi)), max(self.px_lo, self.px_hi))


@dataclass(frozen=True)
class ReferenceLine:
    """A horizontal line drawn from a pre-registered number, with its provenance in the label.

    Every one of these comes out of `config/gates.toml` or `whitepaper.md` through
    `scmd.report.queries`, never out of a literal in this file. A reference line whose value was
    transcribed is a line that keeps being drawn after the pin it quotes has moved — `[S9]`'s four
    throughput pins moved on 2026-08-03, and a hardcoded 135.7 ms would still be sitting beside a
    341.9 ms run.
    """

    value: float
    label: str
    kind: str = "ref"              # 'ref' | 'limit'


def _segments(buckets: Sequence[Bucket]) -> list[list[Bucket]]:
    """Split at the gaps. See the module docstring: a resume must not be drawn as a straight line."""
    usable = [b for b in buckets if b.has_value]
    if not usable:
        return []
    spans = sorted(max(1, b.x_hi - b.x_lo + 1) for b in usable)
    median_span = spans[len(spans) // 2]
    out: list[list[Bucket]] = [[usable[0]]]
    for prev, cur in zip(usable, usable[1:]):
        if cur.x_lo - prev.x_hi > GAP_FACTOR * median_span:
            out.append([cur])
        else:
            out[-1].append(cur)
    return out


def _axis(sx: Scale, sy: Scale, *, x_lo: int, x_hi: int, y_dp: int | None = None) -> str:
    """Three y ticks and three x ticks. Deliberately sparse — a committed report is read, not
    zoomed."""
    parts: list[str] = []
    for frac in (0.0, 0.5, 1.0):
        v = sy.lo + (sy.hi - sy.lo) * frac
        y = sy.px(v)
        parts.append(f'<line class="grid" x1="{PAD_L}" y1="{_c(y)}" '
                     f'x2="{WIDTH - PAD_R}" y2="{_c(y)}"/>')
        parts.append(f'<text class="tick" x="{PAD_L - 8}" y="{_c(y + 3.5)}" '
                     f'text-anchor="end">{esc(fmt(v, dp=y_dp))}</text>')
    for frac in (0.0, 0.5, 1.0):
        v = x_lo + (x_hi - x_lo) * frac
        x = sx.px(v)
        anchor = "start" if frac == 0.0 else ("end" if frac == 1.0 else "middle")
        parts.append(f'<text class="tick" x="{_c(x)}" y="{HEIGHT - 8}" '
                     f'text-anchor="{anchor}">{esc(fmt(int(v)))}</text>')
    return "".join(parts)


def _reference_marks(refs: Sequence[ReferenceLine], sy: Scale) -> str:
    parts: list[str] = []
    for ref in refs:
        if not math.isfinite(ref.value):
            continue
        y = sy.clamped(ref.value)
        cls = "refline limit" if ref.kind == "limit" else "refline"
        parts.append(f'<line class="{cls}" x1="{PAD_L}" y1="{_c(y)}" x2="{WIDTH - PAD_R}" '
                     f'y2="{_c(y)}"/>')
        parts.append(f'<text class="reflabel" x="{WIDTH - PAD_R + 6}" y="{_c(y + 3.5)}">'
                     f'{esc(ref.label)}</text>')
    return "".join(parts)


def _frame(title: str, subtitle: str, body: str, attrs: str) -> str:
    return (f'<svg class="chart" width="{WIDTH}" height="{HEIGHT}" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" {attrs}>'
            f'<title>{esc(title)}</title>'
            f'<text class="ctitle" x="{PAD_L}" y="16">{esc(title)}</text>'
            f'<text class="csub" x="{WIDTH - PAD_R}" y="16" text-anchor="end">{esc(subtitle)}</text>'
            f'{body}</svg>')


def _empty(title: str, why: str, key: str) -> str:
    """An empty chart says WHY it is empty. A blank rectangle and a broken query look identical."""
    body = (f'<rect class="plot" x="{PAD_L}" y="{PAD_T}" width="{WIDTH - PAD_L - PAD_R}" '
            f'height="{HEIGHT - PAD_T - PAD_B}"/>'
            f'<text class="empty" x="{WIDTH / 2}" y="{HEIGHT / 2}" text-anchor="middle">'
            f'{esc(why)}</text>')
    return _frame(title, "", body, f'data-k="{esc(key)}" data-empty="1" data-n="0"')


def band_chart(series: Series, *, title: str, key: str | None = None,
               refs: Sequence[ReferenceLine] = (), y_dp: int | None = None,
               x_label: str = "step") -> str:
    """One downsampled column: the min/max band, the mean on top, and the reference lines.

    The `data-*` attributes on the returned `<svg>` are the chart's own claim about what it drew,
    and they are what the parse-back test compares against SQL. `data-lo`/`data-hi` are the drawn
    ENVELOPE — if they ever differ from `MIN(col)`/`MAX(col)` the downsampling has lost a spike, and
    that is `[S13].downsample_preserves_envelope` failing rather than a cosmetic difference.
    """
    k = key or f"series.{series.run_id}.{series.key}"
    if series.is_empty:
        why = ("no rows for this run yet" if series.n_rows == 0
               else f"{series.n_rows:,} rows, none with a usable value")
        return _empty(title, why, k)

    segments = _segments(series.buckets)
    sx = Scale(float(series.x_lo), float(max(series.x_hi, series.x_lo + 1)),
               float(PAD_L), float(WIDTH - PAD_R))
    y_values: list[float | None] = []
    for b in series.buckets:
        y_values.extend((b.lo, b.hi))
    y_values.extend(r.value for r in refs if math.isfinite(r.value))
    sy = Scale.of(y_values, float(HEIGHT - PAD_B), float(PAD_T))

    parts = [f'<rect class="plot" x="{PAD_L}" y="{PAD_T}" width="{WIDTH - PAD_L - PAD_R}" '
             f'height="{HEIGHT - PAD_T - PAD_B}"/>',
             _axis(sx, sy, x_lo=series.x_lo, x_hi=series.x_hi, y_dp=y_dp)]

    for seg in segments:
        # The band: forwards along the maxima, backwards along the minima, closed. One polygon per
        # segment, so a gap is a gap in the fill too and not a wedge across it.
        top = " ".join(f"{_c(sx.px((b.x_lo + b.x_hi) / 2))},{_c(sy.px(b.hi))}"       # type: ignore
                       for b in seg)
        bottom = " ".join(f"{_c(sx.px((b.x_lo + b.x_hi) / 2))},{_c(sy.px(b.lo))}"    # type: ignore
                          for b in reversed(seg))
        parts.append(f'<polygon class="band" points="{top} {bottom}"/>')
    for seg in segments:
        pts = " ".join(f"{_c(sx.px((b.x_lo + b.x_hi) / 2))},{_c(sy.px(b.mean))}"     # type: ignore
                       for b in seg if b.mean is not None)
        if pts:
            parts.append(f'<polyline class="mean" points="{pts}"/>')
    parts.append(_reference_marks(refs, sy))

    gaps = max(0, len(segments) - 1)
    sub_bits = [f"{series.n_rows:,} rows → {len(series.buckets)} buckets"]
    if gaps:
        sub_bits.append(f"{gaps} gap{'s' if gaps > 1 else ''}")
    if series.n_nonfinite:
        sub_bits.append(f"{series.n_nonfinite:,} non-finite not drawn")
    attrs = (f'data-k="{esc(k)}" data-lo="{data_value(series.lo)}" '
             f'data-hi="{data_value(series.hi)}" data-mean="{data_value(series.mean)}" '
             f'data-n="{series.n_values}" data-rows="{series.n_rows}" '
             f'data-nonfinite="{series.n_nonfinite}" data-buckets="{len(series.buckets)}" '
             f'data-gaps="{gaps}" data-x-lo="{series.x_lo}" data-x-hi="{series.x_hi}" '
             f'data-x-label="{esc(x_label)}"')
    return _frame(title, " · ".join(sub_bits), "".join(parts), attrs)


def small_multiple(series: Series, *, title: str, w: int = 214, h: int = 96) -> str:
    """One `loss_by_t` bucket, small. Ten of these, never one aggregate.

    §6 weights the loss by `1/t` over `t ~ U(0.001, 0.999)`, so the extreme bucket carries a
    thousand times the weight of the middle one and can diverge alone: the aggregate loss stays flat
    while bucket 0 climbs, which is R8's exact signature and is invisible in any single curve. The
    band is kept here too — at this size the mean alone would be a smooth line through a spike.
    """
    k = f"series.{series.run_id}.{series.key}"
    pl, pr, pt, pb = 6, 6, 16, 10
    if series.is_empty:
        return (f'<svg class="mini" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
                f'data-k="{esc(k)}" data-empty="1" data-n="0">'
                f'<title>{esc(title)}</title>'
                f'<text class="minititle" x="{pl}" y="11">{esc(title)}</text>'
                f'<text class="empty" x="{w / 2}" y="{h / 2}" text-anchor="middle">no data</text>'
                f'</svg>')
    sx = Scale(float(series.x_lo), float(max(series.x_hi, series.x_lo + 1)), float(pl),
               float(w - pr))
    ys: list[float | None] = []
    for b in series.buckets:
        ys.extend((b.lo, b.hi))
    sy = Scale.of(ys, float(h - pb), float(pt))
    parts: list[str] = []
    for seg in _segments(series.buckets):
        top = " ".join(f"{_c(sx.px((b.x_lo + b.x_hi) / 2))},{_c(sy.px(b.hi))}"       # type: ignore
                       for b in seg)
        bot = " ".join(f"{_c(sx.px((b.x_lo + b.x_hi) / 2))},{_c(sy.px(b.lo))}"       # type: ignore
                       for b in reversed(seg))
        parts.append(f'<polygon class="band" points="{top} {bot}"/>')
        pts = " ".join(f"{_c(sx.px((b.x_lo + b.x_hi) / 2))},{_c(sy.px(b.mean))}"     # type: ignore
                       for b in seg if b.mean is not None)
        if pts:
            parts.append(f'<polyline class="mean" points="{pts}"/>')
    return (f'<svg class="mini" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'data-k="{esc(k)}" data-lo="{data_value(series.lo)}" '
            f'data-hi="{data_value(series.hi)}" data-mean="{data_value(series.mean)}" '
            f'data-n="{series.n_values}">'
            f'<title>{esc(title)}</title>'
            f'<text class="minititle" x="{pl}" y="11">{esc(title)}</text>'
            f'{"".join(parts)}</svg>')


def xy_chart(arms: Sequence[tuple[str, Sequence[tuple[float, float]]]], *, title: str,
             x_label: str, y_label: str, key: str) -> str:
    """`compare.html`'s panel: one polyline per arm against a shared x.

    Points, not bands: these are eval points — a handful per run — and inventing an envelope for
    four measurements would dress up sparse evidence as a dense series.
    """
    drawn = [(name, [(x, y) for x, y in pts if math.isfinite(x) and math.isfinite(y)])
             for name, pts in arms]
    if not any(pts for _, pts in drawn):
        return _empty(title, "no eval points for either arm yet", key)
    xs = [x for _, pts in drawn for x, _ in pts]
    ys = [y for _, pts in drawn for _, y in pts]
    sx = Scale.of(xs, float(PAD_L), float(WIDTH - PAD_R), pad_frac=0.02)
    sy = Scale.of(ys, float(HEIGHT - PAD_B), float(PAD_T))
    parts = [f'<rect class="plot" x="{PAD_L}" y="{PAD_T}" width="{WIDTH - PAD_L - PAD_R}" '
             f'height="{HEIGHT - PAD_T - PAD_B}"/>',
             _axis(sx, sy, x_lo=int(min(xs)), x_hi=int(max(xs)))]
    for i, (name, pts) in enumerate(drawn):
        cls = f"arm arm{i}"
        if len(pts) > 1:
            line = " ".join(f"{_c(sx.px(x))},{_c(sy.px(y))}" for x, y in pts)
            parts.append(f'<polyline class="{cls}" points="{line}"/>')
        for x, y in pts:
            parts.append(f'<circle class="{cls}" cx="{_c(sx.px(x))}" cy="{_c(sy.px(y))}" r="3"/>')
        parts.append(f'<text class="{cls} armlabel" x="{WIDTH - PAD_R + 6}" '
                     f'y="{20 + i * 16}">{esc(name)}</text>')
    sub = f"{y_label} vs {x_label}"
    attrs = (f'data-k="{esc(key)}" data-arms="{esc("|".join(n for n, _ in drawn))}" '
             f'data-n="{sum(len(p) for _, p in drawn)}" data-x-label="{esc(x_label)}"')
    return _frame(title, sub, "".join(parts), attrs)


def badge(text: str, kind: str) -> str:
    """A coloured label. `kind` is a CLASS, never a colour — the palette lives in the stylesheet so
    that a dark-mode override cannot turn a red badge green."""
    return f'<span class="badge {esc(kind)}">{esc(text)}</span>'


__all__ = [
    "COORD_DP",
    "FONT_STACK",
    "GAP_FACTOR",
    "HEIGHT",
    "WIDTH",
    "ReferenceLine",
    "Scale",
    "badge",
    "band_chart",
    "data_value",
    "esc",
    "fmt",
    "num",
    "small_multiple",
    "xy_chart",
]
