"""Database-scale checks on text/rows.jsonl (streamed), sizing classes the hand reading found:

1. `#adaptation_note` in a stored proof, by (status, check): comment blanking removes the doc comment
   the command syntactically requires (row 226372).
2. `split_ifs ... with <names>` in an `ok` proof where a name after `with` is not canonical
   (row 166293: the binder has no record, so it is never renamed).
3. `ok` proofs holding whitespace-only lines (blanked comments, Article 13).
4. Proof-size distribution of `ok` rows: one-token closures (`rfl`, `.rfl`, `Iff.rfl`, `⟨⟩`, `trivial`,
   `by simp`, `by rfl`, `by aesop`, `by cat_disch`, `by decide`, `by norm_num`, `by simp_all`, `by tauto`,
   `by grind`, `by omega`, `by ext; simp`, `by simp [x]`-free), and proofs that are a bare constant
   application with no tactic.
5. `as_aux_lemma` in a stored proof, by status.

Writes scale_text_rows.json beside this script's lane dir and prints a summary.
"""
import collections
import json
import re

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/lanes/hand-b/scale_text_rows.json"
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
ONE_TOKEN = {"rfl", ".rfl", "Iff.rfl", "⟨⟩", "trivial", "by rfl", "by simp", "by aesop", "by cat_disch",
             "by decide", "by norm_num", "by simp_all", "by tauto", "by grind", "by omega", "by trivial",
             "by exact rfl", "by rfl;", "by ext; simp", "by ext; rfl", "by positivity", "by fun_prop",
             "by continuity", "by measurability", "by linarith", "by ring", "by infer_instance",
             "inferInstance", "Eq.refl _", "by constructor", "by simp only", "by norm_cast", "by push_cast",
             "by bound", "by lia", "by apply_rules", "le_rfl", "le_refl _", "by aesop_cat", "by abel",
             "by field_simp", "by nlinarith", "by tauto!", "by exact le_rfl", "by subst_vars; rfl"}

status = collections.Counter()
adapt = collections.Counter()
adapt_ex = []
split_bad, split_ok_rows, split_ex = 0, 0, []
blank_rows = 0
ok = 0
one_tok = collections.Counter()
aux = collections.Counter()
sizes = collections.Counter()
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        st = t["status"]
        status[st] += 1
        p = t.get("proof") or ""
        if "#adaptation_note" in p:
            adapt[(st, t.get("check"))] += 1
            if len(adapt_ex) < 8:
                adapt_ex.append((t["row"], t["module"], st, t.get("check")))
        if "as_aux_lemma" in p:
            aux[(st, t.get("check"))] += 1
        if st != "ok":
            continue
        ok += 1
        if any(ln and not ln.strip() for ln in p.split("\n")):
            blank_rows += 1
        has_split = False
        for m in re.finditer(r"split_ifs[^\n]*?\bwith\b([^\n]*)", p):
            has_split = True
            names = re.findall(r"[^\s⟨⟩(),|\[\]<;>]+", m.group(1))
            bad = [n for n in names if not CANON.match(n) and n not in ("_", "-", "rfl", "·")]
            if bad:
                split_bad += 1
                if len(split_ex) < 12:
                    split_ex.append((t["row"], t["module"], m.group(0)[:80]))
        split_ok_rows += has_split
        body = p[2:].strip() if p.startswith(":=") else p.strip()
        norm = " ".join(body.split())
        if norm in ONE_TOKEN:
            one_tok[norm] += 1
        ntok = len(re.findall(r"\S+", body))
        sizes["1" if ntok <= 1 else "2-3" if ntok <= 3 else "4-10" if ntok <= 10 else "11-30" if ntok <= 30
              else "31-100" if ntok <= 100 else ">100"] += 1
res = {
    "status": status, "n_ok": ok,
    "adaptation_note_by_status_check": {f"{a}/{b}": n for (a, b), n in adapt.items()},
    "adaptation_note_examples": adapt_ex,
    "as_aux_lemma_by_status_check": {f"{a}/{b}": n for (a, b), n in aux.items()},
    "ok_rows_with_split_ifs_with": split_ok_rows, "ok_split_ifs_with_noncanonical_name": split_bad,
    "split_examples": split_ex,
    "ok_rows_with_whitespace_only_lines": blank_rows,
    "ok_one_token_closures_total": sum(one_tok.values()), "ok_one_token_closures": one_tok.most_common(),
    "ok_proof_size_whitespace_tokens": sizes,
}
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1, default=list)
print(json.dumps(res, ensure_ascii=False, indent=1, default=list)[:6000])
