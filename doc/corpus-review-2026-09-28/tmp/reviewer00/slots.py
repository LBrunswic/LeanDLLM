"""Print every slot of a dossier row with automatic flags. reviewer00 scratch. Usage: slots.py ROW [--full]"""
import json, sys, re
i = int(sys.argv[1]); full = "--full" in sys.argv
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{i}.json"))
KW = r"^(private |protected |noncomputable |nonrec |partial |unsafe )*(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b"
for s in d["slots"]:
    t = s["slot_text"]; f = []
    if s["slot_tokens"] == 0: f.append("EMPTY")
    if s["truncated_at_lp"]: f.append("TRUNC")
    if re.search(KW, t.strip()): f.append("KEYWORD")
    if re.search(r"--|/-", t): f.append("COMMENT?")
    if re.search(r":=|\bwhere\b|\bby\b", t): f.append("BODY?")
    if not re.search(r"(^|\s):\s", " " + t) and s["type_source"] == "record": f.append("NO-COLON")
    src = s["premise_stmt_source"] or ""
    if "/--" in src: f.append("src-docstring")
    print(f"--- slot {s['j']} {s['premise']} [{s['pointed_by'] or 'NOTHING'}] {s['slot_tokens']}tok {s['type_source']} kw={s['premise_keyword']} recs={s['n_records_with_this_name']} FLAGS={f}")
    print("   ", t if full or len(t) < 400 else t[:400] + " …")
