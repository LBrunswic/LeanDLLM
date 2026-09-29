"""List a dossier row's slots compactly, flagging anomalies: empty, Lp-truncated, `:=`, ` where `,
`by `, comment markers, a leading keyword/written name, `|` constructors, record-vs-bank source."""
import json, re, sys
D = "/data/scmd/scratch/v5c-review/dossiers"
KW = re.compile(r"^(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|noncomputable|protected|private|irreducible_def|nonrec|partial|unsafe|scoped|local)\b")
for arg in sys.argv[1:]:
    i = int(arg)
    d = json.load(open(f"{D}/row_{i}.json"))
    print(f"=== row {i} {d['decl']} — {len(d['slots'])} slots")
    for s in d["slots"]:
        t = s["slot_text"]
        flags = []
        if not t.strip(): flags.append("EMPTY")
        if s["truncated_at_lp"]: flags.append("LP-TRUNC")
        if ":=" in t: flags.append(":=")
        if re.search(r"\bwhere\b", t): flags.append("where")
        if re.search(r"(^|\s)by\s", t): flags.append("by")
        if "--" in t or "/-" in t: flags.append("COMMENT")
        if KW.match(t.strip()): flags.append("KW")
        if re.match(r"^[^\s(\[{⦃:]+\s", t.strip()) and not t.strip().startswith(":"): flags.append("NAME?")
        if re.search(r"(^|\s)\|\s", t): flags.append("|")
        if t.rstrip().endswith(":"): flags.append("ENDS-COLON")
        print(f"  P{s['j']:<3} {s['slot_tokens']:>4}t {s['type_source']:6s} {s['premise_keyword'] or '-':9s} ptd={s['pointed_by'] or 'NONE':12s} {','.join(flags):18s} {s['premise']}")
        print(f"        {t[:400]}")
