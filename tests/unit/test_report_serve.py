"""The server: loopback only, read-only, and a `<meta refresh>` as the entire live mechanism.

Three properties are asserted against a REAL socket rather than by calling the handler directly,
because the interesting failures are all at that boundary: a bind address that publishes an
unauthenticated view of the project from node1's public IP, a write method that exists, and a
`sqlite3.Connection` used from a thread that did not create it — which `ThreadingHTTPServer` makes
routine and which a direct handler call would never reach.
"""

from __future__ import annotations

import threading
import urllib.request
from http.client import HTTPConnection
from pathlib import Path

import pytest

from scmd.report import serve as S
from scmd.report.queries import StoreView
from scmd.report.render import PAGE_MAIN, PAGE_MD, REFRESH_SECONDS

from test_report_queries import build, step, view


def running(tmp: Path, *, live: bool = True, sub: str = "store") -> S.ServerHandle:
    """A server over a fresh store under `tmp/sub` — one directory per server, because S12 refuses a
    re-logged step and two calls in one test would otherwise collide on step 0."""
    root = tmp / sub
    root.mkdir(parents=True, exist_ok=True)
    build(root, steps=[step(i) for i in range(40)])
    factory = S.factory_for(root / "m.sqlite3", runs_root=root / "runs")
    return S.serve_background(factory, port=0, live=live)


def get(handle: S.ServerHandle, path: str) -> tuple[int, str]:
    con = HTTPConnection("127.0.0.1", handle.port, timeout=10)
    try:
        con.request("GET", path)
        r = con.getresponse()
        return r.status, r.read().decode("utf-8")
    finally:
        con.close()


def test_the_dashboard_serves_every_page_it_renders(tmp_path):
    h = running(tmp_path)
    try:
        for path in ("/", "/index.html", f"/{PAGE_MAIN}", "/compare.html", "/scoreboard.html",
                     f"/{PAGE_MD}"):
            status, body = get(h, path)
            assert status == 200, path
            assert body.strip()
    finally:
        h.stop()


def test_the_meta_refresh_is_present_live_and_absent_frozen(tmp_path):
    """That one line is the whole live mechanism: no websocket, no poller, nothing to install on
    either side of an `ssh -L` tunnel."""
    h = running(tmp_path, live=True, sub="live")
    try:
        assert f'<meta http-equiv="refresh" content="{REFRESH_SECONDS}">' in get(h, "/")[1]
    finally:
        h.stop()
    h = running(tmp_path, live=False, sub="frozen")
    try:
        assert '<meta http-equiv="refresh"' not in get(h, "/")[1]
    finally:
        h.stop()


def test_a_write_method_is_refused_rather_than_merely_harmless(tmp_path):
    """The store beneath is `mode=ro` anyway, so a POST could not write. The surface is refused all
    the same: a dashboard that can launch runs can corrupt runs, and "it happens to be harmless" is
    a property of today's implementation."""
    h = running(tmp_path)
    try:
        con = HTTPConnection("127.0.0.1", h.port, timeout=10)
        try:
            con.request("POST", "/", body=b"x")
            assert con.getresponse().status == 405
        finally:
            con.close()
    finally:
        h.stop()


def test_an_unknown_path_is_a_404_and_never_a_file(tmp_path):
    """There is no path from a URL to the filesystem here — every byte returned was generated from
    the store — so there is no traversal surface to get wrong."""
    h = running(tmp_path)
    try:
        for path in ("/etc/passwd", "/../../etc/passwd", "/report.html.bak", "/static/x.css"):
            status, body = get(h, path)
            assert status == 404, path
            assert "root:" not in body
    finally:
        h.stop()


def test_the_favicon_is_answered_empty_rather_than_fetched_or_404d(tmp_path):
    h = running(tmp_path)
    try:
        con = HTTPConnection("127.0.0.1", h.port, timeout=10)
        try:
            con.request("GET", "/favicon.ico")
            r = con.getresponse()
            assert r.status == 204 and r.read() == b""
        finally:
            con.close()
    finally:
        h.stop()


def test_concurrent_requests_do_not_share_a_sqlite_connection_across_threads(tmp_path):
    """`ThreadingHTTPServer` hands each request to a new thread, and a `sqlite3.Connection` may only
    be used in the thread that created it. A view per SERVER would raise "SQLite objects created in
    a thread…" under a browser's parallel connections — i.e. only in front of someone else."""
    h = running(tmp_path)
    errors: list[BaseException] = []

    def hit() -> None:
        try:
            status, body = get(h, "/")
            assert status == 200 and "Traceback" not in body
        except BaseException as exc:            # noqa: BLE001 — recorded and re-raised below
            errors.append(exc)

    try:
        threads = [threading.Thread(target=hit) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        assert not errors, errors[:3]
    finally:
        h.stop()


def test_a_render_failure_returns_a_readable_500_rather_than_killing_the_viewer(tmp_path):
    """During a 57-hour run the dashboard is a viewer, not a participant. An exception must produce
    a page that says what happened, not a dead socket."""

    def broken() -> StoreView:
        raise RuntimeError("the store moved")

    h = S.serve_background(broken, port=0)
    try:
        status, body = get(h, "/")
        assert status == 500 and "the store moved" in body
        assert get(h, "/")[0] == 500, "the server must still be up after a failed render"
    finally:
        h.stop()


def test_binding_anywhere_but_the_loopback_is_refused(tmp_path):
    """node1 has a public IP and this server has no authentication. The access story is
    `ssh -N -L 8787:127.0.0.1:8787 node1`, and anything else has to be a deliberate edit."""
    build(tmp_path, steps=[step(0)])
    factory = S.factory_for(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")
    with pytest.raises(ValueError, match="refusing to bind"):
        S.build_server(factory, bind="0.0.0.0", port=0)
    srv = S.build_server(factory, bind="127.0.0.1", port=0)
    try:
        assert srv.server_address[0] == "127.0.0.1"
    finally:
        srv.server_close()


def test_the_served_page_is_the_same_bytes_the_renderer_produced(tmp_path):
    """The server is a transport. If it post-processed anything, the live page and the committed
    report would stop being the same artifact."""
    from scmd.report.render import render, stable_text

    h = running(tmp_path, live=False)
    try:
        served = get(h, "/")[1]
    finally:
        h.stop()
    with view(tmp_path / "store") as v:
        direct = render(v, live=False).pages[PAGE_MAIN]
    assert stable_text(served) == stable_text(direct)


def test_the_response_is_never_cached(tmp_path):
    """A cached live page shows a frozen run as a running one — the same failure `immutable=1` would
    cause one layer down."""
    h = running(tmp_path)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{h.port}/", timeout=10) as r:
            assert r.headers["Cache-Control"] == "no-store"
    finally:
        h.stop()
