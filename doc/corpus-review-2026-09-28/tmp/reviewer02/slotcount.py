"""Approximate distinct constants spelled per slot: record slots via the premise's own .ilean
statement refs that land inside the SHOWN slot text; bank slots via a regex over the type."""
import json, sys, sqlite3, re
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import from_source_with_map
I = json.load(open("/data/scmd/scratch/v5c-review/tmp/reviewer02/name_index.json"))
con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
BANKRE = re.compile(r"(?<![\w.'])((?:[A-Z][\w']*\.)*[A-Za-z][\w']*(?:\.[\w']+)*)")
KW = {"Type","Sort","Prop","fun","forall","let","if","then","else","in","by","with","u_1","u_2","u_3","u_4","max"}
tot = 0
for s in d["slots"]:
    p = s["premise"]; shown = s["slot_text"]
    rec = next((r for r in I.get(p, []) if r["has_pp"]), None)
    if rec and s["type_source"] == "record":
        want, m = from_source_with_map(p, rec["stmt_source"])
        rest_off = len(p)  # want = name + rest; slot text = rest (leading space stripped in decode)
        refs = con.execute('select const, char_start, char_end, first_piece from ref where decl_ord=? and "where"="statement"', (rec["ord"],)).fetchall()
        consts = set()
        for c, a, b, fp in refs:
            if a < len(m) and m[a] >= 0:
                pos = m[a] - rest_off
                if 0 <= pos < len(shown) + 1:
                    consts.add(c)
        n = len(consts)
        how = "refs"
    else:
        # bank: binder names are lowercase single tokens or bound after ( / { / [x :
        binders = set(re.findall(r"[({\[]\s*([\w'₀-₉ ]+?)\s*:", shown))
        bnames = {b for grp in binders for b in grp.split()}
        ids = [x for x in BANKRE.findall(shown) if x not in KW and x not in bnames and not re.fullmatch(r"[a-zα-ωA-Z]_?\d*|[a-z]\w{0,1}", x)]
        consts = set(ids); n = len(consts); how = "regex"
    tot += n
    if "-v" in sys.argv:
        print(s["j"], p.split(".")[-1], how, n, sorted(consts)[:12])
print("TOTAL", tot)
