"""Reviewer 05 helper: per-row evidence for the hand review. Analysis only; candidates, not verdicts.

usage: python rowcheck.py ROW [--slots]
"""
import json, pickle, re, sqlite3, sys

D = "/data/scmd/scratch/v5c-review/dossiers"
NAMES = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/reviewer05/ref_consts.pkl", "rb"))
db = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)

IDENT = re.compile(r"(?<![\w.'!?₀-₉ₐ-ₜ])(@?)([A-Za-z_α-ωΑ-Ωℓ𝕜][\w'!?₀-₉ₐ-ₜᵢ-ᵪ]*(?:\.[A-Za-z_α-ωΑ-Ω𝕜][\w'!?₀-₉ₐ-ₜᵢ-ᵪ]*)*)")
KEYWORDS = set("""by fun at with from have show this then else if match do let in at only using
calc exact apply intro intros rw rwa simp simp_all simpa refine obtain rcases rintro use constructor
cases induction case next field_simp ring ring_nf linarith nlinarith positivity norm_num omega decide
aesop tauto trivial rfl assumption exact? apply? contradiction exfalso push_neg by_contra by_cases
specialize generalize subst ext funext congr gcongr convert change unfold dsimp split_ifs split
filter_upwards refine' exacts all_goals any_goals first try repeat iterate classical infer_instance
haveI letI suffices set norm_cast push_cast exact_mod_cast lift left right exists absurd nth_rw
nth_rewrite rewrite conv lhs rhs arg enter ext1 fin_cases interval_cases choose inhabit symm trans
Type Sort Prop where instance theorem lemma def abbrev structure class inductive universe variable
open namespace section end noncomputable private protected fun_prop continuity measurability bound
mono field_simp nontriviality wlog rename_i clear revert injection subst_vars exists_intro
sorry admit native_decide infer_instance inferInstance with_reducible exact_mod_cast
gcongr tfae_have tfae_finish on_goal pick_goal swap rotate_left rotate_right case' focus
done skip stop simp? aesop? simp_rw rw_mod_cast zify qify push_cast lia polyrith module
abel abel_nf group noncomm_ring linear_combination compute_degree monicity bv_decide grind
if then else Type* Sort* at h this ⊢""".split())

def binder_names(s):
    out = set()
    for m in re.finditer(r"[({⦃\[]\s*([^:(){}\[\]⦃⦄]+?)\s*:", s):
        out.update(re.findall(r"[\w'₀-₉]+", m.group(1)))
    for m in re.finditer(r"(?:∀|∃|∃!|fun|λ|Σ|∑|∏|⋃|⋂|⨆|⨅|∫)\s*([^,:=→↦]+?)\s*(?:[,:]|=>|↦|∈)", s):
        out.update(re.findall(r"[\w'₀-₉]+", m.group(1)))
    for m in re.finditer(r"(?:intro|intros|rintro|obtain|rcases|cases|induction|with|set|have|let|generalize|choose|ext|funext|use|refine|fun)\s+([^\n:=]*)", s):
        out.update(re.findall(r"[\w'₀-₉]+", m.group(1)))
    for m in re.finditer(r"⟨([^⟩]*)⟩", s):
        out.update(re.findall(r"[\w'₀-₉]+", m.group(1)))
    return out

def namespaces(full):
    parts = full.split(".")
    return [".".join(parts[:k]) for k in range(len(parts) - 1, 0, -1)]

def resolve(tok, nss, opens):
    tok = tok.lstrip("@")
    cands = [tok] + [f"{ns}.{tok}" for ns in nss] + [f"{o}.{tok}" for o in opens] + [f"_root_.{tok}"]
    hits = [c for c in cands if c in NAMES]
    return hits

def spelled(text, nss, opens, locals_):
    res = []
    for m in IDENT.finditer(text):
        at, tok = m.group(1), m.group(2)
        start = m.start(2)
        if tok in KEYWORDS:
            continue
        head = tok.split(".")[0]
        if head in locals_ and "." in tok:
            res.append(("FIELD?", tok, []))
            continue
        if tok in locals_:
            continue
        hits = resolve(tok, nss, opens)
        if not hits and "." in tok:
            # maybe `Foo.bar` where Foo resolves and bar is field
            hits = []
        res.append(("CONST" if hits else "??", tok, hits[:3]))
    # dedupe keeping order
    seen, out = set(), []
    for r in res:
        if (r[0], r[1]) not in seen:
            seen.add((r[0], r[1])); out.append(r)
    return out

def main():
    i = int(sys.argv[1]); show_slots = "--slots" in sys.argv
    d = json.load(open(f"{D}/row_{i}.json"))
    deps = [s["premise"] for s in d["slots"]]
    full = d["decl"]; src = d["source"]
    nss = namespaces(full) + [full]
    opens = src.get("opens") or []
    print(f"ROW {i} {full} ord={d['decl_ord']} role={d['role']} deps={len(deps)} opens={opens}")
    print("ATLAS", {k: d['atlas'][k] for k in ('is_degenerate','row_dup_rank','n_gold_unpointed','n_literal_outside_base','n_resolved_outside_base','n_thm_outside_base','type_truncated','n_rows_same_name','split_file','split_temporal','split_novel_premises')})
    stmt = d["stmt_source"] or ""; proof = d["proof_source"] or ""
    print("--- ilean refs (where, first_piece, const, [j in deps], source text at span)")
    rows = db.execute('select "where", first_piece, const, char_start, char_end, source from ref where decl_ord=? order by "where" desc, char_start', (d["decl_ord"],)).fetchall()
    for w, fp, c, a, b, s in rows:
        txt = (stmt if w == "statement" else proof)[a:b]
        j = [k for k, x in enumerate(deps) if x == c]
        print(f"  {w[:4]} fp={fp} {c:60s} j={j} @{a}-{b} {txt!r} {s}")
    refd = {r[2] for r in rows}
    print("--- deps not in ilean refs:", [(k, x) for k, x in enumerate(deps) if x not in refd])
    locs = binder_names(stmt + "\n" + proof)
    for nm, view in (("TARGET", d["target_model_view"]), ("PROOF", d["proof_model_view"])):
        v = re.sub(r"⟦P\d+⟧", " ", view)
        sp = spelled(v, nss, opens, locs)
        print(f"--- {nm} spelled identifier candidates:")
        for kind, tok, hits in sp:
            if kind != "??" or tok[0].isupper():
                print(f"    {kind:6s} {tok:40s} {hits}")
    if show_slots:
        for s in d["slots"]:
            t = s["slot_text"]
            pnss = namespaces(s["premise"] or "")
            locs2 = binder_names(t)
            sp = [x for x in spelled(t, pnss, opens, locs2) if x[0] == "CONST"]
            flags = []
            if re.search(r":=|\bwhere\b|\bby\b", t): flags.append("BODY/PROOF?")
            if re.search(r"/-|--", t): flags.append("COMMENT?")
            if s["truncated_at_lp"]: flags.append("TRUNC")
            m = re.match(r"\s*(private|protected|noncomputable|scoped|local|nonrec|theorem|lemma|def|instance|abbrev|structure|class|inductive)\b", t)
            if m: flags.append("KEYWORD?")
            print(f"slot {s['j']:3d} {s['premise']:55s} ptr={s['pointed_by'] or '-':12s} {s['slot_tokens']:3d}tok src={s['type_source']:6s} kw={s['premise_keyword']} recs={s['n_records_with_this_name']} {' '.join(flags)}")
            print(f"          consts({len(sp)}): {[x[1] for x in sp]}")

main()
