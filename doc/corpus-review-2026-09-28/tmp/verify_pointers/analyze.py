"""verify_pointers / analyze: every corpus_v5c row — proof pointers vs .ilean references (claims 1-2),
field-notation references by kernel kind (claim 3), value text inside stmt_source (claim 4).

One worker per chunk; each writes out/chunk_KK.jsonl (one compact record per row) and
out/unbacked_KK.jsonl (every proof pointer with no .ilean reference behind it, with context).
"""
import json, pickle, re, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
KINDS = None
ROWNAMES = None

GAP032 = re.compile(r":=\s*by\s*\n")
R03_DANGLE = re.compile(r"=>\s*\Z")
R03_WHEREF = re.compile(r"\bwhere\b[ \t]*\n(?:.*\n)*?[ \t]+[^\s|][^\n]*:=")
R03_TERM = re.compile(r":=\s*\S")


_CLOSE = {"(": ")", "{": "}", "[": "]", "⦃": "⦄", "⟨": "⟩"}


def is_field_label(src, s, e):
    """`NAME [args] :=` on one line, with NAME at line start or after `{` `,` `with` `(` `;` —
    a structure-instance / `where` field, not a term reference. Procedural (no backtracking)."""
    a = src.rfind("\n", 0, s) + 1
    before = src[a:s]
    prev = before.rstrip()
    if before.strip() and not prev.endswith(("{", ",", "with", "(", ";")):
        return False
    i, n = e, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            return False
        if src.startswith(":=", i):
            return not src.startswith(":==", i)
        if c in " \t":
            i += 1
            continue
        if c in _CLOSE:
            close, depth, j = _CLOSE[c], 0, i
            while j < n:
                if src[j] == c:
                    depth += 1
                elif src[j] == close:
                    depth -= 1
                    if depth == 0:
                        break
                elif src[j] == "\n":
                    return False
                j += 1
            if j >= n:
                return False
            i = j + 1
            continue
        if c in ":=)}]⟩,":
            return False
        j = i
        while j < n and src[j] not in " \t\n:=(){}[]⟨⟩,":
            j += 1
        if j == i:
            return False
        i = j
    return False


def is_tactic_position(src, s, e):
    """The written word stands where a TACTIC begins and is followed by a space/newline/end:
    first on its line, or after `;` `·` `<;>` `by` `=>` `then` `else` `try` `(`."""
    if e < len(src) and src[e] not in " \n":
        return False
    i = s - 1
    while i >= 0 and src[i] in " \t":
        i -= 1
    if i < 0 or src[i] == "\n":
        return True
    if src[i] in ";·(":
        return True
    pre = src[max(0, i - 4):i + 1]
    return pre.endswith(("<;>", " by", "=>", "then", "else", " try")) or src[max(0, i - 1):i + 1] == "by"


def kind_class(const):
    k = KINDS.get(const)
    if k is None:
        return "unknown"
    kind, proj, inst, cls, prop, role, mod = k
    if kind == "thm":
        return "thm_proj" if proj else "thm"
    if proj:
        return "proj"
    if kind == "ctor":
        return "ctor"
    if kind == "induct":
        return "induct"
    if kind == "rec":
        return "rec"
    if kind in ("def", "opaque"):
        if inst:
            return "instance"
        if prop:
            return "def_prop"
        return "def"
    return kind


def classify_unbacked(src, s, e, written, dep, binders, stmt_binders, pp_binders):
    ctx = L.rcases_pattern_context(src, s)
    if written == "rfl":
        if ctx == "rcases":
            return "pattern_rfl"
        if ctx == "term":
            return "rfl_term_pattern"
        return "rfl_other"
    # structure-instance / where field label: NAME [args] :=
    if is_field_label(src, s, e):
        return "field_label"
    if "." not in written and written != dep and is_tactic_position(src, s, e):
        return "tactic_head"
    # notation token: K[X], A⟦X⟧, K⸨X⸩
    if s > 0 and e < len(src) and src[s - 1] in "[⟦⸨" and src[e] in "]⟧⸩" and s > 1 and \
            (L.is_id_char(src[s - 2]) or src[s - 2] in ")ℤℚℝℂℕ"):
        return "notation_token"
    if "." not in written and written != dep:
        if written in binders:
            if written in stmt_binders:
                return "local_suffix_stmt"
            if written in pp_binders:
                return "local_suffix_section"
            return "local_suffix_proof"
        return "suffix_unbound"
    if ctx in ("rcases", "term", "other_binder"):
        return "pattern_other"
    return "other"


def pp_binder_names(pp):
    out = set()
    L._group_binders(pp or "", out)
    return out


def work(k):
    global KINDS, ROWNAMES
    t0 = time.time()
    rows = pickle.load(open(HERE / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    rd = L.reader()
    fo = open(OUT / f"chunk_{k:02d}.jsonl", "w")
    fu = open(OUT / f"unbacked_{k:02d}.jsonl", "w")
    import signal

    def _alarm(*_a):
        raise TimeoutError()

    signal.signal(signal.SIGALRM, _alarm)
    for r in rows:
        signal.alarm(30)
        try:
            one(r, rd, fo, fu)
        except TimeoutError:
            fo.write(json.dumps({"row": r["row"], "timeout": True}) + "\n")
        signal.alarm(0)
    fo.close()
    fu.close()
    return k, len(rows), round(time.time() - t0, 1)


def one(r, rd, fo, fu):
    if True:
        i = r["row"]
        src = r["proof_source"] or ""
        stmt = r["stmt_source"] or ""
        deps = r["deps"] or []
        depset = set(deps)
        ex = rd.example(i)
        dec = L.decode_marked(ex["proof"])
        occ, ok, why = L.align(src, dec, deps)
        pr, sr = L.refs_of(r["ord"])
        # ---- claims 1-2: pointers vs references
        n_backed = n_unbacked = n_backed_exact = 0
        unb = []
        if ok:
            binders = stmt_b = pp_b = None
            for j, s, e, w in occ:
                cand = [(a, b, c, fp) for (a, b, c, fp) in pr if a < e and s < b]
                same = [x for x in cand if x[2] == deps[j]]
                if same:
                    n_backed += 1
                    n_backed_exact += any(a in (s, s - 7, s - 1, s - 8) and b == e for a, b, c, fp in same)
                    continue
                n_unbacked += 1
                if binders is None:
                    stmt_b = L.binder_names(stmt, "", "")
                    pp_b = pp_binder_names(r.get("pp_type") or "")
                    binders = L.binder_names(stmt, src, r.get("pp_type") or "")
                cls = classify_unbacked(src, s, e, w, deps[j], binders, stmt_b, pp_b)
                other_ref = [x[2] for x in cand]
                unb.append({"row": i, "j": j, "dep": deps[j], "s": s, "e": e, "w": w, "cls": cls,
                            "other_ref": other_ref[:2],
                            "ctx": src[max(0, s - 60):s] + "⟦" + src[s:e] + "⟧" + src[e:e + 40]})
        for u in unb:
            fu.write(json.dumps(u, ensure_ascii=False) + "\n")
        # ---- reviewer 04's per-dep metric (pointers vs first-piece proof refs), exact re-derivation
        ptr_count = Counter(j for j, s, e, w in occ)
        fp1_proof = Counter(c for a, b, c, fp in pr if fp == 1)
        # ---- claim 3: first_piece = 0 references
        fp1_any = {c for a, b, c, fp in pr if fp == 1} | {c for a, b, c, fp in sr if fp == 1}
        c3 = Counter()
        c3_consts = []
        for where, refs, text in (("proof", pr, src), ("stmt", sr, stmt)):
            for a, b, c, fp in refs:
                if fp != 0:
                    continue
                if a > 0 and text[a - 1] == ".":
                    bb = text[a - 2] if a >= 2 else ""
                    sub = "field" if (L.is_id_char(bb) or bb in ")]}⟩»'!?`") else "leading_dot"
                else:
                    sub = "label_or_nondot"
                kc = kind_class(c)
                ind = c in depset
                c3[(where, sub, kc, ind, c in fp1_any, c in ROWNAMES)] += 1
                if sub == "field" and kc in ("thm", "thm_proj") and not ind and len(c3_consts) < 40:
                    c3_consts.append((where, c))
        n_proof_fp1 = sum(1 for x in pr if x[3] == 1)
        n_proof_fp0 = sum(1 for x in pr if x[3] == 0)
        # ---- claim 4
        m = L.depth0_marks(stmt)
        rec = {
            "row": i, "lib": r["lib"], "role": r["role"], "n_deps": len(deps),
            "n_ptr": len(occ), "ok": ok, "why": why, "n_backed": n_backed, "n_backed_exact": n_backed_exact,
            "n_unbacked": n_unbacked,
            "n_proof_refs": len(pr), "n_proof_fp1": n_proof_fp1, "n_proof_fp0": n_proof_fp0,
            "n_stmt_refs": len(sr),
            "r04": {deps[j]: [ptr_count[j], fp1_proof.get(deps[j], 0)] for j in ptr_count
                    if "." in deps[j] and len(deps[j].rsplit(".", 1)[1]) <= 2},
            "c3": [[list(key), v] for key, v in c3.items()],
            "c3_eg": c3_consts[:8],
            "c4": {"assign": m["assign"] >= 0, "where": m["where"] >= 0, "bar": m["bar"] >= 0,
                   "ends_arrow": m["ends_arrow"], "dangling": m["dangling"],
                   "gap032": bool(GAP032.search(stmt)),
                   "r03_dangle": bool(R03_DANGLE.search(stmt)), "r03_where": bool(R03_WHEREF.search(stmt)),
                   "r03_term": (r.get("value_sep") == " " and bool(R03_TERM.search(stmt))),
                   "value_sep": r.get("value_sep"), "keyword": r.get("keyword")},
        }
        fo.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    t0 = time.time()
    KINDS = pickle.load(open(HERE / "kinds_fp0.pkl", "rb"))
    ROWNAMES = frozenset(L.reader().decls)
    meta = json.load(open(HERE / "rows" / "prep_meta.json"))
    ks = list(range(meta["nchunk"]))
    if len(sys.argv) > 1:
        ks = [int(x) for x in sys.argv[1:]]
    print("kinds", len(KINDS), "rownames", len(ROWNAMES), round(time.time() - t0, 1), flush=True)
    with Pool(12) as p:
        for k, n, dt in p.imap_unordered(work, ks):
            print("chunk", k, n, dt, round(time.time() - t0, 1), flush=True)
    print("done", round(time.time() - t0, 1))
