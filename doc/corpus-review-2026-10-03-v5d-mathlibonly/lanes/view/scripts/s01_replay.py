"""s01_replay: re-run the dev view's builder over the release, row by row, recording WHY each row was
refused (the build records only counts), and every refusal condition independently of the order.

Faithfulness: the per-row decision is `scmd.data.view.build.ViewBuilder.example` itself, from the same
LeanDLLM checkout the view was built from (/home/maxbrain/LeanDLLM-v5d-view at 9616663 plus the
lead's option-null patch, which is in that working tree). Only the TEXT LAYER differs:
`LightLayer` subclasses `ScmdbTextLayer` and inherits its `rows()`, `_proof()` and `_written_out()`
(so the vendored reader's `proof_records_of`/`proof_alignment` are used exactly as the build used
them), but serves `name`, `constant`, `signature`, `_statement`, `name_table` and `all_names` from
compact projections streamed once from constants.jsonl, names.jsonl and text/renders.jsonl, instead
of the reader's whole-table helpers (render: 13.3 GB, constants: 3.2 GB), which a capped scope
cannot hold. The replay's counts are checked against the build's own stats at the end, and its
emitted rows against the shard's arrays (s02).

Writes (lane dir out/):
  replay_rows.jsonl   one line per database row: first-match reason, and for `ok` rows every
                      condition evaluated independently (spelled hits with shapes and context, the
                      text-duplicate key's first row, |gold|, unrenderable gold with why, stream
                      lengths, unk), and for emitted rows a digest of the example's arrays, the
                      pointer/reference reconciliation and decode-kind disagreements (audit.py's
                      checks, re-run here on the in-memory example)
  replay_slots.jsonl  one line per constant that is gold in some ok row: its slot text's facts in
                      the dev view (length before/after the Lp cut, names written as text) and
                      under a one-token anonymous constant (simulated: each denoting span one token)
  replay_summary.json the replay's stats beside the build's
"""
from __future__ import annotations

import array
import collections
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.vendor import scmdb_reader as R  # noqa: E402  (the vendored reader the build used)
from scmd.data.view import source as SRC  # noqa: E402
from scmd.data.view.build import (ViewBuilder, gold_of, written_span, _disjoint, ANON,  # noqa: E402
                                  TACTIC_CONTAINERS)
from scmd.data.view.encode import encode, EncodeError, outermost, token_spans  # noqa: E402
from scmd.data.view.decode import decode_stream, is_field_position  # noqa: E402
from scmd.data.view.spec import ViewSpec  # noqa: E402
from scmd.data.view.source import ACCEPTED, DENOTING, Constant, Ref, TextWithRefs  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
LANE = Path("/data/scmd/scratch/v5d/ml-review/lanes/view")
OUT = LANE / "out"
SPEC = Path("/data/scmd/scratch/v5d/ml-review/view/view.toml")
BUILD_STATS = json.loads((LANE / "shard" / "manifest.json").read_text())["extra"]["view"]["stats"]
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 0          # rows, for a smoke run
SFX = f"_limit{LIMIT}" if LIMIT else ""


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


# ---- names and constants, as compact projections ------------------------------------------------
n_parent = array.array("i", [0])
n_kind = bytearray(b"s")
n_part: list = [""]
intern = sys.intern
for line in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(line)[:3]
    n_parent.append(p)
    n_kind.append(ord(k))
    n_part.append(intern(x) if isinstance(x, str) else x)
log("names", len(n_parent))


def parts_of(i: int) -> tuple:
    out = []
    while i:
        out.append((chr(n_kind[i]), n_part[i]))
        i = n_parent[i]
    return tuple(reversed(out))


c_name = array.array("i")
c_kind: list = []
c_mod: list = []
c_role: list = []
for line in open(REL / "constants.jsonl", encoding="utf-8"):
    c = json.loads(line)
    assert c["id"] == len(c_name)
    c_name.append(c["name"])
    c_kind.append(intern(c["kind"]))
    c_mod.append(intern(c["module"]) if isinstance(c["module"], str) else c["module"])
    c_role.append(intern(R.Database.role(c)))
NCONST = len(c_name)
log("constants", NCONST)

# ---- renders: (c, form) -> (status, text|None, flat spans [s, e, kcode, cid]*) --------------------
KCODE = {"term": 0, "notation": 1, "label": 2}
KNAME = {v: k for k, v in KCODE.items()}
REND: dict = {}
for line in open(REL / "text" / "renders.jsonl", encoding="utf-8"):
    r = json.loads(line)
    sp = array.array("i")
    if r.get("text") is not None:
        for s, e, kind, cid, _ in r["spans"]:
            k = SRC.span_kind(kind)
            if cid is not None and k is not None:
                sp.extend((s, e, KCODE[k], cid))
    REND[(r["c"], intern(r["form"]))] = (intern(r["status"]), r.get("text"), sp)
log("renders", len(REND))


def refs_of(text: str, sp) -> TextWithRefs:
    refs = [Ref(sp[i], sp[i + 1], sp[i + 3], KNAME[sp[i + 2]]) for i in range(0, len(sp), 4)]
    return TextWithRefs(text, tuple(sorted(refs, key=lambda x: (x.start, -x.end))))


def render_why(c: int) -> str | None:
    """Why `signature(c)` is None (None when it is not): the deciding render's status, or no_render."""
    for form in ("sig", "stmt"):
        r = REND.get((c, form))
        if r is not None:
            if r[1] is None:
                return f"{form}:{r[0]}:no_text"
            if r[0] not in ACCEPTED:
                return f"{form}:{r[0]}"
            return None
    return "no_render"


class LightLayer(SRC.ScmdbTextLayer):
    """`ScmdbTextLayer` with its whole-table lookups served from the projections above."""

    def __init__(self):
        self.db = R.Database(REL)
        self._names = {}

    def name(self, const_id: int) -> str:
        n = self._names.get(const_id)
        if n is None:
            n = self._names[const_id] = R.display_parts(R.user_parts(parts_of(c_name[const_id])))
        return n

    def constant(self, const_id: int) -> Constant:
        return Constant(const_id, self.name(const_id), c_kind[const_id], c_mod[const_id], c_role[const_id])

    def all_names(self):
        for i in range(NCONST):
            yield self.name(i)

    def name_table(self):
        for i in range(NCONST):
            yield self.name(i), c_mod[i]

    def signature(self, const_id: int):
        for form in ("sig", "stmt"):
            r = REND.get((const_id, form))
            if r is not None:
                if r[1] is None or r[0] not in ACCEPTED:
                    return None
                return refs_of(r[1], r[2])
        return None

    def _statement(self, t):
        r = REND.get((t["c"], t["stmt"])) if t.get("stmt") else None
        return None if r is None or r[1] is None else refs_of(r[1], r[2])


layer = LightLayer()
assert layer.database_id == "258bae4d0f4e1d057e86bbacedf579c0f75c05ba05e2ff64134e086686c11316"
spec = ViewSpec.load(SPEC)
tok = PureTokenizer.from_artifact(spec.tokenizer)
V = tok.vocab_size
DROP = ("Theorems.",)          # config/views/splits/v5d.toml [filters] drop_module_prefixes, as cli.py passes it
b = ViewBuilder(layer, spec, tok, vocab_size=V, drop_module_prefixes=DROP)      # the build's path
b2 = ViewBuilder(layer, spec, tok, vocab_size=V, drop_module_prefixes=DROP)     # independent checks
assert b.anon_id is None and tok.token_to_id(ANON) is None

SP: dict = {}
_sp = b._spelled


def spelled(row):
    v = SP.get(row.row)
    if v is None:
        v = SP[row.row] = _sp(row)
    return v


b._spelled = spelled
b2._spelled = spelled
NAMEPARTS = lambda c: parts_of(c_name[c])  # noqa: E731  (oracle.name_parts_of, without the table)
LP_BUDGET = spec.geometry.lp - 8


def ctx(text: str, s: int, e: int, w: int = 40) -> str:
    return text[max(0, s - w):s] + "⟦" + text[s:e] + "⟧" + text[e:e + w]


def dkey(row) -> bytes:
    """build.py's text-duplicate key, verbatim."""
    h = hashlib.blake2b(digest_size=16)
    for t in (row.statement, row.proof):
        h.update(t.text.encode() + b"\0")
        h.update(repr([(r.start, r.end, r.const_id) for r in t.refs]).encode() + b"\0")
    return h.digest()


def exdigest(ex) -> str:
    h = hashlib.blake2b(digest_size=12)
    for part in (ex.target, ex.proof, *ex.premises):
        h.update(array.array("H", [int(x) for x in part]).tobytes() + b"|")
    h.update(array.array("H", [int(x) for x in ex.gold]).tobytes() + b"|")
    h.update(array.array("H", [int(v) for s in ex.spans for v in s]).tobytes())
    return h.hexdigest()


first_key_row: dict = {}
gold_union: set = set()
fout = open(OUT / f"replay_rows{SFX}.jsonl", "w", encoding="utf-8")
reasons = collections.Counter()
n = 0
kref_cache = None
for row, kline in zip(layer.rows(), open(REL / "rows.jsonl", encoding="utf-8")):
    n += 1
    if LIMIT and n > LIMIT:
        break
    before = dict(b.stats.refusals)
    ex = b.example(row)
    after = b.stats.refusals
    diff = [k for k in after if after[k] != before.get(k, 0)]
    reason = "emitted" if ex is not None else (diff[0] if len(diff) == 1 else f"?{diff}")
    reasons[reason] += 1
    o = {"row": row.row, "c": row.const_id, "module": row.module, "status": row.status, "reason": reason}
    if row.status == "ok" and row.statement is not None and row.proof is not None:
        krefs = {int(c): (rl, sd) for c, rl, sd in json.loads(kline)["references"]}
        o["written_out"] = row.written_out
        hits = spelled(row)
        if hits:
            o["spelled"] = [{"part": h.part, "token": h.token, "constant": h.constant, "start": h.start,
                             "shape": h.shape,
                             "ctx": ctx(row.statement.text if h.part == "target" else row.proof.text,
                                        h.start, h.start + len(h.token))} for h in hits]
        k = dkey(row)
        o["dup_of"] = first_key_row.get(k)
        first_key_row.setdefault(k, row.row)
        gold = gold_of(row)
        gold_union.update(gold)
        o["n_gold"] = len(gold)
        o["gold"] = gold
        bad = []
        for c in gold:
            if b2.slot_rest(c) is None:
                where = "statement" if any(r.denotes and r.const_id == c for r in row.statement.refs) else "proof"
                span = next(r for t in (row.statement, row.proof) for r in t.refs if r.denotes and r.const_id == c)
                txt = row.statement.text if where == "statement" else row.proof.text
                bad.append({"c": c, "name": layer.name(c), "role": c_role[c], "kind": c_kind[c],
                            "why": render_why(c), "where": where, "in_kernel_refs": c in krefs,
                            "span_kind": span.kind, "ctx": ctx(txt, span.start, span.end, 30)})
        if bad:
            o["unrenderable"] = bad
        ix = {c: j for j, c in enumerate(gold)}
        try:
            tg = b2._stream(row.statement, ix)
            pf = b2._stream(row.proof, ix)
            o["lt"], o["ly"] = len(tg.ids), len(pf.ids)
            unk = b2.unk_id
            rests = [b2.slot_rest(c) for c in gold]
            o["unk"] = bool(unk is not None and any(unk in s for s in (tg.ids, pf.ids, *[r for r in rests if r])))
        except EncodeError as ex_:
            o["encode_error"] = str(ex_)[:200]
        o["n_stmt_chars"], o["n_proof_chars"] = len(row.statement.text), len(row.proof.text)
        o["n_kernel_refs"] = len(krefs)
        # text-only constants: depth-1 (gold) constants the kernel row does not reference
        o["n_gold_not_kernel"] = sum(1 for c in gold if c not in krefs)
    if ex is not None:
        o["digest"] = exdigest(ex)
        o["lens"] = [len(ex.target), len(ex.proof), len(ex.premises)]
        gl = [(ex.gold[i] << 16) | ex.gold[i + 1] for i in range(0, len(ex.gold), 2)]
        gset = set(gl)
        rec = []
        dk = []
        for part, t, stream in (("target", row.statement, ex.target), ("proof", row.proof, ex.proof)):
            got = collections.Counter(gl[x - V] for x in stream if x >= V)
            den = [x for x in t.refs if x.denotes and x.const_id in gset]
            exp = collections.Counter(x.const_id for x in den)
            dec = decode_stream(stream, gl, V, tok, NAMEPARTS)
            written = sorted(den, key=lambda x: x.start)
            if len(written) == len(dec.pointers):
                for x, (a, bb, cc) in zip(written, dec.pointers):
                    fld = is_field_position(dec.text[:a])
                    if fld != (x.kind == "field_notation"):
                        dk.append({"part": part, "db_kind": x.kind, "decoder_field": fld,
                                   "prev": dec.text[max(0, a - 12):a], "written": dec.text[a:bb],
                                   "src": ctx(t.text, x.start, x.end, 25), "c": cc})
            else:
                dk.append({"part": part, "count_mismatch": [len(written), len(dec.pointers)]})
            if got != exp:
                missing, extra = exp - got, got - exp
                left = dict(missing)
                lost = []
                for x in den:
                    if left.get(x.const_id, 0) > 0:
                        left[x.const_id] -= 1
                        lost.append({"c": x.const_id, "kind": x.kind, "span": [x.start, x.end],
                                     "ctx": ctx(t.text, x.start, x.end, 30)})
                # every denoting span of this text, for the overlap story
                over = [[x.start, x.end, x.kind, x.const_id, t.text[x.start:x.end]] for x in t.refs
                        if x.denotes and any(y is not x and y.denotes and y.start < x.end and x.start < y.end
                                             for y in t.refs)]
                rec.append({"part": part, "missing": {str(k): v for k, v in missing.items()},
                            "extra": {str(k): v for k, v in extra.items()}, "lost": lost, "overlapping": over})
        if rec:
            o["pointer_recon"] = rec
        if dk:
            o["decode_kind"] = dk
    fout.write(json.dumps(o, ensure_ascii=False) + "\n")
    if n % 20000 == 0:
        log("rows", n, dict(reasons))
fout.close()
log("rows done", n, dict(reasons))

# ---- per constant: the slot text in the dev view, and under a one-token anonymous constant -------
DUMMY = V          # an id outside the vocabulary: stands for the one `⟨c⟩` token ms16k lacks


def h(ids) -> str:
    return hashlib.blake2b(array.array("H", [int(x) for x in ids]).tobytes(), digest_size=8).hexdigest()


fs = open(OUT / f"replay_slots{SFX}.jsonl", "w", encoding="utf-8")
ns = 0
for c in sorted(gold_union):
    o = {"c": c, "role": c_role[c], "kind": c_kind[c]}
    sig = layer.signature(c)
    if sig is None:
        o["why"] = render_why(c)
        fs.write(json.dumps(o) + "\n")
        continue
    text = " " + sig.text
    den = [r for r in sig.refs if r.denotes]
    cuts = _disjoint([(a + 1, bb + 1, DUMMY) for a, bb in (written_span(sig.text, r) for r in den)])
    full = encode(text, [], tok, continuation=True).ids
    anon = encode(text, cuts, tok, continuation=True).ids
    rest = b2.slot_rest(c)
    assert rest == full[:LP_BUDGET], c
    o.update({"chars": len(sig.text), "n_den": len(den), "n_den_written": len(cuts),
              "den_chars": sum(bb - a for a, bb, _ in cuts),
              "full": len(full), "anon": len(anon),
              "h_dev": h(full[:LP_BUDGET]), "h_full": h(full), "h_anon": h(anon[:LP_BUDGET]), "h_anon_full": h(anon),
              "form": "sig" if (c, "sig") in REND else "stmt"})
    fs.write(json.dumps(o) + "\n")
    ns += 1
fs.close()
log("slots", ns, "of", len(gold_union))

summary = {"replay_first_match": dict(sorted(reasons.items())), "build_stats": BUILD_STATS,
           "replay_stats": b.stats.as_dict(), "rows": n,
           "stats_equal": {k: b.stats.as_dict()[k] == BUILD_STATS.get(k) for k in b.stats.as_dict()}}
(OUT / f"replay_summary{SFX}.json").write_text(json.dumps(summary, indent=1) + "\n")
log("summary", json.dumps(summary["stats_equal"]))
