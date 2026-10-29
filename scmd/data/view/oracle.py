"""`[S43d]`'s gold oracle, `v5d.gold_render_oracle_frac`. Each pinned row is decoded from the view
the way a harness decodes a model's output, and Lean checks it as the database row it came from.

Pre-registered (`config/gates.toml` `[S43d]`, 2026-09-30) as "Lean tier: decoded gold vs decoded
target at the pin, pinned 1,000". The plan (D-0) states it as: Lean elaborates the decoded gold
against the decoded target, and the constants it uses must be ⊆ BASE ∪ A ∪ the surplus classes.

THE POPULATION is the 1,000 module-qualified pairs drawn from corpus_v5c BEFORE any v5d database
existed (`tests/fixtures/v5d_oracle_sample.json`, by `tools/corpus/v5d_oracle_sample.py`). A pair that
is not a view row is reported by WHY, never replaced:
- `absent_from_database`: no constant of that name in that module;
- `no_text_row`: the constant has no text row (the database writes rows for target theorems only);
- `row_status:<s>`: its text row is not `ok` (`refused`, `not_written`, `elab_failed`,
  `not_elaborated`);
- `not_in_view`: the row is `ok`, but the view refused it. The Theorems.* shims are refused this way,
  by ruling A3, and the refusal is counted in the view's own accounting.
`gold_render_oracle_frac` is the passing fraction of the pairs that ARE view rows.

A CHECKED PAIR PASSES when all three hold:
1. ACCEPTED. Lean elaborates `theorem <written name> <decoded target>`, a newline, then `<decoded
   proof>`, in the declaration's own scope just before it, and its type is the kernel's type. This
   is the database's own row check, run on the decoded text by scmd-bench's `scmdb rowcheck`
   (`scmd.lean.v5d_oracle`), and its status is one `Render.acceptedStatus` accepts (`ACCEPTED`).
2. EVERY REFERENCE TOKEN RESOLVES TO ITS CONSTANT. Lean records an occurrence of exactly the gold
   constant a token names, starting where the token was written (`scmd.data.view.decode`). A token
   written back as a name Lean reads differently gives a wrong proof that can still type-check.
   scmd-bench's mini fixture shows one: swap `rw [area_pt]` for `rw [Mini.Shape.area]` and the
   definition unfolds and the row closes.
3. NOTHING IS DENOTED OUTSIDE BASE. Every occurrence the view's own classifier
   (`source.occurrence_kind`) calls denoting is at a reference token, or names the target itself (a
   recursive proof). This is the "⊆ BASE ∪ A ∪ surplus" clause made checkable. What Lean reaches with
   no written name (instances, `simp`'s default set) records no denoting occurrence, so it is the
   surplus. A is tactic syntax (the constitution, Article 3).

What the pilot run of 2026-10-01 measured: on all 831 `ok` rows of the 38-module v5d pilot, 820
passed and 11 were rejected by Lean. All 11 were the classifier calling syntax a term: a case
alternative's name (9) and a tactic configuration option (2). Both are now classified as labels and
options (`source.py`), from Lean's own tactic records and the option syntax.
"""
from __future__ import annotations

import collections
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from scmd.data.view.decode import Decoded, decode_stream, display, user_parts
from scmd.data.view.source import ACCEPTED, DENOTING, case_label_spans, occurrence_kind

FORMAT = "scmd-view-oracle/1"
#: The text between the decoded target and the decoded proof: the proof starts a line at column 0.
SEP = "\n"


# ---- the population ------------------------------------------------------------------------------

def name_parts_of(layer: Any) -> Callable[[int], tuple]:
    """Constant id → its name's components `((kind, part), ...)`, private mangling included."""
    db = getattr(layer, "db", None)
    if db is not None:
        return lambda c: tuple(db.parts(db.constants[c]["name"]))
    return lambda c: tuple(("s", x) for x in layer.constant(c).name.split("."))


def constant_index(layer: Any) -> dict[tuple[str, str], list[int]]:
    """(module, user-facing name) → constant ids. Two ids under one key is a pair the oracle cannot
    name, and it is reported as such."""
    out: dict[tuple[str, str], list[int]] = collections.defaultdict(list)
    db = getattr(layer, "db", None)
    if db is not None:
        for c in db.constants:
            out[(c["module"], display(user_parts(db.parts(c["name"]))))].append(int(c["id"]))
    else:
        for c in layer.constant_ids():
            k = layer.constant(c)
            out[(k.module, k.name)].append(c)
    return out


def row_statuses(layer: Any) -> dict[int, str]:
    db = getattr(layer, "db", None)
    if db is not None:
        return {int(t["c"]): t["status"] for t in db.text_rows()}
    return {r.const_id: r.status for r in layer.rows()}


@dataclass
class Pair:
    """One pinned pair and what became of it."""
    pin: Mapping[str, Any]
    status: str
    const_id: int | None = None
    module: str | None = None
    request: dict | None = None
    target: Decoded | None = None
    proof: Decoded | None = None
    verdict: dict = field(default_factory=dict)


def locate(pins: Iterable[Mapping[str, Any]], layer: Any, shard_dir: str | Path) -> list[Pair]:
    """Each pin, as a view row or the reason it is not one."""
    from scmd.data.shard import ShardReader
    idx = constant_index(layer)
    status = row_statuses(layer)
    pos = {int(c): i for i, c in enumerate(ShardReader(shard_dir, check_geometry=False).const_ids())}
    out = []
    for p in pins:
        ids = idx.get((p["module"], p["full_name"]), [])
        if len(ids) != 1:
            out.append(Pair(p, "absent_from_database" if not ids else "ambiguous_in_database"))
            continue
        c = ids[0]
        st = status.get(c)
        if st is None:
            out.append(Pair(p, "no_text_row", c, p["module"]))
        elif st != "ok":
            out.append(Pair(p, f"row_status:{st}", c, p["module"]))
        elif c not in pos:
            out.append(Pair(p, "not_in_view", c, p["module"]))
        else:
            out.append(Pair(p, "checked", c, p["module"], verdict={"view_row": pos[c]}))
    return out


def build_requests(pairs: Sequence[Pair], layer: Any, shard_dir: str | Path, tok: Any) -> list[dict]:
    """Each checked pair's request for `scmdb rowcheck`: its decoded target and proof."""
    from scmd.data.shard import ShardReader
    r = ShardReader(shard_dir, check_geometry=False)
    V = int(r.manifest.geometry.vocab_size)
    parts = name_parts_of(layer)
    reqs = []
    for p in pairs:
        if p.status != "checked":
            continue
        ex = r.example(p.verdict["view_row"])
        gold = [int(c) for c in ex["gold"]]
        p.target = decode_stream(ex["target"], gold, V, tok, parts)
        p.proof = decode_stream(ex["proof"], gold, V, tok, parts)
        p.request = {"id": p.const_id, "module": p.module, "const": [list(x) for x in parts(p.const_id)],
                     "stmt": p.target.text, "sep": SEP, "proof": p.proof.text}
        reqs.append(p.request)
    return reqs


# ---- the verdict ---------------------------------------------------------------------------------

def _cp(src: str) -> dict[int, int]:
    """UTF-8 byte offset → code point offset, at every character boundary of `src`."""
    m, b = {}, 0
    for i, ch in enumerate(src):
        m[b] = i
        b += len(ch.encode())
    m[b] = len(src)
    return m


def _unescape_map(esc: str, sup: str) -> dict[int, int] | None:
    """Positions of `esc` (the supplied statement with «» inserted by `escapeScopeTokens`) in `sup`."""
    out, j = {}, 0
    for i, ch in enumerate(esc):
        out[i] = j
        if j < len(sup) and ch == sup[j]:
            j += 1
        elif ch not in "«»":
            return None
    out[len(esc)] = j
    return out if j == len(sup) else None


def judge(req: Mapping[str, Any], res: Mapping[str, Any], target: Decoded, proof: Decoded,
          name_parts: Callable[[int], tuple]) -> dict[str, Any]:
    """One checked pair's verdict from its `scmdb rowcheck` result: `ok`, and why not."""
    st = res.get("status")
    v: dict[str, Any] = {"lean": st, "accepted": st in ACCEPTED, "unresolved": [], "unpointed": []}
    if res.get("detail"):
        v["detail"] = str(res["detail"])[:300]
    src = res.get("src") or ""
    if not src:
        v["ok"] = False
        return v
    cm = _cp(src)
    so, po = cm[res["stmt_off"]], cm[res["proof_off"]]
    esc = src[so:po - len(req["sep"])]
    amap = _unescape_map(esc, req["stmt"])
    texts = {"stmt": req["stmt"], "proof": req["proof"]}
    # Lean's tactic records, in the proof's coordinates: where its case alternatives are
    tacs = [(cm[t[2]] - po, cm[t[3]] - po, str(t[4])) for t in res.get("tactics") or ()
            if cm[t[2]] >= po]
    alts = case_label_spans(req["proof"], tacs)
    occs = []
    for r in res.get("refs") or ():
        if r[0] == "U":
            # an identifier Lean records no reference for (an aesop rule, the type of `(by tac : T)`),
            # resolved by Lean's own resolver in the row's scope: scmd-bench's `syntax` provenance
            _, _, s, e, tgt, _ = r
            prov, binder, head, kind, tac = "syntax", False, "original", "ident", ""
        else:
            _, _, s, e, prov, tgt, binder, head, kind = r[:9]
            tac = r[9] if len(r) > 9 else ""
        if prov == "fvar" or isinstance(tgt, str):
            continue
        s, e = cm[s], cm[e]
        if amap is not None and so <= s and e <= so + len(esc):
            side, a, b = "stmt", amap[s - so], amap[e - so]
        elif po <= s:
            side, a, b = "proof", s - po, e - po
        else:
            continue                              # the row's own name, its universe line
        t = texts[side]
        o = {"const": 0, "prov": prov, "binder": binder, "original": head == "original", "kind": kind,
             "tactic": tac}
        parts = tuple((k, x) for k, x in tgt)
        k = occurrence_kind(o, display(user_parts(parts)), t[a:b], before=t[max(0, a - 2):a],
                            after=t[b:b + 4],
                            case_label=side == "proof" and any(x <= a and b <= y for x, y in alts))
        occs.append((side, a, b, parts, prov, k))
    target_parts = tuple(tuple(x) for x in req["const"])
    pointed = set()
    for side, dec in (("stmt", target), ("proof", proof)):
        for a, b, c in dec.pointers:
            pointed.add((side, a))
            want = tuple(name_parts(c))
            if not any(sd == side and x == a and y >= b and parts == want and prov in ("term", "field", "syntax")
                       for sd, x, y, parts, prov, _ in occs):
                v["unresolved"].append([side, a, b, display(user_parts(want))])
    for side, a, b, parts, _, k in occs:
        if k in DENOTING and (side, a) not in pointed and user_parts(parts) != user_parts(target_parts):
            v["unpointed"].append([side, a, b, k, texts[side][a:b]])
    v["ok"] = v["accepted"] and not v["unresolved"] and not v["unpointed"]
    return v


def summarise(pairs: Sequence[Pair]) -> dict[str, Any]:
    by = collections.Counter(p.status for p in pairs)
    checked = [p for p in pairs if p.status == "checked"]
    ok = [p for p in checked if p.verdict.get("ok")]
    why = collections.Counter()
    for p in checked:
        if p.verdict.get("ok"):
            continue
        v = p.verdict
        why["rejected:" + str(v.get("lean")) if not v.get("accepted") else
            ("unresolved_pointer" if v.get("unresolved") else "unpointed_reference")] += 1
    roles = collections.defaultdict(collections.Counter)
    for p in pairs:
        r = str(p.pin.get("role"))
        roles[r]["pinned"] += 1
        roles[r]["checked"] += p.status == "checked"
        roles[r]["ok"] += bool(p.status == "checked" and p.verdict.get("ok"))
    return {"n_pinned": len(pairs), "by_status": dict(sorted(by.items())), "n_checked": len(checked),
            "n_ok": len(ok),
            "gold_render_oracle_frac": round(len(ok) / len(checked), 6) if checked else None,
            "failures": dict(sorted(why.items())),
            "by_role": {k: dict(v) for k, v in sorted(roles.items())}}


def run(shard_dir: str | Path, layer: Any, tok: Any, pinned_path: str | Path,
        check: Callable[[list[dict]], list[dict]]) -> dict[str, Any]:
    """The whole measurement. `check` runs the requests through Lean (`scmd.lean.v5d_oracle`)."""
    doc = json.loads(Path(pinned_path).read_text(encoding="utf-8"))
    pairs = locate(doc["pairs"], layer, shard_dir)
    reqs = build_requests(pairs, layer, shard_dir, tok)
    results = {int(o["id"]): o for o in check(reqs)} if reqs else {}
    parts = name_parts_of(layer)
    for p in pairs:
        if p.status != "checked":
            continue
        res = results.get(p.const_id, {"status": "no_result"})
        p.verdict.update(judge(p.request, res, p.target, p.proof, parts))
    s = summarise(pairs)
    from scmd.data.shard import ShardReader
    view = (ShardReader(shard_dir, check_geometry=False).manifest.extra or {}).get("view") or {}
    return {"format": FORMAT, "view_id": view.get("view_id"), "database_id": layer.database_id,
            "pinned": {"path": str(pinned_path), "seed": doc.get("seed"), "n_pairs": doc.get("n_pairs"),
                       "source_corpus_id": doc.get("source_corpus_id")},
            **s,
            "pairs": [{"module": p.pin["module"], "full_name": p.pin["full_name"], "role": p.pin.get("role"),
                       "status": p.status, "const_id": p.const_id,
                       **({k: p.verdict[k] for k in ("ok", "lean", "detail", "unresolved", "unpointed")
                           if k in p.verdict} if p.status == "checked" else {})}
                      for p in pairs]}
