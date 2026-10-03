"""One pass over EVERY `ok` row's proof, module by module, through the reader's own
`proof_records_of` (one module's records at a time; no whole-table index), classified exactly as the
view does (`scmd.data.view.source.occurrence_kind` + `case_label_spans`, i.e. `ScmdbTextLayer._proof`).

Measures (brief items 1, 3, 4, 5):
- occ provenance x syntax kind x original x binder x const/null, `syntax` parents, `row` references;
- the view's reference kinds (term/field_notation/leading_dot/alias/label/notation/option/auxlocal);
- item 3: for every ORIGINAL constant occurrence with prov term/syntax, what its proof text is relative
  to the constant's printed name (exact, `@`/universe-suffixed, `_root_.`, dotted suffix, field piece,
  leading dot, notation token, or none of these);
- item 5: v5c's pointer defects (rfl pattern, local-named-like-a-constant, structure-instance /
  named-argument label, case label) as DB prov and as view kind;
- non-canonical local texts (`fvar` occurrences whose proof text is not x_i / h_i): renames the
  canonical rename missed;
- item 4: per row, the kernel `references` (rows.jsonl) against the constants the TEXT denotes
  (statement head spans, out/stmt_refs.jsonl, plus the proof's denoting references).
Outputs: out/proof_scan.json, out/proof_examples.jsonl, out/kernel_gap_rows.jsonl.
"""
import array, bisect, collections, json, pickle, random, re, statistics, sys, time
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R
from scmd.data.view.source import occurrence_kind, case_label_spans, DENOTING
from scmd.data.compliance import _is_assign_label, binder_names, TACTIC_WORDS
from scmd.lean.ambient import NON_IDENTIFIER_TOKENS, NameUniverse
from scmd.lean.deps import Scopes, namespace_of, resolve, is_tactic_head, lean_atoms

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
NAME, FULL, ROLE = T["name"], T["full"], T["role"]
# NC-11's universe as a database bundle builds it, here over the WHOLE name table (every constant's
# printed name -> module; no protected set, no private restriction: `database_name_universe`)
UNI = NameUniverse(modules=dict(zip(NAME, T["module"])), protected=frozenset(), private_modules={})
NAME_SET = set(NAME)
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
t0 = time.time()

ok = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok.append(t)
okrows = {t["row"] for t in ok}
kref = {}
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i not in okrows:
            continue
        k = json.loads(line)
        kref[i] = (k["const"], array.array("i", [x[0] for x in k["references"]]),
                   bytes(x[2] for x in k["references"]))
stmt = {}
with open(f"{LANE}/out/stmt_refs.jsonl", encoding="utf-8") as fh:
    for line in fh:
        s = json.loads(line)
        stmt[s["row"]] = (s["den"], s["notn"])
print("ok rows", len(ok), "kernel", len(kref), "stmt", len(stmt), round(time.time() - t0), "s", file=sys.stderr)

db = R.Database(REL)
C = collections.Counter
occ_prov = C()          # (prov, kindclass, original, binder, const: id|null|absent, row-flag)
syn_parent = C()
view_kind = C()         # view kind (None -> 'none:<prov>')
txtcat = C()            # item 3 categories
txtcat_tok = C()
item5 = C()
sens = C()              # NC-11 sensitivity: would the instrument flag this denoting occurrence if unspanned?
notn_front = C()        # `ident[` / `ident%` notation fronts in proofs, spanned by any reference or not
nullnames = C()         # (prov, name) of occurrences whose name no constant of the database declares
blind = C()             # NC-11 blind spot: NON_IDENTIFIER_TOKENS that name a constant, outside every span
noncanon = C()
noncanon_rows = set()
rowrefs = C()
EX = collections.defaultdict(list)
rng = random.Random(20261003)


def kindclass(k):
    if k in ("ident", "Lean.Parser.Term.identProj", "Lean.Parser.Term.dotIdent"):
        return k.rsplit(".", 1)[-1]
    return "other_syntax_kind"


def text_category(txt, name, full, kind):
    t = txt[1:] if txt.startswith("@") else txt
    t = t.split(".{")[0]
    if kind == "Lean.Parser.Term.identProj":
        return "field_piece" if (t == name or name.endswith("." + t)) else "field_piece_NOT_suffix"
    if kind == "Lean.Parser.Term.dotIdent":
        tt = t.lstrip(".")
        return "leading_dot" if (tt == name or name.endswith("." + tt)) else "leading_dot_NOT_suffix"
    if kind != "ident":
        return "notation_token"
    if t == name:
        return "exact" if t == txt else "exact_with_@_or_universes"
    if t.startswith("_root_.") and t[7:] == name:
        return "root_prefixed"
    if name.endswith("." + t):
        return "dotted_suffix"
    if full != name and (t == full or full.endswith("." + t)):
        return "private_full_name"
    return "NONE"


gap_rows = open(f"{LANE}/out/kernel_gap_rows.jsonl", "w")
gap_total = C()          # role -> count of (row, const) in K - D
gap_notn = C()           # role -> in K - D but named by a notation span
gap_const = C()          # const -> rows where it is surplus
rev_const = C()          # const -> rows where text denotes it but kernel does not reference it
rev_role = C()
per_row_surplus = []
per_row_k = []
n_rows_rev = 0
by_mod = collections.defaultdict(list)
for t in ok:
    by_mod[t["module"]].append(t)
n_done = 0
for mod in sorted(by_mod):
    for t in by_mod[mod]:
        n_done += 1
        recs = db.proof_records_of(t, ("occ", "tactic"))
        proof = t["proof"]
        tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
        alts = case_label_spans(proof, tactics)
        written = {w for w, _c in (t.get("renamed") or ())}
        den_p, notn_p = set(), set()
        cname = NAME[t["c"]]
        scopes = Scopes(namespace=namespace_of(cname), opens=(), module=t["module"])
        blocked = binder_names(proof)
        refspans = []
        for o in recs:
            if o["t"] != "occ":
                continue
            has = "const" in o
            cid = o.get("const") if has else None
            cstate = "absent" if not has else ("null" if cid is None else "id")
            occ_prov[(o["prov"], kindclass(o.get("kind", "")), bool(o.get("original")), bool(o.get("binder")),
                      cstate, bool(o.get("row")))] += 1
            if o["prov"] == "syntax":
                syn_parent[o.get("parent")] += 1
            s, e = o["s"], o["e"]
            txt = proof[s:e]
            if o["prov"] == "fvar":
                if not CANON.match(txt) and txt not in ("_",):
                    noncanon[txt] += 1
                    noncanon_rows.add(t["row"])
                    if len(EX["noncanon:" + txt]) < 3:
                        EX["noncanon:" + txt].append({"row": t["row"], "module": mod, "s": s,
                                                      "ctx": proof[max(0, s - 60):e + 60]})
                continue
            if cid is None:
                view_kind["skipped:const-" + cstate + ":" + o["prov"]] += 1
                if o.get("name") is not None:
                    nullnames[(o["prov"], R.display_parts([tuple(x) for x in o["name"]]))] += 1
                continue
            name = NAME[cid]
            in_alt = any(a <= s and e <= b for a, b in alts)
            k = occurrence_kind(o, name, txt, before=proof[max(0, s - 2):s], after=proof[e:e + 4],
                                case_label=in_alt)
            view_kind[str(k) if k is not None else "none:" + o["prov"] + (":binder" if o.get("binder") else "")] += 1
            if k in DENOTING:
                den_p.add(cid)
            elif k == "notation":
                notn_p.add(cid)
            if k is not None:
                refspans.append((s, e))
            # NC-11 sensitivity on a real reference: had this span been missing, would the instrument
            # (its lexer, skip rules and namespace-only resolver) have named this constant here?
            if k in DENOTING and o.get("original"):
                toks = [a for a in lean_atoms(txt)]
                if not toks:
                    sens[(k, "no_atom")] += 1
                else:
                    tok = toks[0].text
                    if tok in NON_IDENTIFIER_TOKENS:
                        sens[(k, "skipped:non_identifier_token")] += 1
                    elif toks[0].dot_on_term or k == "leading_dot":
                        sens[(k, "skipped:dot_on_term")] += 1
                    elif k == "field_notation" or ("." in tok and tok.split(".", 1)[0] in blocked):
                        sens[(k, "skipped:field_on_local")] += 1
                    elif tok in TACTIC_WORDS and is_tactic_head(proof, s, paren_heads=False):
                        sens[(k, "skipped:tactic_word_at_head")] += 1
                    else:
                        rr = resolve(tok, scopes, UNI, blocked=blocked)
                        sens[(k, "unresolved" if rr is None else ("same" if rr.name == name else "other_constant"))] += 1
            # item 3: original constant occurrences, term or syntax provenance, not a binder
            if o["prov"] in ("term", "syntax") and o.get("original") and not o.get("binder"):
                cat = text_category(txt, name, FULL[cid], o.get("kind", ""))
                txtcat[(cat, o["prov"])] += 1
                if cat in ("NONE", "field_piece_NOT_suffix", "leading_dot_NOT_suffix", "private_full_name"):
                    txtcat_tok[(cat, txt, name)] += 1
                    if len(EX["txt:" + cat]) < 60:
                        EX["txt:" + cat].append({"row": t["row"], "module": mod, "text": txt, "const": name,
                                                 "prov": o["prov"], "kind": o.get("kind"), "macro": o.get("macro"),
                                                 "view": k, "ctx": proof[max(0, s - 60):e + 60]})
                # item 5
                if txt == "rfl":
                    pw = proof[max(0, s - 200):s].rstrip()
                    prev = pw[-1:]
                    cover = [tk for tk in tactics if tk[0] <= s and e <= tk[1]]
                    inner = min(cover, key=lambda x: x[1] - x[0])[2] if cover else ""
                    patt = any(kk in ("Lean.Parser.Tactic.rintro", "Lean.Parser.Tactic.obtain",
                                      "Lean.Parser.Tactic.rcases") for _, _, kk in cover) and (
                        prev in ("⟨", ",", "|", "(") or pw.endswith(("rintro", "with", "obtain", "rcases")))
                    item5[("rfl_text:" + ("in_rcases_pattern" if patt else "elsewhere"), o["prov"], k)] += 1
                    if patt and len(EX["rfl_pattern"]) < 20:
                        EX["rfl_pattern"].append({"row": t["row"], "module": mod, "inner": inner, "const": name,
                                                  "ctx": proof[max(0, s - 60):e + 40]})
                if txt in written or CANON.match(txt):
                    item5[("const_occ_at_a_local_name", o["prov"], k)] += 1
                    if len(EX["local_named_const"]) < 20:
                        EX["local_named_const"].append({"row": t["row"], "module": mod, "text": txt, "const": name,
                                                        "ctx": proof[max(0, s - 60):e + 40]})
                if _is_assign_label(proof, s, e):
                    before = proof[max(0, s - 200):s].rstrip()[-1:]
                    item5[("assign_label_after_" + before, o["prov"], k)] += 1
                    if len(EX["assign_label:" + str(k)]) < 20:
                        EX["assign_label:" + str(k)].append({"row": t["row"], "module": mod, "text": txt, "const": name,
                                                             "ctx": proof[max(0, s - 60):e + 40]})
                if in_alt:
                    item5[("case_alternative_label", o["prov"], k)] += 1
                    if k in DENOTING and len(EX["case_label_denoting"]) < 20:
                        EX["case_label_denoting"].append({"row": t["row"], "module": mod, "text": txt, "const": name,
                                                          "ctx": proof[max(0, s - 60):e + 40]})
            if o["prov"] == "field":
                item5[("structure_field_occ(prov field)", o["prov"], k)] += 1
        rs = sorted(refspans)
        st = [x[0] for x in rs]
        mx, m_ = [], -1
        for x in rs:
            m_ = max(m_, x[1]); mx.append(m_)
        for at in lean_atoms(proof):
            tok = at.text
            a_, e_ = at.char_start, at.char_start + len(tok)
            if proof[e_:e_ + 1] in ("%", "[") and not CANON.match(tok) and not at.dot_on_term:
                j = bisect.bisect_right(st, a_) - 1
                covered = j >= 0 and mx[j] >= e_
                notn_front[(tok + proof[e_], "spanned" if covered else "unspanned")] += 1
            if tok not in NON_IDENTIFIER_TOKENS or tok not in NAME_SET:
                continue
            a_, e_ = at.char_start, at.char_start + len(tok)
            j = bisect.bisect_right(st, a_) - 1
            if j >= 0 and mx[j] >= e_:
                blind[(tok, "spanned")] += 1
                continue
            head = is_tactic_head(proof, a_, paren_heads=False)
            cover = [tk for tk in tactics if tk[0] <= a_ and e_ <= tk[1]]
            prev = proof[max(0, a_ - 200):a_].rstrip()
            patt = (any(kk in ("Lean.Parser.Tactic.rintro", "Lean.Parser.Tactic.obtain", "Lean.Parser.Tactic.rcases")
                        for _, _, kk in cover)
                    and (prev[-1:] in ("⟨", ",", "|", "(") or prev.endswith(("rintro", "with", "obtain", "rcases"))))
            where = "rcases_pattern" if patt else ("tactic_head" if head else "term_position")
            blind[(tok, "unspanned:" + where)] += 1
            if where == "term_position" and len(EX["blind:" + tok]) < 10:
                EX["blind:" + tok].append({"row": t["row"], "module": mod, "ctx": proof[max(0, a_ - 60):e_ + 40]})
        for o in t.get("row_refs") or ():
            rowrefs["stored:" + str(o.get("prov"))] += 1
        rowrefs["placed_by_reader(row:true)"] += sum(1 for o in recs if o.get("row"))
        if t.get("row_refs"):
            rowrefs["rows_with_row_refs"] += 1
        # item 4: the kernel/text gap
        self_c, kc, ks = kref[t["row"]]
        sden, snotn = stmt.get(t["row"], ([], []))
        D = (set(sden) | den_p) - {self_c}
        Nn = (set(snotn) | notn_p) - D - {self_c}
        K = set(kc)
        surplus = K - D
        per_row_surplus.append(len(surplus))
        per_row_k.append(len(K))
        for x in surplus:
            gap_total[ROLE[x]] += 1
            gap_const[x] += 1
            if x in Nn:
                gap_notn[ROLE[x]] += 1
        rev = D - K
        if rev:
            n_rows_rev += 1
        for x in rev:
            rev_const[x] += 1
            rev_role[ROLE[x]] += 1
        gap_rows.write(json.dumps({"row": t["row"], "k": len(K), "d": len(D), "surplus": len(surplus),
                                   "surplus_notation": len(surplus & Nn), "rev": sorted(rev)}) + "\n")
    if n_done % 20000 < len(by_mod[mod]):
        print("rows", n_done, round(time.time() - t0), "s", file=sys.stderr, flush=True)
gap_rows.close()


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


out = {
    "n_ok_rows": len(ok),
    "occ_prov": {"|".join(map(str, k)): v for k, v in sorted(occ_prov.items(), key=lambda x: -x[1])},
    "syntax_parent": dict(syn_parent.most_common()),
    "view_kind": dict(view_kind.most_common()),
    "item3_text_category": {"|".join(k): v for k, v in sorted(txtcat.items(), key=lambda x: -x[1])},
    "item3_odd_by_text": {"|".join(k): v for k, v in txtcat_tok.most_common(200)},
    "item5": {"|".join(map(str, k)): v for k, v in sorted(item5.items(), key=lambda x: -x[1])},
    "nc11_sensitivity_on_real_references": {"|".join(map(str, k)): v for k, v in sorted(sens.items(), key=lambda x: -x[1])},
    "proof_notation_fronts": {"|".join(k): v for k, v in notn_front.most_common(80)},
    "null_const_names": {"|".join(k): v for k, v in nullnames.most_common(50)},
    "nc11_blind_tokens": {"|".join(map(str, k)): v for k, v in sorted(blind.items(), key=lambda x: -x[1])},
    "noncanonical_local_texts": dict(noncanon.most_common(100)),
    "n_noncanonical_local_occ": sum(noncanon.values()), "n_rows_with_noncanonical_local": len(noncanon_rows),
    "row_refs": {str(k): v for k, v in rowrefs.items()},
    "kernel_gap": {
        "n_rows": len(per_row_surplus), "total_kernel_refs": sum(per_row_k),
        "total_surplus": sum(per_row_surplus),
        "rows_with_zero_surplus": sum(1 for x in per_row_surplus if x == 0),
        "surplus_per_row": {"mean": statistics.fmean(per_row_surplus), "median": statistics.median(per_row_surplus),
                            "p90": q(per_row_surplus, 0.9), "p99": q(per_row_surplus, 0.99), "max": max(per_row_surplus)},
        "kernel_refs_per_row": {"mean": statistics.fmean(per_row_k), "median": statistics.median(per_row_k)},
        "surplus_by_role": dict(gap_total.most_common()),
        "surplus_named_only_by_notation_by_role": dict(gap_notn.most_common()),
        "surplus_top_constants": [(NAME[c], ROLE[c], n) for c, n in gap_const.most_common(60)],
        "reverse_rows": n_rows_rev, "reverse_total": sum(rev_const.values()),
        "reverse_by_role": dict(rev_role.most_common()),
        "reverse_top_constants": [(NAME[c], ROLE[c], n) for c, n in rev_const.most_common(60)],
    },
    "wall_s": round(time.time() - t0),
}
json.dump(out, open(f"{LANE}/out/proof_scan.json", "w"), ensure_ascii=False, indent=1)
with open(f"{LANE}/out/proof_examples.jsonl", "w") as fh:
    for k, v in EX.items():
        fh.write(json.dumps({"key": k, "examples": v}, ensure_ascii=False) + "\n")
print(json.dumps({k: out[k] for k in ("view_kind", "item3_text_category", "item5")}, ensure_ascii=False, indent=1))
