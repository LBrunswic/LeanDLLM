"""Mechanical pre-check for lane hand-b: one report per sampled row, used BESIDE the hand reading.

For each row of sample.json["hand-b"] it reads the dossier (dossiers/<row>.json) and the module's own
text records and source file from the release (streamed, one module at a time), then:

1. ALIGN — re-derives the stored proof from the source independently of the builder and the reader
   (no `ProofAlignment`): the declaration's value region to the end of the command, every comment
   character blanked (newlines kept), then compared LINE BY LINE after leading spaces, token by token,
   identifiers compared through a rename map that must be a function and injective, and every
   renamed target canonical (`[xh][₀-₉]+`). Any other difference is reported verbatim.
2. STMT-UNCOVERED — every identifier of the statement text that no const-carrying span covers and that
   is not a canonical local, a universe name or a keyword.
3. PROOF-UNCOVERED — every identifier of the stored proof that no `occ`/`local` record covers, minus
   canonical locals and a tactic/term keyword stop-list (printed, so the reader can re-judge).
4. OCC-NAME — every constant occurrence whose text is not a dotted suffix of the constant's printed
   name (aliases, fields, case labels, notation, `_root_`, private names are listed for hand checking),
   and every constant occurrence that sits in a syntactic label position (`| x =>`, `(x := …)`,
   `{ x := … }`).
5. PREMISES — kernel premises that no proof occurrence names (they come from tactics/elaboration).
6. CHECK — the row-check record (status, err, raw) and the stmt render record (status, err, tries)
   for refused rows.

Usage (capped scope, see COMMON.md):
  python precheck.py <out_dir>
Writes <out_dir>/<row>.txt and <out_dir>/summary.json.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path("/data/scmd/scratch/v5d/ml-review")
REL = ROOT / "release"
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")


def letterlike(v):
    return ((0x3B1 <= v <= 0x3C9 and v != 0x3BB) or (0x391 <= v <= 0x3A9 and v not in (0x3A0, 0x3A3))
            or 0x3CA <= v <= 0x3FB or 0x1F00 <= v <= 0x1FFE or 0x2100 <= v <= 0x214F
            or 0x1D49C <= v <= 0x1D59F or (0xC0 <= v <= 0xFF and v not in (0xD7, 0xF7))
            or 0x100 <= v <= 0x17F)


def idfirst(c):
    return "a" <= c <= "z" or "A" <= c <= "Z" or c == "_" or letterlike(ord(c))


def idrest(c):
    v = ord(c)
    return (idfirst(c) or "0" <= c <= "9" or c in "'!?" or 0x2080 <= v <= 0x2089
            or 0x2090 <= v <= 0x209C or 0x1D62 <= v <= 0x1D6A or v == 0x2C7C)


def tokens(s, dotted=True):
    """(start, end, text) of each identifier in s; with dotted, `a.b.c` is one token (Lean's dotted
    identifier), else each part separately. «…» escapes are one identifier part."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == '"':                       # skip string literals
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            i = j + 1
            continue
        if (idfirst(c) or c == "«") and (i == 0 or not idrest(s[i - 1])):
            j = i
            while True:
                if j < n and s[j] == "«":
                    k = s.find("»", j)
                    j = (k + 1) if k >= 0 else n
                else:
                    while j < n and idrest(s[j]):
                        j += 1
                if dotted and j + 1 < n and s[j] == "." and (idfirst(s[j + 1]) or s[j + 1] == "«"):
                    j += 1
                    continue
                break
            out.append((i, j, s[i:j]))
            i = j
            continue
        i += 1
    return out


KEYWORDS = set("""fun by have show from let at with then else if match do return this Type Sort Prop in using
only generalizing calc suffices obtain intro intros rintro exact apply refine rw rwa simp simpa simp_all
simp_rw dsimp norm_num ring ring_nf linarith nlinarith positivity omega decide rfl constructor use exists
cases rcases induction case next all_goals any_goals first try repeat iterate exfalso contradiction
by_contra by_cases push_neg contrapose specialize unfold change convert congr ext funext aesop tauto
trivial assumption field_simp gcongr filter_upwards subst symm left right exacts fconstructor fapply lift
set nth_rewrite nth_rw erw conv lhs rhs arg enter norm_cast push_cast exact_mod_cast apply_fun haveI letI
infer_instance where deriving instance theorem lemma def abbrev end namespace section open variable
private protected noncomputable universe u v w u_1 u_2 u_3 u_4 u_5 u_6 v_1 v_2 w_1 w_2 mono continuity
measurability fun_prop bound split_ifs split interval_cases fin_cases tfae_have tfae_finish choose
peel refine_lift rename_i clear revert generalize induction' cases' rcases' obtain' wlog simp? exact?
apply? says to_additive mk_iff simps ext1 congr! congrm abel abel_nf module group noncomm_ring
linear_combination polyrith nlinarith! positivity! bound! norm_num1 simp_intro unfold_let delta
exists_i existsi refine' rsuffices replace observe classical inferInstance decreasing_by termination_by
sorry admit stop done skip pure try? aesop_cat cat_disch coherence monoidal bicategory slice_lhs
slice_rhs reassoc reassoc_of elementwise discrete_cases mono pi_lower_bound qify zify push_neg! lia
grind fun_cases match_scalars Nat Int contrapose! by_contra! exacts! cases_type casesm constructorm
rintros obtain! choose! nofun nomatch show_term simp_arith dsimp only simp_all? rw_mod_cast assumption_mod_cast
norm_num! bv_omega decide! native_decide unfold_projs eta_reduce beta_reduce whnf apply_rules solve_by_elim
apply_assumption exact! hint calc! conv_lhs conv_rhs pattern ext! funext! inhabit nontriviality
by_contra' measurability! norm_num at says""".split())


def strip_comments(text, base, comments):
    out = list(text)
    for a, b in comments:
        for k in range(max(a, base), min(b, base + len(text))):
            if out[k - base] != "\n":
                out[k - base] = " "
    return "".join(out)


def align(region, proof):
    """Independent line-by-line comparison. Returns (renames, problems, n_lines_src, n_lines_proof,
    n_shifted)."""
    rl, pl = region.split("\n"), proof.split("\n")
    renames, problems, shifted = {}, [], 0
    if len(rl) != len(pl):
        problems.append(f"line count differs: source {len(rl)} proof {len(pl)}")
    for n, (r, p) in enumerate(zip(rl, pl)):
        ri, pi_ = len(r) - len(r.lstrip(" ")), len(p) - len(p.lstrip(" "))
        if ri != pi_ and r.strip():
            shifted += 1
        r2, p2 = r[ri:], p[pi_:]
        if r2 == p2:
            continue
        rt, pt = tokens(r2, dotted=False), tokens(p2, dotted=False)
        # rebuild the non-identifier skeletons
        def skel(s, toks):
            parts, last = [], 0
            for a, b, _ in toks:
                parts.append(s[last:a])
                parts.append("\0")
                last = b
            parts.append(s[last:])
            return "".join(parts)
        if skel(r2, rt) != skel(p2, pt) or len(rt) != len(pt):
            problems.append(f"line {n + 1} differs beyond identifiers:\n      src  : {r2!r}\n      proof: {p2!r}")
            continue
        for (_, _, w), (_, _, c) in zip(rt, pt):
            if w == c:
                continue
            if not CANON.match(c):
                problems.append(f"line {n + 1}: {w!r} -> {c!r} (target not canonical)")
            if renames.setdefault(w, c) != c:
                problems.append(f"line {n + 1}: {w!r} -> both {renames[w]!r} and {c!r}")
    inv = {}
    for w, c in renames.items():
        if c in inv and inv[c] != w:
            problems.append(f"not injective: {inv[c]!r} and {w!r} -> {c!r}")
        inv[c] = w
    return renames, problems, len(rl), len(pl), shifted


def name_matches(text, name):
    """Is `text` (as written) a dotted suffix of the constant's printed name?"""
    t = text
    for pre in ("_root_.", "@"):
        if t.startswith(pre):
            t = t[len(pre):]
    t = t.lstrip(".")
    nm = name
    if nm.startswith("_private."):
        parts = nm.split(".")
        k = next((i for i, p in enumerate(parts) if p.isdigit()), None)
        if k is not None:
            nm = ".".join(parts[k + 1:])
    return nm == t or nm.endswith("." + t)


def main():
    sample = json.load(open(ROOT / "sample.json"))
    rows = sample["hand-b"]
    summary = {}
    by_mod = {}
    for r in rows:
        j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
        by_mod.setdefault(j["module"], []).append((r, j))
    for mod, items in sorted(by_mod.items()):
        consts = {j["const"] for _, j in items}
        src = (REL / "text" / "src" / f"{mod}.lean").read_text(encoding="utf-8")
        comments, decls, checks, renders, rowrecs, by_cmd = [], {}, {}, {}, {}, {}
        with open(REL / "text" / "modules" / f"{mod}.jsonl", encoding="utf-8") as fh:
            for line in fh:
                o = json.loads(line)
                t = o["t"]
                if t == "comment":
                    comments.append((o["s"], o["e"]))
                elif t == "decl":
                    for c in o["consts"]:
                        if c in consts:
                            decls.setdefault(c, []).append(o)
                elif t == "check" and o.get("const") in consts:
                    checks[o["const"]] = o
                elif t == "render" and o.get("const") in consts:
                    renders.setdefault(o["const"], []).append(o)
                elif t == "row" and o.get("const") in consts:
                    rowrecs[o["const"]] = o
                elif "cmd" in o and t in ("occ", "local", "tactic", "macro"):
                    by_cmd.setdefault(o["cmd"], []).append(o)
        for r, j in items:
            L = [f"# row {r}  {j['name']}  [{j['status']} / {j['check']}]  module {mod}"]
            S = {"row": r, "status": j["status"], "check": j["check"]}
            c = j["const"]
            st = j.get("statement")
            # ---- 6: check / render records
            ck = checks.get(c)
            L.append(f"CHECK record: {json.dumps(ck, ensure_ascii=False)[:1500] if ck else None}")
            for rr in renders.get(c, []):
                L.append(f"RENDER record form={rr['form']} level={rr['level']} status={rr['status']} "
                         f"tries={rr['tries']} err={str(rr['err'])[:800]!r}")
                if j["status"] != "ok" and rr.get("text"):
                    L.append("  render text: " + rr["text"][:1500])
            if c not in renders:
                L.append("RENDER record: none in this module's records")
            # ---- 2: statement
            if st and st.get("text"):
                text = st["text"]
                cov = [(a, b) for a, b, kind, cid, *_ in st["spans"] if cid is not None]
                loc = [(a, b) for a, b, *_ in (st.get("locals") or [])]
                unc = []
                for a, b, w in tokens(text):
                    if any(x <= a and b <= y for x, y in cov) or any(x <= a and b <= y for x, y in loc):
                        continue
                    if CANON.match(w) or w in KEYWORDS:
                        continue
                    unc.append(w)
                L.append(f"STMT len={len(text)} ↑={text.count('↑')} @={text.count('@')} ⋯={text.count('⋯')} "
                         f"✝={text.count('✝')} sorry={'sorry' in text} «={text.count('«')} _scmdb={'_scmdb' in text}")
                L.append(f"STMT-UNCOVERED identifiers: {unc}")
                S["stmt_uncovered"] = unc
                inst_named = re.findall(r"\[x[₀-₉]+ : [^\]]*\]", text)
                if inst_named:
                    L.append(f"STMT named instance binders: {inst_named}")
            # ---- 1: alignment
            ds = [d for d in decls.get(c, []) if "value" in d["regions"]]
            if j.get("proof") and len(ds) == 1:
                d = ds[0]
                vs, de = d["regions"]["value"][0], d["e"]
                region = strip_comments(src[vs:de], vs, [x for x in comments if x[1] > vs and x[0] < de])
                ren, probs, nr, np_, sh = align(region, j["proof"])
                L.append(f"ALIGN src_lines={nr} proof_lines={np_} shifted_lines={sh} renames={ren}")
                for p in probs:
                    L.append("  ALIGN-PROBLEM " + p)
                dossier_pairs = dict(map(tuple, j.get("renamed") or []))
                header = {w: cn for w, cn in ren.items() if w not in dossier_pairs}
                L.append(f"  renames not in `renamed` (header parameters): {header}")
                extra = {w: cn for w, cn in dossier_pairs.items() if ren.get(w) != cn}
                if extra:
                    L.append(f"  `renamed` pairs not seen in the text diff: {extra}")
                S["align_problems"] = probs
                S["renames"] = ren
                S["blank_lines_from_comments"] = sum(1 for ln in j["proof"].split("\n") if ln and not ln.strip())
                L.append(f"  whitespace-only lines in proof: {S['blank_lines_from_comments']}")
            elif j.get("proof"):
                L.append(f"ALIGN: {len(ds)} decl records with a value for this constant")
            # ---- 3/4: proof references
            pr = j.get("proof_records") or []
            proof = j.get("proof") or ""
            if proof:
                occ = [o for o in pr if o["t"] == "occ"]
                locs = [o for o in pr if o["t"] == "local"]
                tac = [o for o in pr if o["t"] == "tactic"]
                spans = [(o["s"], o["e"]) for o in occ + locs]
                tacstarts = {o["s"] for o in tac}
                unc = []
                for a, b, w in tokens(proof):
                    if any(x <= a < y or x < b <= y for x, y in spans):
                        continue
                    if CANON.match(w):
                        continue
                    first = w.split(".")[0]
                    if w in KEYWORDS or first in KEYWORDS:
                        continue
                    if a in tacstarts:
                        unc.append(f"{w}@{a}(tactic-start)")
                        continue
                    ctx = proof[max(0, a - 25):b + 25].replace("\n", "⏎")
                    unc.append(f"{w}@{a}  «{ctx}»")
                L.append(f"PROOF-UNCOVERED identifiers ({len(unc)}):")
                for u in unc:
                    L.append("   " + u)
                S["proof_uncovered"] = unc
                odd = []
                for o in occ:
                    if o.get("const") is None:
                        continue
                    nm = o.get("const_name") or "?"
                    txt = o["text"]
                    a, b = o["s"], o["e"]
                    after = proof[b:b + 4]
                    before = proof[max(0, a - 3):a]
                    flags = []
                    if not name_matches(txt, nm):
                        flags.append("TEXT≠NAME")
                    if re.match(r"\s*=>", proof[b:b + 6]) and ("|" in proof[max(0, a - 40):a].split("\n")[-1]):
                        flags.append("CASE-LABEL?")
                    if re.match(r"\s*:=", proof[b:b + 5]) and re.search(r"[({,]\s*$", proof[max(0, a - 4):a]):
                        flags.append("NAMED-ARG/FIELD-LABEL?")
                    if o.get("row"):
                        flags.append("row-ref")
                    if o.get("prov") not in ("term", "field") or o.get("kind") != "ident" or not o.get("original"):
                        flags.append(f"prov={o.get('prov')} kind={o.get('kind')} original={o.get('original')}")
                    if flags:
                        odd.append(f"{a}-{b} {txt!r} -> {nm}  {flags}  ctx=«{proof[max(0, a - 20):b + 20]!r}»")
                L.append(f"OCC-NAME flagged ({len(odd)}) of {sum(1 for o in occ if o.get('const') is not None)} const occs:")
                for x in odd:
                    L.append("   " + x)
                S["occ_flagged"] = odd
                # overlapping const occ spans
                cs = sorted((o["s"], o["e"], o.get("const_name")) for o in occ if o.get("const") is not None)
                ov = [(x, y) for x, y in zip(cs, cs[1:]) if y[0] < x[1]]
                if ov:
                    L.append(f"OVERLAPPING const occ spans: {ov[:20]}")
                named = {o.get("const_name") for o in occ if o.get("const") is not None}
                prem = [n for _, n in j["kernel"]["premises"]]
                unnamed = [n for n in prem if n not in named]
                L.append(f"PREMISES {len(prem)}; named by a proof occurrence {len(prem) - len(unnamed)}; "
                         f"not named in the text: {unnamed}")
                S["n_premises"] = len(prem)
                S["n_premises_unnamed"] = len(unnamed)
            (OUT / f"{r}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
            summary[r] = S
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(len(summary), "rows")


main()
