"""Write-time sha256 sidecars: `<file>.sha256` beside a file, written by the file's WRITER right after
it closes it, so a later reader can prove which bytes it read (S50 #23 / #15).

ONE contract, read by one function (`read_sha256_sidecar`) for every reader — the verifier
(`scmd.lean.v5e_verify.check_sha256_sidecar`, which refuses moved bytes) and the scorer
(`scmd.eval.v5e_score.provenance_of`, which records a status row):

  * the sidecar's text, stripped, is EITHER a JSON object whose `sha256` field is the digest, OR
    text whose first whitespace-separated token is the digest — so a bare hex line and `sha256sum`
    output (`<hex>  <basename>`) are both accepted as they stand;
  * the digest is the lowercase hex sha256 of the file's bytes (64 characters; upper case is
    folded);
  * anything else — an empty file, a JSON object without a well-formed `sha256`, a first token that
    is not 64 hex characters — is MALFORMED, never "absent" and never a match.

The writer (`write_sha256_sidecar`) emits `sha256sum` format. Stdlib only: `import scmd` must work on
a bare interpreter.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

#: `<file>` + this is the file's sidecar
SHA256_SIDECAR_SUFFIX = ".sha256"
#: `sidecar_status`'s answers: the sidecar agrees / there is none / it disagrees / it is unreadable
SIDECAR_VERIFIED, SIDECAR_ABSENT, SIDECAR_MISMATCH, SIDECAR_MALFORMED = (
    "verified", "absent", "mismatch", "malformed")

_HEX = frozenset("0123456789abcdef")


def sidecar_path(path: str | Path) -> Path:
    return Path(str(path) + SHA256_SIDECAR_SUFFIX)


def file_sha256(path: str | Path) -> str:
    """The lowercase hex sha256 of a file's bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_sha256_sidecar(path: str | Path) -> str:
    """`<path>.sha256` in `sha256sum` format (`<hex>  <basename>`). Returns the hex digest."""
    path = Path(path)
    d = file_sha256(path)
    sidecar_path(path).write_text(f"{d}  {path.name}\n", encoding="utf-8")
    return d


def parse_sha256_sidecar(text: str) -> str:
    """The digest a sidecar's TEXT records, or `""` when it carries no well-formed one (the module
    docstring's contract)."""
    text = text.strip()
    cand = ""
    if text.startswith("{"):
        try:
            obj = json.loads(text)
        except ValueError:
            obj = None
        cand = str(obj.get("sha256") or "") if isinstance(obj, dict) else ""
    elif text:
        cand = text.split()[0]
    cand = cand.lower()
    return cand if len(cand) == 64 and set(cand) <= _HEX else ""


def read_sha256_sidecar(path: str | Path) -> str | None:
    """The digest `<path>.sha256` records; None when there is no sidecar; `""` when it exists and is
    malformed."""
    sp = sidecar_path(path)
    if not sp.is_file():
        return None
    return parse_sha256_sidecar(sp.read_text("utf-8", errors="replace"))


def sidecar_status(path: str | Path) -> tuple[str, str, str | None]:
    """`(sha256 of the file now, status, the digest the sidecar records or None)`; `status` is one
    of `SIDECAR_VERIFIED`, `SIDECAR_ABSENT`, `SIDECAR_MISMATCH`, `SIDECAR_MALFORMED`."""
    actual = file_sha256(path)
    rec = read_sha256_sidecar(path)
    status = (SIDECAR_ABSENT if rec is None else SIDECAR_MALFORMED if rec == "" else
              SIDECAR_VERIFIED if rec == actual else SIDECAR_MISMATCH)
    return actual, status, rec or None


__all__ = ["SHA256_SIDECAR_SUFFIX", "SIDECAR_ABSENT", "SIDECAR_MALFORMED", "SIDECAR_MISMATCH",
           "SIDECAR_VERIFIED", "file_sha256", "parse_sha256_sidecar", "read_sha256_sidecar",
           "sidecar_path", "sidecar_status", "write_sha256_sidecar"]
