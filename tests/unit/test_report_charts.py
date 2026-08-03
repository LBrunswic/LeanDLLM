"""The SVG layer — what a chart must not do to the series it is given.

A chart is where a measurement becomes a picture, and every failure here is a picture that is
plausible and wrong: a spike averaged away, a resume drawn as a straight line, an axis scaled to an
infinity so every real point lands on one row of pixels, a constant series that divides by zero the
moment someone opens the dashboard on a stalled run.

The two structural ones are asserted on the STRING, because the string is the artifact: the band is
a `<polygon>` and the mean is a `<polyline>` on top of it, and the whole file contains no URL of any
kind — including the SVG namespace declaration, which is a URL that would never be fetched and is
omitted anyway so the gate has no exception in it.
"""

from __future__ import annotations

import math
import re

from scmd.report import charts as C
from scmd.report.queries import Bucket, Series


def series(*, values: list[tuple[int, float]], key: str = "loss",
           nonfinite: int = 0) -> Series:
    """One bucket per (x, value) pair, so a test can place a spike exactly where it wants one."""
    buckets = tuple(Bucket(x_lo=x, x_hi=x, n_rows=1, n_values=1, lo=v, hi=v, mean=v)
                    for x, v in values)
    return Series(key=key, run_id="r0", buckets=buckets, n_rows=len(values),
                  n_values=len(values), n_nonfinite=nonfinite)


def band(*, x: int, lo: float, hi: float, mean: float, n: int = 10) -> Bucket:
    return Bucket(x_lo=x, x_hi=x + 9, n_rows=n, n_values=n, lo=lo, hi=hi, mean=mean)


# ══ the band ═════════════════════════════════════════════════════════════════════════════════════
def test_the_band_is_drawn_and_the_mean_is_drawn_on_top_of_it():
    """Mean alone is the failure `[S13].downsample_preserves_envelope` exists to prevent, and it is
    checkable on the markup: a chart with no `<polygon>` has no envelope."""
    s = Series(key="grad_norm_preclip", run_id="r0",
               buckets=tuple(band(x=i * 10, lo=0.4, hi=0.4 + (9.0 if i == 3 else 0.2), mean=0.5)
                             for i in range(8)),
               n_rows=80, n_values=80, n_nonfinite=0)
    svg = C.band_chart(s, title="grad norm")
    assert '<polygon class="band"' in svg
    assert '<polyline class="mean"' in svg
    assert svg.index('<polygon class="band"') < svg.index('<polyline class="mean"'), (
        "the mean must be painted after the band, or the envelope hides the line it explains")
    assert 'data-hi="9.4"' in svg and 'data-lo="0.4"' in svg


def test_the_chart_reports_the_envelope_it_drew_as_machine_readable_attributes():
    """This is what makes "parse the numbers back out of the HTML" possible for a picture. A chart
    whose axis is right and whose data is stale fails on these, and a golden blob would only have
    said the bytes changed."""
    s = series(values=[(0, 1.0), (1, 3.0), (2, 2.0)])
    svg = C.band_chart(s, title="loss")
    assert re.search(r'data-lo="1\.0"', svg) and re.search(r'data-hi="3\.0"', svg)
    assert re.search(r'data-mean="2\.0"', svg)
    assert 'data-n="3"' in svg and 'data-rows="3"' in svg


def test_a_gap_breaks_the_path_instead_of_inventing_a_trajectory_across_it():
    """A crash and a resume leave two islands. One polyline through both would draw an hour of
    training that never happened."""
    joined = series(values=[(0, 1.0), (1, 1.1), (2, 1.2), (3, 1.3)])
    split = series(values=[(0, 1.0), (1, 1.1), (900, 1.2), (901, 1.3)])
    assert C.band_chart(joined, title="loss").count('<polyline class="mean"') == 1
    assert C.band_chart(split, title="loss").count('<polyline class="mean"') == 2
    assert 'data-gaps="1"' in C.band_chart(split, title="loss")


def test_a_zero_variance_series_renders_instead_of_dividing_by_zero():
    """A constant series is not exotic: `lr` before warm-up ends, `mfu` on a stalled run, and every
    single-step run. This is the moment a dashboard is most likely to be open."""
    flat = series(values=[(i, 2.5) for i in range(5)])
    svg = C.band_chart(flat, title="lr")
    assert "nan" not in svg.lower() and "inf" not in svg.lower()
    assert '<polyline class="mean"' in svg
    zero = series(values=[(i, 0.0) for i in range(5)])
    assert "nan" not in C.band_chart(zero, title="zero").lower()


def test_an_empty_series_says_why_it_is_empty():
    """A blank rectangle and a broken query look identical, and one of them is a bug someone should
    be told about."""
    empty = Series(key="loss", run_id="r0", buckets=(), n_rows=0, n_values=0, n_nonfinite=0)
    svg = C.band_chart(empty, title="loss")
    assert 'data-empty="1"' in svg and "no rows for this run yet" in svg
    all_null = Series(key="loss", run_id="r0",
                      buckets=(Bucket(0, 9, 10, 0, None, None, None),),
                      n_rows=10, n_values=0, n_nonfinite=0)
    assert "none with a usable value" in C.band_chart(all_null, title="loss")


def test_a_non_finite_bound_is_not_drawn_and_the_count_is_printed():
    """An infinity in the axis collapses every real point onto one line — an empty-looking chart
    with no error anywhere."""
    s = series(values=[(0, 1.0), (1, 2.0)], nonfinite=3)
    svg = C.band_chart(s, title="loss")
    assert "3 non-finite not drawn" in svg
    assert "inf" not in svg.lower()


def test_a_reference_line_outside_the_data_range_is_clamped_into_the_plot():
    """§2.2's MFU reference and `[S9]`'s VRAM bound can both sit far outside a smoke run's range.
    Rescaling the whole chart to fit a reference would flatten the data; dropping it would remove
    the comparison the chart exists for. It is clamped, and it keeps its label."""
    s = series(values=[(0, 0.01), (1, 0.02)], key="mfu")
    svg = C.band_chart(s, title="MFU", refs=[C.ReferenceLine(0.33, "§2.2 [m] 0.33")])
    assert 'class="refline"' in svg and "§2.2 [m] 0.33" in svg
    ys = [float(m) for m in re.findall(r'<line class="refline" x1="\d+" y1="([\d.]+)"', svg)]
    assert ys and all(C.PAD_T <= y <= C.HEIGHT - C.PAD_B for y in ys)


# ══ no URLs, ever ════════════════════════════════════════════════════════════════════════════════
def test_no_chart_emits_a_url_not_even_the_svg_namespace():
    """`[S13].external_urls_max = 0` with no exceptions in it. HTML5's parser puts inline `<svg>`
    into the SVG namespace by itself, so the `xmlns` declaration — which IS a URL — is pure cost."""
    s = series(values=[(0, 1.0), (1, 2.0)])
    for svg in (C.band_chart(s, title="t"), C.small_multiple(s, title="t0"),
                C.xy_chart([("a", [(0.0, 0.1), (1.0, 0.2)])], title="t", x_label="x",
                           y_label="y", key="k")):
        assert "xmlns" not in svg
        assert "http" not in svg and "//" not in svg


# ══ formatting ═══════════════════════════════════════════════════════════════════════════════════
def test_a_missing_value_is_an_em_dash_and_never_a_zero():
    """`0.0` is what a naive formatter prints for both a zero and an absent number, and they are
    different facts — one of them means the instrument did not fire."""
    assert C.fmt(None) == "—"
    assert C.fmt(0.0) == "0"
    assert C.fmt(float("nan")) == "non-finite" and C.fmt(float("inf")) == "non-finite"
    assert C.fmt(1234567) == "1,234,567"


def test_the_data_value_round_trips_exactly_while_the_display_is_rounded():
    """The parse-back test compares numbers, not rounded strings, so `data-v` carries `repr` and the
    text carries something a human can read."""
    v = 0.123456789012345
    span = C.num("k", v)
    assert f'data-v="{v!r}"' in span
    assert float(re.search(r'data-v="([^"]+)"', span).group(1)) == v
    assert ">0.123457<" in span


def test_escaping_covers_quotes_so_a_run_id_cannot_break_the_markup():
    """Run ids, notes and rule text come out of a database this module does not own."""
    span = C.num('a"b&c<d', 1.0)
    assert 'data-k="a&quot;b&amp;c&lt;d"' in span


def test_coordinates_are_rounded_so_two_renders_do_not_differ_in_float_noise():
    """`repr(float)` is 17 significant digits of noise in the diff of a committed report, and the
    diff is the thing that has to stay readable."""
    s = series(values=[(0, 1.0 / 3.0), (1, 2.0 / 7.0)])
    svg = C.band_chart(s, title="loss")
    coords = re.findall(r'points="([^"]+)"', svg)
    for group in coords:
        for pair in group.split():
            for part in pair.split(","):
                assert len(part.split(".")[-1]) <= C.COORD_DP or "." not in part


def test_the_scale_never_returns_a_non_finite_pixel():
    """Every path through `Scale` — empty, constant, zero, negative — has to produce a number a
    browser can parse."""
    for values in ([], [1.0], [0.0, 0.0], [-3.0, -3.0], [1e308, -1e308]):
        sc = C.Scale.of(values, 0.0, 100.0)
        for v in (values or [0.0]):
            assert math.isfinite(sc.px(v))
        assert math.isfinite(sc.lo) and math.isfinite(sc.hi)


def test_the_xy_chart_labels_each_arm_and_survives_one_point_per_arm():
    """`compare.html` is usually looked at long before either arm has more than a couple of eval
    points, and a panel that needs two points to draw anything would be blank exactly then."""
    svg = C.xy_chart([("scmd", [(1.0, 0.2)]), ("ar", [(1.0, 0.1), (2.0, 0.15)])],
                     title="equal params", x_label="token presentations", y_label="pass@1",
                     key="compare.x")
    assert "scmd" in svg and "ar" in svg
    assert svg.count("<circle") == 3
    assert 'data-arms="scmd|ar"' in svg


def test_the_badge_class_carries_the_status_and_not_a_colour():
    """A palette lives in the stylesheet so a dark-mode override cannot turn a red badge green."""
    assert C.badge("RED", "bad") == '<span class="badge bad">RED</span>'
    assert "#" not in C.badge("green", "ok")
