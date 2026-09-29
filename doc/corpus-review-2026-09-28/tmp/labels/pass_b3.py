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


IDCH = set("_'!?.")


def is_ident_char(ch):
    return ch.isalnum() or ch in "_'!?" or ("₀" <= ch <= "ₜ") or ("ᵢ" <= ch <= "ᵪ")


def norm_start(T, s):
    while T.startswith("@", s):
        s += 1
    if T.startswith("_root_.", s):
        s += 7
    return s


def after_is_assign(T, e):
    k, n, depth = e, len(T), 0
    limit = min(n, e + 160)
    while k < limit:
        ch = T[k]
        if depth == 0 and T.startswith(":=", k):
            return True
        if ch in "([{⟨⦃":
            depth += 1
        elif ch in ")]}⟩⦄":
            if depth == 0:
                return False
            depth -= 1
        elif depth == 0:
            if ch == "\n" or ch in ":=|;," or T.startswith("=>", k) or T.startswith("↦", k):
                return False
            if T.startswith("with", k) and (k == 0 or not is_ident_char(T[k - 1])) and not is_ident_char(T[k + 4:k + 5] or " "):
                return False
            if not (ch.isspace() or is_ident_char(ch) or ch in "._@"):
                return False
        k += 1
    return False


def enclosing_open(T, s, limit=6000):
    """The innermost bracket still open at `s` (scanning back), or ''."""
    depth = 0
    lo = max(0, s - limit)
    for k in range(s - 1, lo - 1, -1):
        ch = T[k]
        if ch in ")]}⟩⦄":
            depth += 1
        elif ch in "([{⟨⦃":
            if depth == 0:
                return ch
            depth -= 1
    return ""


def in_where_block(T, s):
    ls = T.rfind("\n", 0, s) + 1
    line = T[ls:T.find("\n", s) if T.find("\n", s) >= 0 else len(T)]
    ind = len(line) - len(line.lstrip(" "))
    k = ls - 1
    while k > 0:
        ps = T.rfind("\n", 0, k) + 1
        prev = T[ps:k]
        if prev.strip():
            pind = len(prev) - len(prev.lstrip(" "))
            if pind < ind:
                return prev.rstrip().endswith("where")
        k = ps - 1
    return False


def before_is_field_start(T, s):
    b = s - 1
    while b >= 0 and T[b] in " \t":
        b -= 1
    if b < 0:
        return ""
    if T[b] == "\n":
        enc = enclosing_open(T, s)
        if enc == "{":
            return "line_in_braces"
        if enc == "" and in_where_block(T, s):
            return "line_in_where"
        return ""
    if T[b] == "{":
        return "brace"
    if T[b] == ",":
        return "brace_comma" if enclosing_open(T, s) == "{" else ""
    if T[b] == "(":
        return "paren_named_arg"
    w_end = b + 1
    while b >= 0 and is_ident_char(T[b]):
        b -= 1
    word = T[b + 1:w_end]
    if word in ("with", "where"):
        return word
    return ""


def label_like(T, s, e):
    """A structure-instance / `where` field label or a named-argument name: `NAME binders* :=`
    directly inside `{`, after `{`/`,` in braces, after `with`/`where`, at a line start inside braces
    or a `where` block, or after `(`. The constitution's row-2 exemption; the build guards only the
    `(`/`{`/`,`-then-`:=`-immediately shape (scmd/tok/align.py:380-397), on the proof side only."""
    kind = before_is_field_start(T, s)
    if not kind:
        return ""
    return kind if after_is_assign(T, e) else ""


def suffixes(dep):
    parts = dep.split(".")
    return [".".join(parts[i:]) for i in range(len(parts))]


def align(T, segs, ptrs, deps):
    """-> (ok, [(j, s, e, at)], why). Pointer spans in T's coordinates; `at` = the pointer also
    covers a leading `@` (the source's explicit-application marker)."""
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
        for at in ("", "@"):
            for suf in suffixes(deps[j]):
                w = at + suf
                x = pos + len(w)
                if T.startswith(w, pos) and (T[x:] == tail if last else T.startswith(tail, x)):
                    found = (x, bool(at))
                    break
            if found:
                break
        if found is None:
            x = pos + 1
            cov = None
            while x <= len(T) and x - pos < 200:
                if (T[x:] == tail if last else T.startswith(tail, x)) and not any(c.isspace() for c in T[pos:x]):
                    cov = T[pos:x]
                    break
                x += 1
            return False, spans, ("not_a_written_form", j, deps[j], cov)
        spans.append((j, pos, found[0], found[1]))
        pos = found[0] + len(tail)
    if pos != len(T):
        return False, spans, "suffix"
    return True, spans, ""


def ex_add(ex, key, item, cap=25):
    lst = ex[key]
    if len(lst) < cap:
        lst.append(item)


def cont_kind(T, s):
    """For a reference after a `.`: what stands before the dot."""
    if s < 1 or T[s - 1] != ".":
        return "not_after_dot"
    b = s - 2
    if b < 0:
        return "leading_dot"
    ch = T[b]
    if ch.isspace() or ch in "(⟨[{,|←⦃;":
        return "leading_dot"
    if is_ident_char(ch) or ch in "₀₁₂₃₄₅₆₇₈₉":
        return "after_ident"
    if ch in ")]⟩}⦄›":
        return "after_close"
    return "other"


def check_stream(T, ids, deps, refs, skip_idx, V, tok, c, ex, where, row, name, label_idx=(), acc=None):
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
    # normalised, de-duplicated references: `.ilean` records `@X` twice (with and without the `@`)
    nref = {}
    for i, (s, e, cst) in enumerate(refs):
        ns = norm_start(T, s)
        key = (ns, e, cst)
        flag = "cont" if i in skip_idx else ("label" if i in label_idx else "")
        if key not in nref or (nref[key] and not flag):
            nref[key] = flag
    by_span = defaultdict(set)
    for (ns, e, cst), flag in nref.items():
        by_span[(ns, e)].add(cst)
    pointed = {}
    for j, s, e, at in spans:
        ps = s + 1 if at else s
        pointed[(ps, e)] = j
        written = T[ps:e]
        if at:
            c[f"{where}.ptr.covers_at_sign"] += 1
            ex_add(ex, f"{where}.ptr_covers_at", {"row": row, "decl": name, "dep": deps[j], "ctx": T[max(0, s - 50):e + 30]})
        consts = by_span.get((ps, e), set())
        if deps[j] in consts:
            c[f"{where}.ptr.ref_confirmed"] += 1
            if nref.get((ps, e, deps[j])) == "cont":
                c[f"{where}.ptr.on_cont_piece"] += 1
        elif consts:
            c[f"{where}.ptr.ref_other_const"] += 1
            ex_add(ex, f"{where}.ptr_ref_other_const", {"row": row, "decl": name, "dep": deps[j], "ref": sorted(consts),
                                                        "ctx": T[max(0, s - 40):e + 40]})
        else:
            ov = [(s2, e2, cst) for (s2, e2, cst) in nref if s2 < e and e2 > ps]
            key = "ptr.textrule_overlapping_ref" if ov else "ptr.textrule_no_ref"
            c[f"{where}.{key}"] += 1
            if acc is not None:
                acc["textrule_written"][written] += 1
                if acc["textrule_written"][written] <= 2:
                    ex_add(ex, f"{where}.textrule_by_written", {"written": written, "dep": deps[j], "row": row,
                                                              "ctx": T[max(0, s - 70):e + 50]}, cap=400)
            ex_add(ex, f"{where}.{key}", {"row": row, "decl": name, "dep": deps[j], "written": written, "overlap": ov[:3],
                                        "ctx": T[max(0, s - 60):e + 60]})
        if not written_matches(written, deps[j]):
            c[f"{where}.ptr.not_written_form"] += 1
        if written != deps[j]:
            c[f"{where}.ptr.abbreviated"] += 1
        lk = label_like(T, ps, e)
        if lk:
            guard = _is_binding_before_assign(T, ps, e)
            c[f"{where}.ptr.on_label.{lk}"] += 1
            c[f"{where}.ptr.on_label"] += 1
            if guard:
                c[f"{where}.ptr.on_label.build_guard_fires"] += 1
            if acc is not None:
                acc[f"{where}_label_ptr_const"][deps[j]] += 1
            ex_add(ex, f"{where}.ptr_on_label.{lk}", {"row": row, "decl": name, "dep": deps[j],
                                                    "ctx": T[max(0, s - 80):e + 40]})
    # converse: every first-piece, non-label reference to a BASE constant pointed?
    dep_refs = defaultdict(list)   # dep -> [label_like kind or ""]
    for (ns, e, cst), flag in nref.items():
        if cst in dset:
            if flag == "cont":
                c[f"{where}.dep_ref.cont_piece_not_pointable"] += 1
                continue
            if flag == "label":
                c[f"{where}.dep_ref.case_label"] += 1
                continue
            lk = label_like(T, ns, e)
            dep_refs[cst].append(lk)
            c[f"{where}.dep_ref.total"] += 1
            if lk:
                c[f"{where}.dep_ref.label_like"] += 1
            if (ns, e) in pointed:
                c[f"{where}.dep_ref.pointed"] += 1
                if lk:
                    c[f"{where}.dep_ref.label_like_pointed"] += 1
                continue
            if any(ps <= ns and e <= pe for (ps, pe) in pointed):
                c[f"{where}.dep_ref.inside_pointer"] += 1
                continue
            if _is_binding_before_assign(T, ns, e):
                why = "build_binding_guard"
            elif _is_alternative_label(T, ns, e):
                why = "alt_label_position"
            elif ns > 0 and T[ns - 1] == ".":
                why = "after_dot_unflagged"
            elif lk:
                why = "label_like_other"
            else:
                why = "other"
            c[f"{where}.dep_ref.unpointed.{why}"] += 1
            ex_add(ex, f"{where}.dep_ref_unpointed.{why}", {"row": row, "decl": name, "const": cst, "written": T[ns:e],
                                                          "ctx": T[max(0, ns - 60):e + 40]})
        else:
            if flag == "cont":
                k2 = cont_kind(T, ns)
                c[f"{where}.nondep_ref.cont.{k2}"] += 1
                if acc is not None:
                    acc[f"cont_{k2}"][cst] += 1
                continue
            if flag == "label":
                c[f"{where}.nondep_ref.case_label"] += 1
                continue
            if cst in AMBIENT:
                c[f"{where}.nondep_ref.ambient"] += 1
            elif cst == name or cst.startswith(name + "."):
                c[f"{where}.nondep_ref.self"] += 1
            else:
                c[f"{where}.nondep_ref.other"] += 1
                ex_add(ex, f"{where}.nondep_ref_other", {"row": row, "decl": name, "const": cst, "written": T[ns:e],
                                                       "ctx": T[max(0, ns - 60):e + 40]})
    for (ns, e, cst), flag in nref.items():
        if cst in dset and flag == "cont":
            k2 = cont_kind(T, ns)
            c[f"{where}.dep_ref.cont.{k2}"] += 1
    return dep_refs



def work(job):
    lines_chunk = job
    reader, tok, V, row_of_ord, idx, firsts, offs, role = (G["reader"], G["tok"], G["V"], G["row_of_ord"],
                                                          G["idx"], G["firsts"], G["offs"], G["role"])
    c = Counter()
    ex = defaultdict(list)
    acc = defaultdict(Counter)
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
            T = d["proof_source"]
            refs = [(int(a), int(b), cst) for a, b, cst in occ.get("refs") or ()]
            cont = set(occ.get("proof_cont") or ())
            lab = set(occ.get("proof_label") or ())
            c0 = Counter()
            pdr = check_stream(T, ex_["proof"], deps, refs, cont, V, tok, c0, ex, "proof", i, name, label_idx=lab, acc=acc)
            tgt = target_text(d)
            trefs = [(int(a), int(b), cst) for a, b, cst in occ.get("target_refs") or ()]
            tcont = set(occ.get("target_cont") or ())
            tdr = check_stream(tgt, ex_["target"], deps, trefs, tcont, V, tok, c0, ex, "target", i, name, acc=acc)
            n_label_only = 0
            if pdr is not None and tdr is not None:
                for dep in deps:
                    kinds = pdr.get(dep, []) + tdr.get(dep, [])
                    if kinds and all(kinds):
                        n_label_only += 1
                        acc["label_only_const"][dep] += 1
                    elif not kinds:
                        c0["slot.no_first_piece_ref"] += 1
                c0["slot.label_only"] += n_label_only
                c0["rows.with_label_only_slot"] += bool(n_label_only)
            c.update(c0)
            for kk, v in c0.items():
                c[f"role{rl}.{kk}"] += v
            per_row.append((i, c0.get("proof.align_fail", 0), c0.get("target.align_fail", 0),
                            c0.get("proof.ptr.on_label", 0), c0.get("target.ptr.on_label", 0), n_label_only,
                            c0.get("proof.ptr.textrule_no_ref", 0) + c0.get("proof.ptr.textrule_overlapping_ref", 0),
                            c0.get("target.ptr.covers_at_sign", 0),
                            sum(v for kk, v in c0.items() if kk.startswith("proof.dep_ref.unpointed")),
                            sum(v for kk, v in c0.items() if kk.startswith("proof.nondep_ref.cont")),
                            sum(v for kk, v in c0.items() if kk.startswith("target.nondep_ref.cont"))))
    fr.close(); fo.close(); fd.close()
    return c, ex, acc, per_row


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
    ACC = defaultdict(Counter)
    PR = []
    with mp.get_context("fork").Pool(nw) as pool:
        for k, (c, ex, acc, pr) in enumerate(pool.imap_unordered(work, chunks)):
            C.update(c)
            for kk, v in acc.items():
                ACC[kk].update(v)
            PR.extend(pr)
            for key, v in ex.items():
                cap = 400 if key.endswith("textrule_by_written") else 25
                if len(EX[key]) < cap:
                    EX[key].extend(v[:cap - len(EX[key])])
            if k % 50 == 0:
                print(f"  {k}/{len(chunks)} chunks, {C['proof.rows']} rows, {time.time() - t0:.0f}s", flush=True)
    tag = ("full" if every == 1 else f"s{every}") + "_v3"
    out = {"corpus_id": reader.manifest.corpus_id, "n_rows": len(rows), "counts": dict(sorted(C.items())),
           "acc_top": {k: {"n_distinct": len(v), "total": sum(v.values()), "top": v.most_common(40)} for k, v in ACC.items()},
           "examples": EX, "elapsed_s": round(time.time() - t0, 1)}
    (TMP / f"pass_b_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    np.save(TMP / f"pass_b_{tag}_rows.npy", np.array(sorted(PR), dtype=np.int64))
    print(json.dumps({k: v for k, v in out["counts"].items() if not k.startswith("role")}, indent=1))
    print("elapsed", out["elapsed_s"])


if __name__ == "__main__":
    main()
