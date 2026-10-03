"""One dossier per hand-review row: everything a reader needs to judge the row, so the hand lanes never
open the reader's whole-table indexes (`Database.row_text` holds every render, ~13 GB here).

`python make_dossiers.py <reader dir> <release dir> <sample.json> <out dir>` writes, per row `i`:
- `<i>.json`: the text row, its statement render, statement references, proof records (`occ`,
  `tactic`, `local`, `macro`, as `proof_records_of` maps them into the proof's code points), the
  kernel row (premises and references with names), the source declaration and its context;
- `<i>.md`: the same, laid out for reading.
Every constant id is printed with its full name (`Database.display` of its name id).
Run where memory is plentiful (the remote); copy the directory to node1.
"""
import json
import re
import sys
from pathlib import Path

READER, REL, SAMPLE, OUT = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
sys.path.insert(0, READER)
import scmdb_reader as R  # noqa: E402

db = R.Database(REL)
sample = json.load(open(SAMPLE))
lane_of = {r: lane for lane in ("hand-a", "hand-b") for r in sample[lane]}
want = sorted(lane_of)
OUT.mkdir(parents=True, exist_ok=True)
C = db.constants


def cname(cid):
    return None if cid is None else db.display(C[cid]["name"])


kernel = {}
for i, k in enumerate(db.rows()):
    if i in lane_of:
        kernel[i] = k
CONTEXT = re.compile(r"^\s*(variable|open|namespace|section|end|universe|noncomputable section|"
                     r"local notation|notation|scoped|local infix|infix|set_option|attribute \[local|"
                     r"include|omit|suppress_compilation|local macro|macro)\b")

for i in want:
    t = db.row_text(i)
    k = kernel[i]
    st = t.get("statement")
    srefs = db.statement_refs_of(t) if t.get("stmt") else None
    m = db._module(t["module"])
    src = m["src"]
    decls = m["decls"].get(t["c"], [])
    decl = next((d for d in decls if "value" in d.get("regions", {})), decls[0] if decls else None)
    ctx, decl_text, line0 = [], None, None
    if decl:
        decl_text = src[decl["s"]:decl["e"]]
        line0 = src.count("\n", 0, decl["s"]) + 1
        before = src[:decl["s"]].split("\n")
        ctx = [(n + 1, ln) for n, ln in enumerate(before) if CONTEXT.match(ln)]
    try:
        precs = db.proof_records_of(t, ("occ", "tactic", "local", "macro")) if t.get("proof") else None
        perr = None
    except Exception as ex:                                    # recorded, never hidden
        precs, perr = None, f"{type(ex).__name__}: {ex}"
    proof = t.get("proof") or ""
    d = {
        "row": i, "lane": lane_of[i], "module": t["module"], "const": t["c"], "name": cname(t["c"]),
        "status": t["status"], "check": t.get("check"), "tags": t.get("tags"), "raw": t.get("raw"),
        "renamed": t.get("renamed"),
        "statement": None if st is None else {
            "form": st["form"], "level": st["level"], "status": st["status"], "text": st["text"],
            "tries": st.get("tries"), "err": st.get("err"),
            "locals": st.get("locals"),
            "spans": [[s, e, kind, cid, cname(cid), st["text"][s:e]] for s, e, kind, cid, _ in st["spans"]]},
        "statement_refs": None if srefs is None else
            [[s, e, kind, cid, cname(cid), st["text"][s:e]] for s, e, kind, cid, _ in srefs],
        "proof": t.get("proof"),
        "proof_records_error": perr,
        "proof_records": None if precs is None else [
            {**{kk: v for kk, v in o.items() if kk not in ("cmd",)}, "text": proof[o["s"]:o["e"]],
             **({"const_name": cname(o["const"])} if o.get("const") is not None else {})}
            for o in precs],
        "kernel": {"premises": [[p, cname(p)] for p in k.get("premises") or ()],
                   "references": [[c, role, side, cname(c)] for c, role, side in k.get("references") or ()],
                   "vocabulary": [[v, cname(v)] for v in k.get("vocabulary") or ()],
                   "axioms": k.get("axioms"), "flags": k.get("flags"), "ambient": k.get("ambient")},
        "source": {"path_node1": f"/data/scmd/scratch/v5d/ml-review/release/text/src/{t['module']}.lean",
                   "decl_line": line0, "decl_text": decl_text,
                   "regions": decl and decl.get("regions"), "decl_kind": decl and decl.get("kind"),
                   "after_colon": decl and decl.get("after_colon"), "context_lines": ctx},
    }
    (OUT / f"{i}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    md = [f"# row {i} — `{d['name']}`", "",
          f"- module: `{t['module']}` (source line {line0}); lane {lane_of[i]}",
          f"- status: **{t['status']}**, check `{t.get('check')}`, tags `{t.get('tags')}`",
          f"- renamed (source → canonical): {t.get('renamed')}"]
    if st is not None:
        md += [f"- statement render: form `{st['form']}`, level L{st['level']}, status `{st['status']}`", "",
               "## Statement (rendered from the kernel type)", "", "```lean", st["text"], "```", "",
               "| span | text | kind | constant |", "|---|---|---|---|"]
        md += [f"| {s}-{e} | `{st['text'][s:e]}` | {kind} | `{cname(cid)}` |"
               for s, e, kind, cid, _ in st["spans"] if cid is not None]
    md += ["", "## Proof (as stored)", "", "```lean", proof, "```", ""]
    if perr:
        md += [f"**proof_records_of raised:** `{perr}`", ""]
    if precs is not None:
        md += ["| span | text | t | prov | syntax kind | original | constant / local | tactic |",
               "|---|---|---|---|---|---|---|---|"]
        for o in sorted(precs, key=lambda o: (o["s"], -o["e"])):
            if o["t"] == "macro":
                continue
            who = (f"`{cname(o['const'])}`" if o.get("const") is not None else
                   f"option `{o.get('name')}`" if o.get("prov") == "option" else
                   f"fvar {o.get('fvar')}" if o.get("fvar") else
                   f"local `{o.get('name')}` canon {o.get('canon')}" if o["t"] == "local" else "")
            row = " (row ref)" if o.get("row") else ""
            md.append(f"| {o['s']}-{o['e']} | `{proof[o['s']:o['e']][:60]}` | {o['t']} | {o.get('prov', '')} | "
                      f"{o.get('kind', '')} | {o.get('original', '')} | {who}{row} | {o.get('tactic', '')} |")
    md += ["", f"## Source declaration (`{d['source']['path_node1']}`, line {line0})", ""]
    if ctx:
        md += ["Context lines above it in the file (namespace / variable / open / notation ...):", "", "```lean"]
        md += [f"{n:5d}  {ln}" for n, ln in ctx[-40:]]
        md += ["```", ""]
    md += ["```lean", decl_text or "(no decl record)", "```", "",
           f"regions: `{json.dumps(d['source']['regions'])}`", "",
           "## Kernel row", "",
           f"- premises ({len(d['kernel']['premises'])}): " + ", ".join(f"`{n}`" for _, n in d["kernel"]["premises"]),
           f"- axioms: {d['kernel']['axioms']}; flags: {d['kernel']['flags']}",
           f"- references ({len(d['kernel']['references'])}; side 1 statement, 2 proof, 3 both): " +
           ", ".join(f"`{n}` ({role}, {side})" for _, role, side, n in d["kernel"]["references"][:200])]
    (OUT / f"{i}.md").write_text("\n".join(md) + "\n")
print(len(want), "dossiers in", OUT)
