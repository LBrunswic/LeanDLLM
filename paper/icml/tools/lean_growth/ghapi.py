"""Minimal GitHub REST client (stdlib only) with rate-limit handling and an on-disk cache.

Token comes from `gh auth token`. Every successful GET is cached under
$LEAN_GROWTH_WORK/cache/ keyed by URL, so a re-run replays from disk and costs no quota.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

WORK = Path(os.environ.get("LEAN_GROWTH_WORK", "/data/scmd/scratch/lean-growth"))
CACHE = WORK / "cache"
API = "https://api.github.com"
_TOKEN = None
_last_search = 0.0


def token() -> str:
    global _TOKEN
    if _TOKEN is None:
        _TOKEN = subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    return _TOKEN


def _cache_path(url: str) -> Path:
    h = hashlib.sha256(url.encode()).hexdigest()
    return CACHE / h[:2] / f"{h}.json"


def get(path: str, params: dict | None = None, *, use_cache: bool = True, allow_404: bool = True):
    """GET an API path; returns parsed JSON, or None on 404/409 (empty repo) when allowed."""
    global _last_search
    url = path if path.startswith("http") else API + path
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    cp = _cache_path(url)
    if use_cache and cp.exists():
        return json.loads(cp.read_text())["body"]
    is_search = "/search/" in url
    for attempt in range(8):
        if is_search:
            wait = 2.15 - (time.time() - _last_search)
            if wait > 0:
                time.sleep(wait)
            _last_search = time.time()
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {token()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "scmd-lean-growth",
        })
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = json.loads(r.read())
                rem = int(r.headers.get("X-RateLimit-Remaining", "1000"))
                reset = int(r.headers.get("X-RateLimit-Reset", "0"))
                if not is_search and rem < 50:
                    time.sleep(max(0, reset - time.time()) + 5)
        except urllib.error.HTTPError as e:
            if e.code in (404, 409, 451) and allow_404:
                body = None
                break
            if e.code in (403, 429):
                reset = int(e.headers.get("X-RateLimit-Reset", "0") or 0)
                ra = int(e.headers.get("Retry-After", "0") or 0)
                time.sleep(max(ra, reset - time.time(), 30 * (attempt + 1)) + 2)
                continue
            if e.code >= 500 or e.code == 422 and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(5 * (attempt + 1))
            continue
        break
    else:
        raise RuntimeError(f"giving up on {url}")
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps({"url": url, "fetched": time.time(), "body": body}))
    return body


def graphql(query: str, use_cache: bool = True):
    """POST a GraphQL query (separate 5,000-point/h budget); cached by query text.
    Returns (data, errors); raises on transport failure after retries."""
    key = "graphql:" + query
    cp = _cache_path(key)
    if use_cache and cp.exists():
        b = json.loads(cp.read_text())["body"]
        return b.get("data"), b.get("errors")
    for attempt in range(6):
        req = urllib.request.Request(API + "/graphql", data=json.dumps({"query": query}).encode(),
                                     headers={"Authorization": f"Bearer {token()}",
                                              "User-Agent": "scmd-lean-growth"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504):
                return None, [{"message": f"HTTP {e.code}"}]
            if e.code in (403, 429):
                return None, [{"message": f"HTTP {e.code}", "type": "RATE_LIMITED"}]
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(5 * (attempt + 1))
            continue
        errs = body.get("errors") or []
        if any(e.get("type") == "RATE_LIMITED" for e in errs):
            return None, errs  # caller falls back to REST rather than waiting
        if body.get("data") is not None and not any("timeout" in str(e).lower() for e in errs):
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(json.dumps({"url": key[:200], "fetched": time.time(), "body": body}))
        return body.get("data"), errs
    raise RuntimeError("graphql giving up")
