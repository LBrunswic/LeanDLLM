"""Pass B (labels lane, v5c review): are corpus_v5c's pointer labels TRUE, row by row, at scale?

An INDEPENDENT re-derivation, not a re-run of the build's label code: each shard row's proof and
target are decoded from the token arrays (pointer ids -> private-use markers, ONE layout decode),
aligned back onto the row's own source text (`proof_source`; `target_text(decl)`), and every pointer
is checked against (a) the dep it names — the covered source text must be a written form of
`deps[j]` — and (b) the elaborator's own references (`occurrences.jsonl`, the artifact the build
read). Then the converse: every first-piece, non-label `.ilean` reference to a BASE constant should
carry a pointer.

Inputs are the build's, verified by sha in the report: shard corpus_v5c (d8edcd75…), records
canon_v9 (via pass_a's line index), deps_ilean_v5c.jsonl (99933027…), occurrences.jsonl (3e6ca25e…).
Row join: the shard's `prov` ordinal -> records declaration -> (module, full_name) keys.

    PYTHONNOUSERSITE=1 python pass_b.py [n_workers] [sample_every]

Analysis, not evidence. No Lean.
"""
import json
import multiprocessing as mp
import os
import pickle
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

WT = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"
sys.path.insert(0, WT)
from scmd.data.build import target_text  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.lean.ilean import written_matches  # noqa: E402
from scmd.tok.align import _is_alternative_label, _is_binding_before_assign  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
REC = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
OCC = Path("/data/scmd/data/v5c/ilean_full2/occurrences.jsonl")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
SHARD = Path("/data/scmd/shards/corpus_v5c")
AMBIENT = frozenset({"inferInstance"})
PUA = 0xF0000

G = {}


def build_indexes():
    idx_path = TMP / "occ_deps_index.pkl"
    if idx_path.is_file():
        return pickle.loads(idx_path.read_bytes())
    occ = {}
    with OCC.open("rb") as f:
        off = 0
        for raw in f:
            # {"mod": "X", "n": "Y", ...  — parse only the two keys
            s = raw[:4096].decode("utf-8", "replace")
            i = s.index('"mod": "') + 8
            j = s.index('", "n": "', i)
            mod = json.loads('"' + s[i:j] + '"')
            k = j + 9
            # the name is a JSON string; find its closing quote honouring escapes
            e = k
            while True:
                e = s.index('"', e)
                bs = 0
                t = e - 1
                while s[t] == "\\":
                    bs += 1
                    t -= 1
                if bs % 2 == 0:
                    break
                e += 1
            name = json.loads('"' + s[k:e] + '"')
            occ[(mod, name)] = off
            off += len(raw)
    deps = {}
    with DEPS.open("rb") as f:
        off = 0
        for raw in f:
            s = raw[:2048].decode("utf-8", "replace")
            i = s.index('"module": "') + 11
            j = s.index('"', i)
            deps.setdefault(s[i:j], off)
            off += len(raw)
    out = {"occ": occ, "deps": deps}
    idx_path.write_bytes(pickle.dumps(out, protocol=pickle.HIGHEST_PROTOCOL))
    return out


def decode_marked(ids, V, tok):
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run:
                parts.append(tok.decode_codec(run))
                run = []
            parts.append(chr(PUA + (x - V)))
        else:
            run.append(x)
    if run:
        parts.append(tok.decode_codec(run))
    return tok.codec.decode("".join(parts))


def split_marked(s):
    segs, ptrs, cur = [], [], []
    for ch in s:
        o = ord(ch)
        if o >= PUA:
            segs.append("".join(cur))
            cur = []
            ptrs.append(o - PUA)
        else:
            cur.append(ch)
    segs.append("".join(cur))
    return segs, ptrs


def suffixes(dep):
    parts = dep.split(".")
    return [".".join(parts[i:]) for i in range(len(parts))]


def align(T, segs, ptrs, deps):
    """-> (ok, [(j, s, e)], why). Pointer spans in T's coordinates."""
    if not T.startswith(segs[0]):
        return False, [], "prefix"
    pos = len(segs[0])
    spans = []
    for k, j in enumerate(ptrs):
        tail = segs[k + 1]
        last = k == len(ptrs) - 1
        if j >= len(deps):
            return False, spans, "ptr_index_out_of_range"
        found = None
        for suf in suffixes(deps[j]):
            x = pos + len(suf)
            if T.startswith(suf, pos) and (T[x:] == tail if last else T.startswith(tail, x)):
                found = x
                break
        if found is None:
            # what does it cover? smallest x with the tail after a whitespace-free run
            x = pos + 1
            cov = None
            while x <= len(T) and x - pos < 200:
                if (T[x:] == tail if last else T.startswith(tail, x)) and not any(c.isspace() for c in T[pos:x]):
                    cov = T[pos:x]
                    break
                x += 1
            return False, spans, ("not_a_written_form", j, deps[j], cov)
        spans.append((j, pos, found))
        pos = found + len(tail)
    if pos != len(T):
        return False, spans, "suffix"
    return True, spans, ""


def ex_add(ex, key, item, cap=25):
    lst = ex[key]
    if len(lst) < cap:
        lst.append(item)


def check_stream(T, ids, deps, refs, skip_idx, V, tok, c, ex, where, row, name, label_idx=()):
    """Shared proof/target check. `refs` are (s, e, const) in T's coordinates; indices in
    `skip_idx` are cont pieces (not pointable by design); `label_idx` case-alternative labels."""
    marked = decode_marked(ids, V, tok)
    segs, ptrs = split_marked(marked)
    c[f"{where}.rows"] += 1
    c[f"{where}.ptrs"] += len(ptrs)
    ok, spans, why = align(T, segs, ptrs, deps)
    if not ok:
        c[f"{where}.align_fail"] += 1
        c[f"{where}.align_fail.{why[0] if isinstance(why, tuple) else why}"] += 1
        ex_add(ex, f"{where}.align_fail", {"row": row, "decl": name, "why": list(why) if isinstance(why, tuple) else why,
                                          "T": T[:300], "decoded": marked[:300]})
        return None
    c[f"{where}.rows_aligned"] += 1
    dset = {d: i for i, d in enumerate(deps)}
    ref_exact = {}
    ref_start = {}
    for i, (s, e, cst) in enumerate(refs):
        ref_exact.setdefault((s, e), []).append((i, cst))
        ref_start.setdefault(s, []).append((i, e, cst))
    pointed = set()
    for j, s, e in spans:
        pointed.add((s, e))
        written = T[s:e]
        hits = ref_exact.get((s, e), [])
        consts = {cst for _i, cst in hits}
        if deps[j] in consts:
            c[f"{where}.ptr.ref_confirmed"] += 1
            if any(i in skip_idx for i, cst in hits if cst == deps[j]):
                c[f"{where}.ptr.on_cont_piece"] += 1
                ex_add(ex, f"{where}.ptr_on_cont", {"row": row, "decl": name, "dep": deps[j], "ctx": T[max(0, s - 40):e + 40]})
        elif consts:
            c[f"{where}.ptr.ref_other_const"] += 1
            ex_add(ex, f"{where}.ptr_ref_other_const", {"row": row, "decl": name, "dep": deps[j], "ref": sorted(consts),
                                                        "ctx": T[max(0, s - 40):e + 40]})
        else:
            st = ref_start.get(s, [])
            if st:
                c[f"{where}.ptr.ref_same_start_other_end"] += 1
                ex_add(ex, f"{where}.ptr_ref_same_start_other_end", {"row": row, "decl": name, "dep": deps[j], "written": written,
                                                                     "refs": [(e2, cst) for _i, e2, cst in st], "ctx": T[max(0, s - 40):e + 60]})
            else:
                ov = [(s2, e2, cst) for (s2, e2, cst) in refs if s2 < e and e2 > s]
                if ov:
                    c[f"{where}.ptr.no_ref_but_overlap"] += 1
                    ex_add(ex, f"{where}.ptr_no_ref_overlap", {"row": row, "decl": name, "dep": deps[j], "written": written, "overlap": ov[:3],
                                                               "ctx": T[max(0, s - 40):e + 40]})
                else:
                    c[f"{where}.ptr.no_ref"] += 1
                    ex_add(ex, f"{where}.ptr_no_ref", {"row": row, "decl": name, "dep": deps[j], "written": written,
                                                       "ctx": T[max(0, s - 60):e + 60]})
        if not written_matches(written, deps[j]):
            c[f"{where}.ptr.not_written_form"] += 1
        if written != deps[j]:
            c[f"{where}.ptr.abbreviated"] += 1
        # a pointer standing on the NAME half of `name := value` (a field or named-argument label)
        k = e
        while k < len(T) and T[k] in " \t\n":
            k += 1
        if T.startswith(":=", k):
            b = s - 1
            while b >= 0 and T[b] in " \t\n":
                b -= 1
            prev = T[max(0, b - 5):b + 1]
            key = "where_or_newline" if (b < 0 or T[b] not in "({,") else "bracket"
            c[f"{where}.ptr.before_assign.{key}"] += 1
            ex_add(ex, f"{where}.ptr_before_assign.{key}", {"row": row, "decl": name, "dep": deps[j], "prev": prev,
                                                          "ctx": T[max(0, s - 80):e + 40]})
    # converse: every first-piece, non-label reference to a BASE constant pointed?
    for i, (s, e, cst) in enumerate(refs):
        if cst not in dset:
            continue
        if i in skip_idx:
            c[f"{where}.dep_ref.cont_piece_not_pointable"] += 1
            continue
        if i in label_idx:
            c[f"{where}.dep_ref.case_label"] += 1
            continue
        s2 = s + 7 if T.startswith("_root_.", s) else s
        s2 = s2 + 1 if T.startswith("@", s2) else s2
        c[f"{where}.dep_ref.total"] += 1
        if (s2, e) in pointed:
            c[f"{where}.dep_ref.pointed"] += 1
            continue
        if any(ps <= s2 and e <= pe for (ps, pe) in pointed):
            c[f"{where}.dep_ref.inside_pointer"] += 1
            continue
        if _is_binding_before_assign(T, s2, e):
            why = "binding_before_assign"
        elif _is_alternative_label(T, s2, e):
            why = "alt_label_position"
        elif s2 > 0 and T[s2 - 1] == ".":
            why = "after_dot_unflagged"
        elif s2 != s:
            why = "root_or_at_prefix"
        else:
            why = "other"
        c[f"{where}.dep_ref.unpointed.{why}"] += 1
        ex_add(ex, f"{where}.dep_ref_unpointed.{why}", {"row": row, "decl": name, "const": cst, "written": T[s:e],
                                                      "ctx": T[max(0, s - 60):e + 40]})
    # references to constants NOT in BASE, first pieces only (what a slot-free reach looks like)
    for i, (s, e, cst) in enumerate(refs):
        if cst in dset:
            continue
        if i in skip_idx:
            c[f"{where}.nondep_ref.cont"] += 1
            continue
        if i in label_idx:
            c[f"{where}.nondep_ref.label"] += 1
            continue
        if cst in AMBIENT:
            c[f"{where}.nondep_ref.ambient"] += 1
        elif cst == name or cst.startswith(name + "."):
            c[f"{where}.nondep_ref.self"] += 1
        else:
            c[f"{where}.nondep_ref.other"] += 1
            ex_add(ex, f"{where}.nondep_ref_other", {"row": row, "decl": name, "const": cst, "written": T[s:e],
                                                   "ctx": T[max(0, s - 60):e + 40]})
    return spans


def work(job):
    lines_chunk = job
    reader, tok, V, row_of_ord, idx, firsts, offs, role = (G["reader"], G["tok"], G["V"], G["row_of_ord"],
                                                          G["idx"], G["firsts"], G["offs"], G["role"])
    c = Counter()
    ex = defaultdict(list)
    cont_consts = Counter()
    label_consts = Counter()
    per_row = []
    fr = open(REC, "rb")
    fo = open(OCC, "rb")
    fd = open(DEPS, "rb")
    deps_cache = {}
    for li in lines_chunk:
        base = firsts[li]
        fr.seek(offs[li])
        rec = json.loads(fr.readline())
        for k, d in enumerate(rec.get("decls") or ()):
            o = base + k
            i = row_of_ord.get(o)
            if i is None:
                continue
            name = d["full_name"]
            mod = d.get("module") or rec.get("module") or ""
            ooff = idx["occ"].get((mod, name))
            if ooff is None:
                c["row_no_occ_line"] += 1
                continue
            fo.seek(ooff)
            occ = json.loads(fo.readline())
            if mod not in deps_cache:
                fd.seek(idx["deps"][mod])
                deps_cache = {mod: {x["full_name"]: x["deps"] for x in json.loads(fd.readline())["decls"]}}
            deps = deps_cache[mod].get(name)
            if deps is None:
                c["row_no_deps"] += 1
                continue
            ex_ = reader.example(i)
            if len(ex_["premises"]) != len(deps):
                c["row_slot_count_mismatch"] += 1
            rl = int(role[i])
            # ---- proof
            T = d["proof_source"]
            refs = [(int(a), int(b), cst) for a, b, cst in occ.get("refs") or ()]
            cont = set(occ.get("proof_cont") or ())
            lab = set(occ.get("proof_label") or ())
            for ii in cont:
                cont_consts[refs[ii][2]] += 1
            for ii in lab:
                label_consts[refs[ii][2]] += 1
            c0 = Counter()
            sp = check_stream(T, ex_["proof"], deps, refs, cont, V, tok, c0, ex, "proof", i, name, label_idx=lab)
            # ---- target
            tgt = target_text(d)
            trefs = [(int(a), int(b), cst) for a, b, cst in occ.get("target_refs") or ()]
            tcont = set(occ.get("target_cont") or ())
            st = check_stream(tgt, ex_["target"], deps, trefs, tcont, V, tok, c0, ex, "target", i, name)
            c.update(c0)
            for kk, v in c0.items():
                c[f"role{rl}.{kk}"] += v
            per_row.append((i, c0.get("proof.align_fail", 0), c0.get("target.align_fail", 0),
                            sum(v for kk, v in c0.items() if kk.startswith("proof.dep_ref.unpointed")),
                            sum(v for kk, v in c0.items() if kk.startswith("target.dep_ref.unpointed")),
                            c0.get("proof.ptr.before_assign.where_or_newline", 0) + c0.get("proof.ptr.before_assign.bracket", 0),
                            c0.get("target.ptr.before_assign.where_or_newline", 0) + c0.get("target.ptr.before_assign.bracket", 0),
                            c0.get("proof.ptr.no_ref", 0) + c0.get("proof.ptr.no_ref_but_overlap", 0),
                            c0.get("proof.nondep_ref.cont", 0), c0.get("target.nondep_ref.cont", 0)))
    fr.close(); fo.close(); fd.close()
    return c, ex, cont_consts, label_consts, per_row


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    every = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    t0 = time.time()
    idx = build_indexes()
    print(f"index {len(idx['occ'])} occ keys, {len(idx['deps'])} deps modules in {time.time() - t0:.1f}s", flush=True)
    A = pickle.loads((TMP / "pass_a.pkl").read_bytes())
    offs, firsts = [], []
    o = 0
    for off, n, _m in A["lines"]:
        offs.append(off)
        firsts.append(o)
        o += n
    del A
    reader = ShardReader(SHARD, check_geometry=False)
    ords = reader.decl_ords()
    rows = list(range(len(ords)))
    if every > 1:
        rng = random.Random(20260928)
        rows = sorted(rng.sample(rows, len(rows) // every))
    row_of_ord = {int(ords[i]): i for i in rows}
    import bisect
    lines = sorted({bisect.bisect_right(firsts, o) - 1 for o in row_of_ord})
    tok = PureTokenizer.from_artifact("ms16k")
    z = np.load(SHARD / "atlas.npz")
    G.update(reader=reader, tok=tok, V=reader.manifest.geometry.vocab_size, row_of_ord=row_of_ord,
             idx=idx, firsts=firsts, offs=offs, role=z["role"])
    n = max(1, len(lines) // (nw * 16) + 1)
    chunks = [lines[i:i + n] for i in range(0, len(lines), n)]
    C = Counter()
    EX = defaultdict(list)
    CC = Counter()
    LC = Counter()
    PR = []
    with mp.get_context("fork").Pool(nw) as pool:
        for k, (c, ex, cc, lc, pr) in enumerate(pool.imap_unordered(work, chunks)):
            C.update(c)
            CC.update(cc)
            LC.update(lc)
            PR.extend(pr)
            for key, v in ex.items():
                if len(EX[key]) < 25:
                    EX[key].extend(v[:25 - len(EX[key])])
            if k % 50 == 0:
                print(f"  {k}/{len(chunks)} chunks, {C['proof.rows']} rows, {time.time() - t0:.0f}s", flush=True)
    tag = "full" if every == 1 else f"s{every}"
    out = {"corpus_id": reader.manifest.corpus_id, "n_rows": len(rows), "counts": dict(sorted(C.items())),
           "cont_consts_top": CC.most_common(60), "n_cont_distinct": len(CC), "n_cont_total": sum(CC.values()),
           "label_consts_top": LC.most_common(30), "examples": EX, "elapsed_s": round(time.time() - t0, 1)}
    (TMP / f"pass_b_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    np.save(TMP / f"pass_b_{tag}_rows.npy", np.array(sorted(PR), dtype=np.int64))
    print(json.dumps({k: v for k, v in out["counts"].items() if not k.startswith("role")}, indent=1))
    print("elapsed", out["elapsed_s"])


if __name__ == "__main__":
    main()
