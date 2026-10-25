"""The code-tree path's renderer, Lean half: a proof TREE to Lean text, through scmd-bench's
`"mode": "tree_print"` (D20; `doc/tree-train/proposal-sampler-eval.md` §2).

WHY LEAN PRINTS THE TREE. A tree model (`scmd.model.tree_sample`) emits a `Syntax` tree without the
grouping parens Lean restores itself. A Python printer measured R1 = 0.014 on such trees (X-064 M2b,
`strip_paren` printer-alone; `/data/scmd/data/x064/m2_mutants.json`), Lean's own parenthesizer then
printer v2 0.998607 (same file). So the text is Lean's: scmd-bench's oracle reads the positionless
tree (`ScmdOracle/TreeIn.lean`, the exporter's own JSON→`Syntax` reader, copied), runs the
parenthesizer, prints with printer v2, parses the print back in the declaration's scope and compares
the two trees modulo `paren` (`ScmdOracle/TreePrint.lean`). The printed text then goes, unchanged,
to kernel-mode verification (`scmd.lean.v5e_verify`), which is R2's path.

WHAT THIS MODULE DOES.
- The request/response contract (`build_request`, `classify_print`) and the tree JSON
  (`name_parts`, `positionless`, `ident`, `strip_paren`, `tree_sha`), including the ESCAPE node the
  data builder writes for a subtree the vocabulary does not cover (`ESCAPE_KIND`, `escape`: its text,
  parsed by the oracle in scope) and `oracle_json`, the data builder's plain tree in this encoding.
- `print_trees`: every distinct (target, tree) printed ONCE (identical-tree dedup by `tree_sha`, the
  same rule `v5e_verify.verify` applies to texts), packed into `scmdb rowcheck` calls by module as
  `verify` packs them, each `module_failed` bisected by `v5e_verify.check_bisect`.
- `bound_tree_rowcheck`: `scmd.lean.v5d_oracle.rowcheck` — the same spawn path the verifier uses —
  bound to the pinned checkout (`v5e_verify.check_pins`), refusing a checkout without the mode, and
  passing K10's per-request wall-clock limit (D21, `--request-timeout-s`) when one is asked for.
  CORPUS v6 (R22; WP-P3): with the verifier's `MemoryPolicy`, each call gets its modules' family's
  caps and a tree whose family needs more than the run's heavy cap (P2M: 64 GB) is answered
  `module_too_heavy` without a worker — the print half of `verify`'s up-front refusal — and
  `plan_calls` packs one family per call, as `verify` does.

Nothing here decides a proof's verdict: a print is a TEXT, and `v5e_verify` judges texts. A print
with `eq_p = false` is still a text (its share is reported; sampler-eval §6 Q6 is open), and a tree
the oracle could not print is a FAILURE class of its own, `tree_print_failed:<status>`
(`classify_print`), never silently dropped.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Hashable, Iterable, Mapping, Sequence

FORMAT = "scmd-tree-print/1"
#: the oracle's `tree_print` statuses (`ScmdOracle/TreePrint.lean`); only `printed` yields a text
STATUSES: tuple[str, ...] = ("printed", "bad_tree", "escape_parse_error", "print_error", "parse_back_error")
PRINTED = "printed"
#: the status `bound_tree_rowcheck` answers, without a worker, for a tree whose module's family needs
#: more memory than the run's `MemoryPolicy` can give it (`v5e_verify.V_MODULE_TOO_HEAVY`'s spelling)
TOO_HEAVY = "module_too_heavy"
#: the classifier prefix a failed print carries into a draw record's `decode_error`
FAIL_PREFIX = "tree_print_failed:"
#: the request members `tree_print` reads (`scmdb/rowcheck.py` `REQUEST_KEYS`)
SEP = "\n"
WIDTH = 100
#: the file whose presence says a scmd-bench checkout has the mode (branch `exp/tree-print` at v4.33.1;
#: `v6/wp-d` at v4.34.0, a re-implementation without `exp/proof-syntax-mut`, WP-I)
MODE_SOURCE = Path("lean/scmd-oracle/ScmdOracle/TreePrint.lean")

_NUM = re.compile(r"[0-9]+")


class TreePrintError(RuntimeError):
    pass


# ══ the tree JSON ════════════════════════════════════════════════════════════════════════════════
def name_parts(s: str) -> list[list]:
    """`Name.toString`'s output back to `nameJson` parts (`[["s", "Nat"], ["n", 3]]`): `[anonymous]`
    is the empty name, a `«…»` span is ONE component (Mathlib's `«term_+_»`), an unescaped ASCII-digit
    component is numeric (`Name.toString` escapes a string component of digits). The same function
    as scmd-bench `scmdb/tree_json.py`, which its tests pin."""
    if s == "[anonymous]":
        return []
    parts: list[list] = []
    i, n = 0, len(s)
    while True:
        if i < n and s[i] == "«":
            j = s.find("»", i + 1)
            if j < 0:
                raise ValueError(f"unterminated « in {s!r}")
            parts.append(["s", s[i + 1:j]])
            i = j + 1
        else:
            j = s.find(".", i)
            j = n if j < 0 else j
            comp = s[i:j]
            if not comp:
                raise ValueError(f"empty name component in {s!r}")
            parts.append(["n", int(comp)] if _NUM.fullmatch(comp) else ["s", comp])
            i = j
        if i == n:
            return parts
        if s[i] != ".":
            raise ValueError(f"unexpected {s[i]!r} after a component in {s!r}")
        i += 1


def positionless(t: Sequence) -> list:
    """A syntax-mode tree (`["node", kind, s, e, [children]]`, `["atom", v, s, e]`,
    `["ident", raw, val, s, e]`, `["missing"]`; X-064's stored format) as the positionless JSON
    `tree_print` reads (`["node", parts, [children]]`, `["atom", v]`, `["ident", raw, parts, []]`)."""
    tag = t[0]
    if tag == "node":
        return ["node", name_parts(t[1]), [positionless(c) for c in t[4]]]
    if tag == "atom":
        return ["atom", t[1]]
    if tag == "ident":
        return ["ident", t[1], name_parts(t[2]), []]
    if tag == "missing":
        return ["missing"]
    raise ValueError(f"not a syntax node: {tag!r}")


def ident(raw: str) -> list:
    """An identifier leaf as the PARSER builds it from the text `raw` (a rendered global name such as
    `_root_.Nat.succ`, a local, a field): its value is `raw` read as a name, with no
    pre-resolutions. This is how a renderer turns a resolved name into a leaf."""
    return ["ident", raw, name_parts(raw), []]


PAREN = [["s", "Lean"], ["s", "Parser"], ["s", "Term"], ["s", "paren"]]

#: the ESCAPE node's kind — the data builder's contract point (`scmd.data.tree.render.ESCAPE_KIND`,
#: "CONTRACT POINT THE LEAN READER MUST HONOUR") and the oracle's `TreeIn.escapeKind`. An escape is a
#: subtree the tree vocabulary does not cover, handed over as its Lean TEXT and parsed by the oracle in
#: the declaration's scope (`ScmdOracle/TreeEscape.lean`).
ESCAPE_KIND: tuple[str, str] = ("scmd", "escape")
#: an escape's category when it is the whole proof (a refused row, D6): the text from `:=` on
ROOT_ESCAPE = "proof"


def escape(category: str, text: str) -> list:
    """An escape node: `["node", [["s","scmd"],["s","escape"]], [["atom", category], ["atom", text]]]`.
    `category` is `term` / `tactic` / `conv`, `proof` (a root escape) or the slot key
    (`<owner kind>#<child path>`) when the slot has no category; the oracle parses `text` in it."""
    return ["node", [["s", c] for c in ESCAPE_KIND], [["atom", str(category)], ["atom", str(text)]]]


def oracle_json(plain: Sequence) -> list:
    """The data builder's PLAIN tree (`scmd.data.tree.render.to_plain`: `["node", kind, kids]`,
    `["atom", v]`, `["ident", raw, val]`, `["escape", category, text]`, kinds and values as
    `Name.toString` strings or raw spellings) as the JSON `tree_print` reads, names through
    `name_parts`. It is THE encoding: `scmd.data.tree.render.to_lean_json` calls it (one code path,
    tt2/render). A name is read as Lean prints it, so the `[anonymous]` of a re-inflated `hygieneInfo` is
    the EMPTY name (what the parser builds) and `_private.M.0.x`'s `0` is numeric; the data builder's
    first encoder made both one-component STRING names (`«[anonymous]»`), and a print can never come
    back `structEq` to those (eq_p 59/110 against 106/110 on tt/lean's gold escape rows; 16,738 of the
    sidecar's 178,717 rows encoded differently)."""
    tag = plain[0]
    if tag == "node":
        return ["node", name_parts(str(plain[1])), [oracle_json(c) for c in plain[2]]]
    if tag == "atom":
        return ["atom", plain[1]]
    if tag == "ident":
        return ["ident", plain[1], name_parts(str(plain[2])), []]
    if tag == "escape":
        return escape(plain[1], plain[2])
    if tag == "missing":
        return ["missing"]
    raise ValueError(f"not a plain tree node: {tag!r}")


def strip_paren(t: Sequence) -> list:
    """The positionless tree with every `Term.paren` (3 children) replaced by its term: the
    comparison `tree_print`'s `eq_p` makes (`Mut.stripW { paren := true }`), on the Python side."""
    if t[0] != "node":
        return list(t)
    if t[1] == PAREN and len(t[2]) == 3:
        return strip_paren(t[2][1])
    return ["node", t[1], [strip_paren(c) for c in t[2]]]


def tree_sha(tree: Any) -> str:
    """The identity of a tree for dedup and records: sha256 of its canonical JSON, 32 hex."""
    b = json.dumps(tree, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(b).hexdigest()[:32]


# ══ D24: equality modulo D12's choice collapse ═══════════════════════════════════════════════════
CHOICE = [["s", "choice"]]


def collapse_choice(t: Sequence) -> list:
    """The positionless tree with every `choice` node replaced by its FIRST alternative: D12's collapse
    (`scmd.data.tree.canon.rewrite`), applied to a tree in this module's encoding."""
    if t[0] != "node":
        return list(t)
    if t[1] == CHOICE and t[2]:
        return collapse_choice(t[2][0])
    return ["node", t[1], [collapse_choice(c) for c in t[2]]]


def is_escape(t: Sequence) -> bool:
    return t[0] == "node" and t[1] == [["s", c] for c in ESCAPE_KIND]


def eq_modulo_choice(sent: Sequence, parsed: Sequence) -> bool:
    """D24: `sent` and `parsed` equal modulo `paren` (what `eq_p` compares) AND modulo D12's choice
    collapse, a `choice` on either side counting as its first alternative. The tree model never emits a
    `choice` (D12), and the parser builds one again when it reads the print back, so `eq_p` is false on
    such a tree for a reason that is not a defect of the print (tt/lean's escape run: 3 of 4 `eq_p` false
    were Aesop's `choice`). An ESCAPE node in `sent` matches whatever subtree `parsed` has there: its text
    was parsed by Lean itself, in its category, in the declaration's scope (`ScmdOracle/TreeEscape.lean`),
    and the oracle already chose the escape parse that comes back `eq_p` where one does (`escape_combos`).
    Kernel acceptance of the printed text stays the binding criterion (R2); this is a diagnostic."""
    def go(a, b) -> bool:
        if is_escape(a):
            return True
        if a[0] != b[0]:
            return False
        if a[0] != "node":
            return list(a) == list(b)
        if a[1] != b[1] or len(a[2]) != len(b[2]):
            return False
        return all(go(x, y) for x, y in zip(a[2], b[2]))
    return go(strip_paren(collapse_choice(sent)), strip_paren(collapse_choice(parsed)))


def reparse_request(rid: Any, module: str, const: Sequence[Sequence[Any]], text: str, *,
                    sep: str = SEP) -> dict[str, Any]:
    """`"mode": "syntax"` on a PRINTED text (scmd-bench `ScmdOracle/RowCheck.lean` `syntaxProbe`): the
    declaration elaborated with `text` as its proof, and the proof's parse tree returned as `syntax`
    (`posSyntaxJson`). No goals and no round trip: only the tree is read. Its verdict is NOT a kernel
    verdict of record — `v5e_verify` judges texts."""
    return {"id": rid, "module": module, "const": [[k, p] for k, p in const], "mode": "syntax", "sep": sep,
            "proof": text, "goals": "none", "roundtrip": False}


@dataclass(frozen=True)
class Reparsed:
    """A printed text read back by Lean: its tree in this module's encoding (`positionless`), or None
    with the reason."""

    target: str
    proof_sha: str
    tree: Any
    why: str | None


def reparse_texts(items: Iterable[tuple[Any, str]], *, check: CheckFn, sep: str = SEP,
                  max_requests: int = 20000, max_per_module: int = 256,
                  progress: Callable[[str], None] | None = None) -> dict[tuple[str, str], Reparsed]:
    """`(target key, proof_sha) -> Reparsed` for each distinct (target, text), through `check` (a
    rowcheck bound to the tree-print checkout), packed and bisected as `print_trees` packs them."""
    from scmd.lean.v5e_verify import CheckLog, check_bisect, proof_sha

    uniq: dict[tuple[str, str], int] = {}
    reqs: list[dict] = []
    keys: list[tuple[str, str]] = []
    for target, text in items:
        k = (str(target.key), proof_sha(text))
        if k not in uniq:
            uniq[k] = len(keys)
            keys.append(k)
            reqs.append(reparse_request(len(reqs), target.module, target.const_json(), text, sep=sep))
    out: dict[tuple[str, str], Reparsed] = {}
    log = CheckLog()
    calls = plan_calls(reqs, max_requests=max_requests, max_per_module=max_per_module)
    for i, call in enumerate(calls):
        if progress:
            progress(f"reparse call {i + 1}/{len(calls)}: {len(call)} texts")
        for o in check_bisect(call, check, log=log):
            k = keys[int(o["id"])]
            syn = o.get("syntax")
            out[k] = Reparsed(k[0], k[1], positionless(syn) if syn else None,
                              None if syn else str(o.get("syntax_why") or o.get("status") or "no_syntax"))
    return out


def oracle_binary(scmd_bench: str | Path) -> dict[str, Any]:
    """WHICH BINARY a step ran: the checkout's `scmd-oracle` executable (`scmdb/rowcheck.py`
    `build_oracle`: `lean/scmd-oracle/.lake/build/bin/scmd-oracle`, rebuilt by `lake build` at each
    call, a no-op on a clean built checkout), its sha256 and the checkout's commit."""
    from scmd.lean.v5d_oracle import scmd_bench_commit

    exe = Path(scmd_bench) / "lean" / "scmd-oracle" / ".lake" / "build" / "bin" / "scmd-oracle"
    out: dict[str, Any] = {"scmd_bench": str(scmd_bench), "commit": scmd_bench_commit(scmd_bench),
                           "binary": str(exe), "sha256": None}
    if exe.is_file():
        h = hashlib.sha256()
        with open(exe, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        out["sha256"] = h.hexdigest()
    return out


# ══ the request and the classifier ═══════════════════════════════════════════════════════════════
def build_request(rid: Any, module: str, const: Sequence[Sequence[Any]], tree: Any, *, sep: str = SEP,
                  width: int = WIDTH) -> dict[str, Any]:
    """One `"mode": "tree_print"` request (`→ {"id","module","const","mode":"tree_print","sep",
    "tree","width"}`, sampler-eval §2)."""
    return {"id": rid, "module": module, "const": [[k, p] for k, p in const], "mode": "tree_print",
            "sep": sep, "tree": tree, "width": int(width)}


def classify_print(res: Mapping[str, Any]) -> str | None:
    """None when the oracle printed a text; else the failure class `tree_print_failed:<status>`
    (`bad_tree`, `escape_parse_error`, `print_error`, `parse_back_error`, and the driver's own `timeout` /
    `module_failed`, which say the tree was never judged, and `bound_tree_rowcheck`'s `TOO_HEAVY`,
    which says it was never sent)."""
    st = str(res.get("status", ""))
    if st == PRINTED and isinstance(res.get("printed"), str):
        return None
    return FAIL_PREFIX + (st or "no_status")


# ══ the pass ═════════════════════════════════════════════════════════════════════════════════════
CheckFn = Callable[[list[dict]], tuple[list[dict], dict]]


@dataclass(frozen=True)
class PrintItem:
    """One tree to print. `key` is the caller's (a draw's `(target, draw)`, a gold row's id);
    `target` is a `v5e_verify.Target` (or anything with `.key`, `.module`, `.const_json()`)."""

    key: Hashable
    target: Any
    tree: Any


@dataclass(frozen=True)
class Printed:
    """One distinct (target, tree): what the oracle made of it."""

    target: str
    tree_sha: str
    status: str
    printed: str | None
    eq_p: bool | None
    guards: int | None
    print_ms: int | None
    failure: str | None
    #: the oracle's diagnostics (`paren_changed`, `eq_exact`, `p_parse_error`, `unknown_kinds`, …)
    extra: Mapping[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"target": self.target, "tree_sha": self.tree_sha, "status": self.status,
                "printed": self.printed, "eq_p": self.eq_p, "guards": self.guards,
                "print_ms": self.print_ms, "failure": self.failure, **dict(self.extra)}


#: oracle members kept in `Printed.extra` (the rest — `src`, `refs`, `tactics` — is the header's)
_EXTRA = ("paren_changed", "paren_error", "paren_hyg_fixed", "paren_tacseq_fixed", "eq_p_noguard", "eq_exact",
          "cdot_parens_in", "cdot_parens_out", "p_print_error", "p_parse_error", "p_diff", "unknown_kinds",
          "missing", "tree_error", "env_error", "escapes", "escape_via", "escape_alts", "escape_groups",
          "escape_combos", "escape_error", "detail", "request_ms")


@dataclass
class PrintResult:
    printed: list[Printed]
    #: per input item, in input order: its index into `printed`
    of_item: list[int]
    n_items: int
    n_unique: int
    calls: int
    bisect_calls: int
    wall_s: float
    summaries: list[dict] = field(default_factory=list)

    def for_item(self, i: int) -> Printed:
        return self.printed[self.of_item[i]]

    def counts(self) -> dict[str, int]:
        return dict(sorted(Counter(p.status for p in self.printed).items()))


def plan_calls(requests: list[dict], *, max_requests: int = 20000, max_per_module: int = 256) -> list[list[dict]]:
    """Requests packed into `rowcheck` calls exactly as `v5e_verify.verify` packs them: by module,
    at most `max_per_module` of one module per call, at most `max_requests` per call, never two
    groups of one module in one call (so a module is elaborated once per call), and never two module
    FAMILIES in one call (`family_of_module`: a call's memory caps are its family's under a
    `MemoryPolicy`, so a P2M module must not lift a mathlib batch to its caps). One family — every
    v5e pass — packs exactly as before (modules in name order)."""
    from scmd.lean.v5e_verify import family_of_module

    by_mod: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in requests:
        by_mod[(family_of_module(r["module"]), r["module"])].append(r)
    groups = [rs[i:i + max_per_module] for fm in sorted(by_mod)
              for rs in [by_mod[fm]] for i in range(0, len(rs), max_per_module)]
    calls: list[list[dict]] = [[]]
    for g in groups:
        if calls[-1] and (len(calls[-1]) + len(g) > max_requests
                          or any(r["module"] == g[0]["module"] for r in calls[-1])
                          or family_of_module(calls[-1][0]["module"]) != family_of_module(g[0]["module"])):
            calls.append([])
        calls[-1].extend(g)
    return [c for c in calls if c]


def print_trees(items: Iterable[PrintItem], *, check: CheckFn, sep: str = SEP, width: int = WIDTH,
                max_requests: int = 20000, max_per_module: int = 256,
                progress: Callable[[str], None] | None = None) -> PrintResult:
    """Print every distinct (target, tree) once; `check` is a `rowcheck` bound to a checkout with
    the mode (`bound_tree_rowcheck`, or a stub in tests)."""
    from scmd.lean.v5e_verify import CheckLog, check_bisect

    t0 = time.time()
    items = list(items)
    uniq: dict[tuple[str, str], int] = {}
    reqs: list[dict] = []
    keys: list[tuple[str, str]] = []
    of_item: list[int] = []
    for it in items:
        k = (str(it.target.key), tree_sha(it.tree))
        if k not in uniq:
            uniq[k] = len(keys)
            keys.append(k)
            reqs.append(build_request(len(reqs), it.target.module, it.target.const_json(), it.tree,
                                      sep=sep, width=width))
        of_item.append(uniq[k])
    out: list[Printed | None] = [None] * len(keys)
    log = CheckLog()
    calls = plan_calls(reqs, max_requests=max_requests, max_per_module=max_per_module)
    for i, call in enumerate(calls):
        if progress:
            progress(f"tree_print call {i + 1}/{len(calls)}: {len(call)} trees, "
                     f"{len({r['module'] for r in call})} modules")
        for o in check_bisect(call, check, log=log):
            rid = int(o["id"])
            st = str(o.get("status", ""))
            out[rid] = Printed(keys[rid][0], keys[rid][1], st,
                               o.get("printed") if isinstance(o.get("printed"), str) else None,
                               o.get("eq_p") if isinstance(o.get("eq_p"), bool) else None,
                               o.get("guards"), o.get("print_ms"), classify_print(o),
                               {k: o[k] for k in _EXTRA if k in o})
    missing = [i for i, p in enumerate(out) if p is None]
    if missing:
        raise TreePrintError(f"{len(missing)} trees got no answer (first request id {missing[0]})")
    return PrintResult([p for p in out if p is not None], of_item, len(items), len(keys), log.calls,
                       log.bisect_calls, round(time.time() - t0, 1), log.summaries)


def summarize(res: PrintResult) -> dict[str, Any]:
    """The pass's counts over DISTINCT trees: statuses, failure classes, `eq_p` among printed (and its
    false share, reported because such a print is still verified), guards fired, print time."""
    pr = [p for p in res.printed if p.status == PRINTED]
    ms = sorted(int(p.print_ms) for p in res.printed if isinstance(p.print_ms, int))
    return {"format": FORMAT, "n_items": res.n_items, "n_unique": res.n_unique,
            "status": res.counts(),
            "failures": dict(sorted(Counter(p.failure for p in res.printed if p.failure).items())),
            "printed": len(pr), "eq_p_true": sum(p.eq_p is True for p in pr),
            "eq_p_false": sum(p.eq_p is False for p in pr),
            "guards_fired": sum(1 for p in pr if (p.guards or 0) > 0),
            "print_ms": {"n": len(ms), "max": ms[-1] if ms else None,
                         "p50": ms[len(ms) // 2] if ms else None,
                         "sum": sum(ms)},
            "calls": res.calls, "bisect_calls": res.bisect_calls, "wall_s": res.wall_s}


# ══ the oracle, bound ════════════════════════════════════════════════════════════════════════════
def require_mode(scmd_bench: str | Path) -> None:
    """Refuse a checkout whose oracle has no `tree_print` mode (scmd-bench `exp/tree-print`)."""
    if not (Path(scmd_bench) / MODE_SOURCE).is_file():
        raise TreePrintError(f"{scmd_bench}: no {MODE_SOURCE} — not a checkout with `\"mode\": \"tree_print\"` "
                             "(scmd-bench branch exp/tree-print at v4.33.1, v6/wp-d at v4.34.0)")


def bound_tree_rowcheck(pins: Any, *, jobs: int = 2, cap_gb: int | None = 8, heavy_cap_gb: int | None = 16,
                        slice_cap_gb: int | None = 24, reserve_gb: int = 12, python: str | None = None,
                        timeout_s: float | None = None, request_timeout_s: float | None = None,
                        max_respawns: int | None = None, slice_name: str = "scmdtreeprint.slice",
                        memory: Any = None) -> CheckFn:
    """`v5d_oracle.rowcheck` bound to `pins` (`v5e_verify.check_pins`), as `v5e_verify.bound_rowcheck`
    binds it, plus K10's per-request limit when `request_timeout_s` is given. Its own slice, so its
    CPU is told apart from the verifier's (`scmdv5everify.slice`).

    `memory` (a `v5e_verify.MemoryPolicy`; corpus v6, R22 — the verifier's per-family table, P2M
    need/cap 64/64, consumed here unchanged): printing a tree elaborates its module as verifying a
    text does, so it needs the same memory. Each call's caps are its modules' family's
    (`caps_for`, the largest over the call's families, never above the policy's maxima — the three
    cap arguments are then ignored, as in `bound_rowcheck`), and a request whose family needs more
    than the heavy cap this run can give it (`too_heavy`) is answered `TOO_HEAVY` with the reason and
    no worker is started for it: a P2M module is not bisected into failures on a box that cannot give
    it 64 GB. `classify_print` makes that `tree_print_failed:module_too_heavy`, a named failure."""
    from scmd.lean.v5d_oracle import rowcheck
    from scmd.lean.v5e_verify import family_of_module

    require_mode(pins.scmd_bench)

    def check(reqs: list[dict]) -> tuple[list[dict], dict]:
        caps = (cap_gb, heavy_cap_gb, slice_cap_gb)
        order = [r["id"] for r in reqs]
        refused: list[dict] = []
        if memory is not None:
            for r in reqs:
                why = memory.too_heavy(r["module"])
                if why is not None:
                    refused.append({"id": r["id"], "module": r["module"], "status": TOO_HEAVY, "why": why})
            gone = {x["id"] for x in refused}
            reqs = [r for r in reqs if r["id"] not in gone]
            per = ([memory.caps_for(f) for f in sorted({family_of_module(r["module"]) for r in reqs})]
                   or [memory.caps_for("other")])
            caps = tuple(max(c[i] for c in per) for i in range(3))
        extra = {} if memory is None else {"caps_gb": list(caps), "module_too_heavy": len(refused)}
        if not reqs:
            return refused, {"scmd_bench_commit": pins.scmd_bench_commit, "n_requests": 0, **extra}
        res, summary = rowcheck(reqs, scmd_bench=pins.scmd_bench, spec=pins.spec, jobs=jobs, cap_gb=caps[0],
                                heavy_cap_gb=caps[1], slice_cap_gb=caps[2], reserve_gb=reserve_gb,
                                python=python, timeout_s=timeout_s, slice_name=slice_name,
                                request_timeout_s=request_timeout_s, max_respawns=max_respawns)
        if summary.get("scmd_bench_commit") != pins.scmd_bench_commit:
            raise TreePrintError(f"the checkout moved during the pass: {summary.get('scmd_bench_commit')} "
                                 f"!= {pins.scmd_bench_commit}")
        if not refused:
            return res, {**summary, **extra}
        # `check_bisect` reads the answers in REQUEST order: the refused ones go back in place
        by_id = {o["id"]: o for o in [*res, *refused]}
        return [by_id[i] for i in order], {**summary, **extra}
    return check


def write_prints(path: str | Path, res: PrintResult, *, pins: Mapping[str, Any] | None = None,
                 extra: Mapping[str, Any] | None = None) -> Path:
    """`<path>` (JSONL, one distinct (target, tree) per line) and `<path>.meta.json` beside it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for p in res.printed:
            fh.write(json.dumps(p.as_dict(), ensure_ascii=False, sort_keys=True) + "\n")
    meta = {"format": FORMAT, "pins": dict(pins or {}), **summarize(res), "summaries": res.summaries,
            **dict(extra or {})}
    Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True, default=str) + "\n",
                                              encoding="utf-8")
    return path


__all__ = ["CHOICE", "ESCAPE_KIND", "FAIL_PREFIX", "FORMAT", "MODE_SOURCE", "PRINTED", "TOO_HEAVY", "PrintItem", "PrintResult",
           "Printed", "ROOT_ESCAPE", "Reparsed", "STATUSES", "TreePrintError", "bound_tree_rowcheck", "build_request",
           "classify_print", "collapse_choice", "eq_modulo_choice", "escape", "ident", "is_escape", "name_parts",
           "oracle_binary", "oracle_json", "plan_calls", "positionless", "print_trees", "reparse_request",
           "reparse_texts", "require_mode", "strip_paren", "summarize", "tree_sha", "write_prints"]
