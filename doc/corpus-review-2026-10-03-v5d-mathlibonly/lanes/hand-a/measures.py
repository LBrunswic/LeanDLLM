"""MEASURED aggregates over the 100 hand-a dossiers (reads dossiers/<row>.json and release/text/src only).

(a) `renamed` coverage: header-parameter renames that the stored proof shows (inferred by the
    independent source comparison of show.py) but that the row's `renamed` field omits;
(b) premise citation: of each ok row's kernel `premises`, how many the proof TEXT names (an original
    occ of that constant), and how many are tactic-internal (Mathlib.Tactic.*, Mathlib.Meta.*,
    Lean.Grind.*, Aesop.*) or core rewriting plumbing (Eq.mpr/congrArg/of_eq_true/…);
(c) `rfl` tokens in the proofs: which carry an occ (a reference to the constant rfl) and in which
    syntactic context (rcases/obtain/rintro pattern vs term vs match pattern);
(d) comment markers left in any statement or proof text (Article 13);
(e) render ladder levels, universe annotations, `@`, `(… := …)` named args, `x_scmdb` names, and the
    ratio of render length to the source signature length;
(f) binder-notation symbols (∃ ∑ ∏ ⋃ ⨆ ⨅ ∫) in statements and whether any constant span covers them.
Writes measures.json and prints a summary.
"""
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from show import compare, lean_comment_blank  # noqa: E402

ROOT = Path("/data/scmd/scratch/v5d/ml-review")
rows = json.loads((ROOT / "sample.json").read_text())["hand-a"]
PLUMBING = {"Eq.mpr", "Eq.mp", "congrArg", "congrFun", "congrFun'", "congr", "of_eq_true", "eq_self",
            "Eq.trans", "Eq.symm", "Eq.refl", "propext", "eq_true", "eq_false", "iff_self", "True.intro",
            "id", "funext", "forall_congr", "implies_congr", "implies_congr_ctx", "HEq.refl", "eq_of_heq",
            "heq_of_eq", "Exists.casesOn", "Or.casesOn", "And.casesOn", "Eq.ndrec", "implies_true",
            "Iff.intro", "And.intro", "Exists.intro", "rfl", "of_eq_false", "ne_eq", "not_false_eq_true",
            "true_and", "and_true", "true_or", "or_true", "Classical.byContradiction", "Classical.choice"}
INTERNAL = re.compile(r"^(Mathlib\.Tactic\.|Mathlib\.Meta\.|Lean\.Grind\.|Aesop\.|Lean\.Omega|Std\.Tactic\.)")
out = {"renamed": [], "premises": [], "rfl": [], "comments": [], "renders": [], "binder_notation": []}
for r in rows:
    d = json.loads((ROOT / "dossiers" / f"{r}.json").read_text())
    ok = d["status"] == "ok"
    st = d["statement"] or {}
    text = st.get("text") or ""
    proof = d["proof"] or ""
    recs = d["proof_records"] or []
    # (a)
    if ok:
        src = Path(d["source"]["path_node1"]).read_text()
        dt = d["source"]["decl_text"]
        s0 = src.find(dt)
        okc, msg, mapping = compare(lean_comment_blank(src[d["source"]["regions"]["value"][0]:s0 + len(dt)]), proof)
        ren = {w for w, c in (d["renamed"] or [])}
        missing = {w: c for w, c in mapping.items() if w not in ren}
        out["renamed"].append({"row": r, "inferred": mapping, "renamed": d["renamed"], "not_in_renamed": missing})
    # (b)
    if ok:
        prem = [n for _, n in d["kernel"]["premises"]]
        named = {o.get("const_name") for o in recs if o["t"] == "occ" and o.get("original") and o.get("const_name")}
        out["premises"].append({
            "row": r, "n": len(prem), "named_in_text": sorted(p for p in prem if p in named),
            "internal": sorted(p for p in prem if INTERNAL.match(p)),
            "plumbing": sorted(p for p in prem if p in PLUMBING and p not in named)})
    # (c)
    for m in re.finditer(r"(?<![\w.'])rfl(?![\w'])", proof):
        a, b = m.span()
        occ = [o for o in recs if o["t"] == "occ" and o.get("const_name") == "rfl" and o["s"] == a and o["e"] == b]
        line_start = proof.rfind("\n", 0, a) + 1
        ctx = proof[line_start:proof.find("\n", b) if proof.find("\n", b) >= 0 else len(proof)]
        out["rfl"].append({"row": r, "at": a, "has_occ": bool(occ), "line": ctx.strip()[:120]})
    # (d)
    for name, t in (("statement", text), ("proof", proof)):
        if re.search(r"--|/-", t):
            out["comments"].append({"row": r, "where": name})
    # (e)
    if st and text:
        sig = d["source"]["regions"].get("declSig") if d["source"]["regions"] else None
        srcsig = None
        if sig:
            src = Path(d["source"]["path_node1"]).read_text()
            srcsig = src[sig[0]:sig[1]]
        out["renders"].append({
            "row": r, "status_row": d["status"], "level": st["level"], "render_status": st["status"],
            "univ_annot": text.count(".{"), "at": text.count("@"), "named_args": len(re.findall(r"\(\w+ :=", text)),
            "scmdb": len(set(re.findall(r"x_scmdb\d+", text))), "len": len(text),
            "src_sig_len": len(srcsig) if srcsig else None,
            "ratio": round(len(text) / len(srcsig), 2) if srcsig else None})
    # (f)
    if st and text:
        for m in re.finditer(r"[∃∑∏⋃⨆⨅∫]", text):
            i = m.start()
            cov = [sp[4] for sp in st["spans"] if sp[0] <= i < sp[1] and sp[3] is not None and sp[1] - sp[0] <= 4]
            out["binder_notation"].append({"row": r, "sym": m.group(0), "const_span": cov})

# summaries
S = {}
ren = out["renamed"]
S["rows_ok"] = len(ren)
S["rows_with_header_renames"] = sum(1 for x in ren if x["not_in_renamed"])
S["header_renames_absent_from_renamed_field"] = sum(len(x["not_in_renamed"]) for x in ren)
S["rows_renamed_nonempty"] = sum(1 for x in ren if x["renamed"])
pr = out["premises"]
S["premises_total"] = sum(x["n"] for x in pr)
S["premises_named_in_text"] = sum(len(x["named_in_text"]) for x in pr)
S["premises_tactic_internal"] = sum(len(x["internal"]) for x in pr)
S["rows_with_tactic_internal_premises"] = sum(1 for x in pr if x["internal"])
S["premises_plumbing_unnamed"] = sum(len(x["plumbing"]) for x in pr)
S["rows_zero_premises_named"] = sum(1 for x in pr if x["n"] and not x["named_in_text"])
S["rfl_tokens"] = len(out["rfl"])
S["rfl_tokens_with_occ"] = sum(1 for x in out["rfl"] if x["has_occ"])
S["comment_markers_in_text"] = len(out["comments"])
rd = [x for x in out["renders"] if x["status_row"] == "ok"]
S["ok_renders"] = len(rd)
S["level_counts"] = {lvl: sum(1 for x in rd if x["level"] == lvl) for lvl in sorted({x["level"] for x in rd})}
S["renders_with_univ_annot"] = sum(1 for x in rd if x["univ_annot"])
S["renders_with_at"] = sum(1 for x in rd if x["at"])
S["renders_with_named_args"] = sum(1 for x in rd if x["named_args"])
S["renders_with_scmdb_names"] = sum(1 for x in rd if x["scmdb"])
ratios = [x["ratio"] for x in rd if x["ratio"]]
S["render_to_source_sig_ratio_median"] = statistics.median(ratios)
S["render_to_source_sig_ratio_L0_median"] = statistics.median([x["ratio"] for x in rd if x["ratio"] and x["level"] == 0])
S["render_to_source_sig_ratio_L2plus_median"] = statistics.median([x["ratio"] for x in rd if x["ratio"] and x["level"] >= 2])
bn = out["binder_notation"]
S["binder_notation_symbols"] = len(bn)
S["binder_notation_with_const_span"] = sum(1 for x in bn if x["const_span"])
S["binder_notation_by_symbol"] = {s: sum(1 for x in bn if x["sym"] == s) for s in sorted({x["sym"] for x in bn})}
out["summary"] = S
(Path(__file__).parent / "measures.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(S, ensure_ascii=False, indent=1))
for x in out["rfl"]:
    print("RFL", x)
for x in sorted(rd, key=lambda x: -x["ratio"] if x["ratio"] else 0)[:12]:
    print("RATIO", x)
