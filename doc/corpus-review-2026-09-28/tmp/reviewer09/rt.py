"""reviewer09 helper: align a dossier row's model view against its source, join .ilean refs.

Usage: python rt.py ROW [--slots] [--full]
Read-only. Reads the dossier JSON and atlas.sqlite (ref table + rows).
"""
import json, re, sys, sqlite3, difflib
from pathlib import Path

ROOT = Path("/data/scmd/scratch/v5c-review")
SHARD = Path("/data/scmd/shards/corpus_v5c")
PTR = re.compile(r"⟦P(\d+)⟧")


def build_regex(view, ws_flex):
    """Return (pattern, [j for each group]) where each ⟦Pj⟧ is a capture of a non-space run."""
    parts, js, pos = [], [], 0
    for m in PTR.finditer(view):
        parts.append(lit(view[pos:m.start()], ws_flex))
        parts.append(r"(\S+?)")
        js.append(int(m.group(1)))
        pos = m.end()
    parts.append(lit(view[pos:], ws_flex))
    return "".join(parts), js


def lit(s, ws_flex):
    if not ws_flex:
        return re.escape(s)
    out = []
    for piece in re.split(r"(\s+)", s):
        if not piece:
            continue
        if piece.isspace():
            out.append(r"\s+")
        else:
            out.append(re.escape(piece))
    return "".join(out)


def align(view, src, anchor_start=True, ws_flex=False):
    pat, js = build_regex(view, ws_flex)
    flags = re.DOTALL
    if anchor_start:
        m = re.fullmatch(pat, src, flags)
    else:
        m = re.search(pat + r"\Z", src, flags)
    if not m:
        return None, js
    caps = [(js[g], m.start(g + 1), m.end(g + 1), m.group(g + 1)) for g in range(len(js))]
    return (m, caps), js


def diff_show(a, b, label_a="view", label_b="source"):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            out.append(f"  {op}: {label_a}[{i1}:{i2}]={a[i1:i2]!r}  {label_b}[{j1}:{j2}]={b[j1:j2]!r}")
    return out


def main():
    row = int(sys.argv[1])
    show_slots = "--slots" in sys.argv
    full = "--full" in sys.argv
    d = json.loads((ROOT / "dossiers" / f"row_{row}.json").read_text())
    deps = [s["premise"] for s in d["slots"]]
    con = sqlite3.connect(f"file:{SHARD/'atlas.sqlite'}?mode=ro", uri=True)
    refs = con.execute("select const, \"where\", char_start, char_end, first_piece, source from ref "
                       "where decl_ord=? order by \"where\", char_start", (d["decl_ord"],)).fetchall()
    cols = ["n_deps", "n_premises", "has_deps_record", "n_literal_outside_base", "n_resolved_outside_base",
            "n_resolved_outside_base_flt", "n_thm_outside_base", "n_thm_outside_base_manual", "n_charged",
            "n_charged_outside_base", "n_dot_on_local", "n_gold_unpointed", "is_degenerate", "row_dup_rank",
            "n_rows_same_name", "n_ambient", "n_unresolved", "n_shadowed", "n_prem_uses", "n_prem_uses_distinct",
            "is_term_mode", "has_sorry", "type_truncated", "join_mode", "n_ambiguous"]
    vals = con.execute(f"select {','.join(cols)} from rows where row=?", (row,)).fetchone()
    print(f"== row {row} {d['decl']}  ord={d['decl_ord']}  role={d['role']}")
    src = d["source"]
    print(f"   file {src['file']} {src['decl_start']}-{src['decl_end']} kw={src['keyword']} private={src['is_private']} opens={src['opens']}")
    print(f"   prefix_source={src['prefix_source']!r}")
    a = d["atlas"]
    print(f"   splits file={a['split_file']} temporal={a['split_temporal']} novel={a['split_novel_premises']}")
    print("   atlas:", dict(zip(cols, vals)))
    print(f"   slots={d['n_slots']} deps={d['n_deps']} match={d['deps_match_slots']} pointed_t={d['pointed_by_target']} pointed_p={d['pointed_by_proof']} unpointed={d['unpointed_slots']}")
    # ---- target
    tv = d["target_model_view"]
    stmt = d["stmt_source"] or ""
    name = d["decl"]
    print("\n-- TARGET view:\n" + tv)
    print("-- stmt_source:\n" + stmt)
    rest = tv[len(name):] if tv.startswith(name) else tv
    print(f"   target begins with own full name: {tv.startswith(name)}")
    res, js = align(rest.lstrip(), stmt, anchor_start=False, ws_flex=True)
    tcaps = []
    if res:
        m, tcaps = res
        print(f"   target ALIGNED (ws-flex). dropped source prefix: {stmt[:m.start()]!r}")
    else:
        print("   target NOT aligned by regex; diff on ws-normalised text:")
        na = " ".join(rest.split())
        nb = " ".join(stmt.split())
        for l in diff_show(na, nb)[:40]:
            print(l)
    # ---- proof
    pv = d["proof_model_view"]
    ps = d["proof_source"] or ""
    print("\n-- PROOF view:\n" + (pv if full or len(pv) < 4000 else pv[:4000] + "\n…[cut]"))
    res, js = align(pv, ps, anchor_start=True, ws_flex=False)
    pcaps = []
    if res:
        m, pcaps = res
        print("   proof ALIGNED EXACTLY (layout identical, pointers substituted)")
    else:
        res2, _ = align(pv, ps, anchor_start=True, ws_flex=True)
        if res2:
            m, pcaps = res2
            print("   proof aligned only with whitespace flex (layout differs)")
        else:
            print("   proof NOT aligned; diff (pointers as ⟦Pj⟧):")
            for l in diff_show(pv, ps)[:60]:
                print(l)
    # ---- captures
    def show_caps(caps, label):
        bad = 0
        for j, s, e, txt in caps:
            dep = deps[j] if j < len(deps) else "?"
            tail_ok = dep.split(".")[-1] == txt.split(".")[-1] or dep == txt or dep.endswith("." + txt) or txt.endswith(dep)
            flag = "" if tail_ok else "   <-- CHECK"
            if not tail_ok:
                bad += 1
            print(f"   {label} ⟦P{j}⟧ @{s}-{e} source={txt!r:40} dep={dep}{flag}")
        return bad
    print("\n-- pointer captures (source text each pointer replaced):")
    show_caps(tcaps, "T")
    show_caps(pcaps, "P")
    # ---- refs
    print("\n-- .ilean refs (const, where, span, text, first_piece) vs pointers:")
    spelled = []
    for const, where, cs, ce, fp, srcn in refs:
        text = (stmt if where == "statement" else ps)[cs:ce]
        caps = tcaps if where == "statement" else pcaps
        cov = [j for (j, s, e, t) in caps if s < ce and cs < e]
        in_deps = [j for j, dn in enumerate(deps) if dn == const]
        status = f"PTR{cov}" if cov else "SPELLED"
        if cov and not any(deps[j] == const for j in cov):
            status += " !MISMATCH"
        if not cov:
            spelled.append((const, where, text, fp, in_deps))
        print(f"   {where[:4]} {cs:5}-{ce:<5} fp={fp} {text!r:34} -> {const:60} deps{in_deps} {status}")
    print("\n-- SPELLED refs (not under a pointer):")
    for const, where, text, fp, in_deps in spelled:
        kind = "plain" if fp else "field/label"
        print(f"   {where:9} {text!r:30} {const:60} {kind} {'IN-BASE' + str(in_deps) if in_deps else 'outside-BASE'}")
    # pointer captures with no ref
    print("\n-- pointer captures with no overlapping .ilean ref:")
    for label, caps, where in (("T", tcaps, "statement"), ("P", pcaps, "proof")):
        for j, s, e, t in caps:
            if not any(w == where and cs < e and s < ce for (_, w, cs, ce, _, _) in refs):
                print(f"   {label} ⟦P{j}⟧ {t!r} dep={deps[j] if j < len(deps) else '?'}")
    # deps never referenced by refs
    refconsts = {r[0] for r in refs}
    print("\n-- deps not among .ilean refs:", [ (j, dn) for j, dn in enumerate(deps) if dn not in refconsts])
    if show_slots:
        print("\n-- SLOTS")
        for s in d["slots"]:
            print(f"\n[slot {s['j']}] {s['premise']}  ptr_by={s['pointed_by'] or 'NOTHING'} tok={s['slot_tokens']} trunc={s['truncated_at_lp']} src={s['type_source']} kw={s['premise_keyword']} mod={s['premise_module']} nrec={s['n_records_with_this_name']} homes={s['homes']}")
            print("  SHOWN| " + s["slot_text"])
            if s["premise_stmt_source"] is not None:
                print("  SOURCE| " + s["premise_stmt_source"])
            elif s["premise_bank_type"]:
                print("  BANK  | " + s["premise_bank_type"])


if __name__ == "__main__":
    main()
