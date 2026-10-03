"""Compact view of one or more hand-a dossiers, plus two independent checks.

usage: python show.py <row> [<row> ...]

For each row prints: header; statement render with its spans, locals, tries/err and artefact flags;
the stored proof with every `occ` record annotated inline; identifiers in the proof that NO occ /
local record covers (candidates for a spelled constant without a span; tactic keywords filtered);
the source declaration with its context lines; and the kernel row's references by role.

Independent check (not the builder's code): the stored proof, with canonical names mapped back to
the written ones (the `renamed` bijection), is compared line by line (leading/trailing blanks
ignored) with the source's value-region-to-end-of-command text after blanking comments with a
lexer written here. Lines that differ are printed.

Reads only: the dossier JSON (dossiers/<row>.json) and the release's text/src/<module>.lean.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path("/data/scmd/scratch/v5d/ml-review")
DOSS = ROOT / "dossiers"

ID_START = r"[A-Za-z_À-ɏͰ-κμ-Ͽἀ-῿℀-⅏\U0001D400-\U0001D7FF]"
ID_REST = r"[A-Za-z0-9_'!?À-ɏͰ-Ͽἀ-῿₀-ₜᵢ-ᵪ℀-⅏\U0001D400-\U0001D7FF]"
IDENT = re.compile(rf"(?<![\w.'])(?:{ID_START}{ID_REST}*|«[^»]*»)(?:\.(?:{ID_START}{ID_REST}*|«[^»]*»|\d+))*")
KEYWORDS = set("""by fun λ have show from at with match let if then else do return in using only this
calc at intro intros rintro rcases obtain exact apply refine refine' simp simp_all simpa rw rwa
rewrite erw simp_rw constructor use exists existsi cases induction case next rfl trivial assumption
norm_num ring ring_nf linarith nlinarith positivity omega decide aesop tauto exact? apply? field_simp
congr ext funext convert gcongr push_cast norm_cast exact_mod_cast split_ifs split by_cases by_contra
contrapose contrapose! push_neg specialize generalize subst change unfold dsimp infer_instance
inferInstance first try repeat all_goals any_goals any_goals' iterate focus on_goal swap rotate_left
rotate_right pick_goal left right exfalso absurd suffices filter_upwards refine_lift lift set clear
replace obtain choose nth_rw nth_rewrite conv lhs rhs arg enter ext1 haveI letI exacts linear_combination
fin_cases interval_cases continuity measurability fun_prop bound grind module abel abel_nf group
noncomm_ring zify qify push_cast lia tfae_have tfae_finish mono monotonicity wlog nontriviality
borelize compute_degree peel calc_tac show_term classical Type Sort Prop where deriving instance
theorem lemma def structure class mk fst snd symm trans at h this mod_cast field_simp exists
rename_i rename intro_by injection simp? dsimp? simp_arith norm_num1 cancel_denoms cc subsingleton
ac_rfl and_intros refold_let elementwise reassoc aesop_cat aesop_cat? slim_check plausible
algebraize native_decide decide! simp! continuity? measurability? tauto! ring1 ring! linarith!
nlinarith! positivity? omega_nat assumption' constructorm casesm rcases? exists! tac Eq Iff And Or
Not True False""".split())


def lean_comment_blank(s: str) -> str:
    """Blank every comment character (keep newlines). Strings and char literals are skipped."""
    out = list(s)
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == '"':                                   # string literal
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            i = j + 1
            continue
        if s.startswith("--", i):
            j = s.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        if s.startswith("/-", i):
            depth, j = 0, i
            while j < n:
                if s.startswith("/-", j):
                    depth += 1
                    j += 2
                elif s.startswith("-/", j):
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                else:
                    j += 1
            for k in range(i, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j
            continue
        i += 1
    return "".join(out)


TOK = re.compile(rf"{IDENT.pattern}|\S")
CANON = re.compile(r"[xh][₀-₉]+")


def compare(src_span: str, proof: str):
    """Independent re-check of 'proof = source span, comments blanked, locals renamed, lines moved by
    whole columns'. Line by line (blank-stripped), token by token: every differing token pair must be
    (written identifier, canonical identifier), compared on the first dotted component, and the
    written→canonical map must be a bijection. Returns (ok, message, mapping)."""
    a = src_span.split("\n")
    b = proof.split("\n")
    if len(a) != len(b):
        return False, f"line count {len(a)} (source) vs {len(b)} (proof)", {}
    w2c, c2w, bad = {}, {}, []
    for i, (x, y) in enumerate(zip(a, b)):
        tx = [m.group(0) for m in TOK.finditer(x)]
        ty = [m.group(0) for m in TOK.finditer(y)]
        if len(tx) != len(ty):
            bad.append((i, x.strip(), y.strip()))
            continue
        for u, v in zip(tx, ty):
            if u == v:
                continue
            u0, v0 = u.split(".")[0], v.split(".")[0]
            if u.split(".")[1:] != v.split(".")[1:] or not CANON.fullmatch(v0):
                bad.append((i, u, v))
                continue
            if w2c.setdefault(u0, v0) != v0 or c2w.setdefault(v0, u0) != u0:
                bad.append((i, f"inconsistent {u0}->{v0}", (w2c.get(u0), c2w.get(v0))))
    if bad:
        return False, f"{len(bad)} non-rename differences: {bad[:10]}", w2c
    return True, f"same {len(a)} lines up to renames", w2c


def cname_short(name, text):
    if name is None:
        return "?"
    if text == name or name.endswith("." + text) or name.endswith(text):
        return ""
    return "→" + name


def annotate(text, recs):
    """Insert ⟦…⟧ around each occ record (outermost wins when nested)."""
    occ = sorted([o for o in recs if o["t"] == "occ"], key=lambda o: (o["s"], -o["e"]))
    out, pos = [], 0
    for o in occ:
        if o["s"] < pos:
            continue
        out.append(text[pos:o["s"]])
        seg = text[o["s"]:o["e"]]
        if o.get("const_name") is not None:
            tag = cname_short(o["const_name"], seg)
            mark = "" if o.get("prov") == "term" else f"<{o.get('prov')}>"
            out.append(f"⟦{seg}{tag}{mark}⟧")
        else:
            out.append(f"⟪{seg}⟫")
        pos = o["e"]
    out.append(text[pos:])
    return "".join(out)


def show(row: int):
    d = json.loads((DOSS / f"{row}.json").read_text())
    print("=" * 100)
    print(f"ROW {row}  {d['name']}  [{d['module']}]  status={d['status']} check={d['check']} raw={d['raw']} tags={d['tags']}")
    print(f"renamed: {d['renamed']}")
    st = d["statement"]
    if st:
        print(f"-- statement form={st['form']} L{st['level']} status={st['status']} err={st['err']}")
        if st.get("tries"):
            print(f"   tries: {json.dumps(st['tries'], ensure_ascii=False)[:600]}")
        print(st["text"])
        flags = []
        t = st["text"] or ""
        for pat, lab in [("⋯", "ellipsis"), ("✝", "inaccessible"), ("sorry", "sorry"), ("@", "@"),
                         ("_scmdb", "_scmdb-name"), (".{", "universe-annot"), (":=", "named-arg/let"),
                         ("↑", "↑")]:
            if pat in t:
                flags.append(f"{lab}×{t.count(pat)}")
        if flags:
            print("   FLAGS:", ", ".join(flags))
        print("   spans:", "; ".join(f"{sp[5]!r}={sp[4]}({sp[2]})" for sp in st["spans"] if sp[3] is not None))
        print("   locals:", [(l[2], l[3], l[4]) for l in (st.get("locals") or [])][:60])
    else:
        print("-- statement: None")
    proof = d["proof"] or ""
    recs = d["proof_records"] or []
    print("-- proof (stored):")
    print(proof)
    if d.get("proof_records_error"):
        print("   PROOF RECORDS ERROR:", d["proof_records_error"])
    print("-- proof annotated (⟦const⟧, ⟪fvar/local⟫):")
    print(annotate(proof, recs))
    covered = [(o["s"], o["e"]) for o in recs if o["t"] in ("occ", "local")]
    unc = []
    for m in IDENT.finditer(proof):
        s, e = m.span()
        w = m.group(0)
        if any(a <= s < b for a, b in covered):
            continue
        if w in KEYWORDS or w.split(".")[0] in KEYWORDS:
            continue
        if re.fullmatch(r"[xh][₀-₉]+", w):
            continue
        unc.append((s, w))
    if unc:
        print("   UNCOVERED identifiers:", unc[:80])
    # records that name a constant whose short text differs from its name (aliases, labels, dots)
    odd = []
    for o in recs:
        if o["t"] == "occ" and o.get("const_name"):
            seg = proof[o["s"]:o["e"]]
            nm = o["const_name"]
            if not (seg == nm or nm.endswith("." + seg) or seg.lstrip(".") and nm.endswith(seg.lstrip("."))):
                odd.append((o["s"], seg, nm, o.get("prov"), o.get("kind"), o.get("original")))
    if odd:
        print("   OCC text≠name:", odd[:40])
    allc = [f"{o['s']}:{proof[o['s']:o['e']][:30]!r}→{o['const_name']}" + ("" if o.get("prov") == "term" else f"<{o.get('prov')}>")
            + ("" if o.get("original") else "*")
            for o in sorted(recs, key=lambda o: (o["s"], -o["e"])) if o["t"] == "occ" and o.get("const_name")]
    print(f"   ALL CONST OCCS ({len(allc)}; * = synthetic):", "; ".join(allc[:150]))
    # source comparison
    src_path = Path(d["source"]["path_node1"])
    regions = d["source"]["regions"] or {}
    dt = d["source"]["decl_text"]
    print(f"-- source line {d['source']['decl_line']} kind={d['source'].get('decl_kind')} after_colon={d['source'].get('after_colon')}")
    for n, ln in (d["source"]["context_lines"] or [])[-25:]:
        print(f"   {n:5d}  {ln}")
    print(dt)
    if src_path.exists() and dt and "value" in regions:
        src = src_path.read_text()
        s0 = src.find(dt)
        if s0 >= 0 and src.find(dt, s0 + 1) < 0:
            e0 = s0 + len(dt)
            vs = regions["value"][0]
            span = lean_comment_blank(src[vs:e0])
            ok, msg, mapping = compare(span, proof)
            print(f"   SOURCE-CHECK: {'OK' if ok else 'DIFF'} {msg}")
            print(f"   inferred written→canonical: {mapping}")
            print(f"   'renamed' field: {d['renamed']}")
        else:
            print("   SOURCE-CHECK: decl text not located uniquely")
    k = d["kernel"]
    roles = {}
    for c, role, side, nm in k["references"]:
        roles.setdefault(role, []).append(f"{nm}/{side}")
    print("-- kernel: premises", [n for _, n in k["premises"]], "axioms", k["axioms"],
          {kk: v for kk, v in (k["flags"] or {}).items() if v})
    for role, v in roles.items():
        if role != "instance":
            print(f"   {role}: {v}")
    if "instance" in roles:
        print(f"   instance: {len(roles['instance'])}")




def check_all():
    """One line per hand-a row: status and the independent source re-check."""
    rows = json.loads((ROOT / "sample.json").read_text())["hand-a"]
    n_ok = n_bad = n_skip = 0
    for r in rows:
        d = json.loads((DOSS / f"{r}.json").read_text())
        regions = d["source"]["regions"] or {}
        dt = d["source"]["decl_text"]
        src_path = Path(d["source"]["path_node1"])
        if not (dt and "value" in regions and src_path.exists() and d["proof"]):
            print(r, d["status"], "SKIP (no value region / proof)")
            n_skip += 1
            continue
        src = src_path.read_text()
        s0 = src.find(dt)
        if s0 < 0 or src.find(dt, s0 + 1) >= 0:
            print(r, d["status"], "SKIP (decl text not unique)")
            n_skip += 1
            continue
        ok, msg, mapping = compare(lean_comment_blank(src[regions["value"][0]:s0 + len(dt)]), d["proof"])
        n_ok += ok
        n_bad += not ok
        print(r, d["status"], "OK" if ok else "DIFF", msg[:300], "| header+proof map:", mapping, "| renamed:", d["renamed"])
    print(f"TOTAL ok={n_ok} diff={n_bad} skip={n_skip}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-all"]:
        check_all()
    else:
        for r in sys.argv[1:]:
            show(int(r))
