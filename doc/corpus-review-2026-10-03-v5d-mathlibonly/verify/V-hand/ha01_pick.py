"""Pick one confirmed HA-01 hit per token (seeded) plus the false-positive classes, and print the full
statement render + the notation's source line, for reading by hand."""
import json, random, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
d = json.load(open("stmt_scan.json"))
H = d["ha01_hits"]
rnd = random.Random(20261003)
bytok = collections.defaultdict(list)
for h in H:
    bytok[(h["token"], h["confirmed"])].append(h)
pick = []
for k in sorted(bytok):
    v = bytok[k]
    pick.append(rnd.choice(v))
    if k[1] and len(v) > 40:          # a second one for the big tokens
        pick.append(rnd.choice(v))
want = {h["c"]: h for h in pick}
texts = {}
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        if not any(f'"c":{c},' in line[:20] for c in ()):
            pass
        r = json.loads(line)
        if r["c"] in want and r["form"] == "stmt":
            texts[r["c"]] = r["text"]
src = {}
out = []
for h in pick:
    m = h["module"]
    if m not in src:
        src[m] = open(f"{R}/text/src/{m}.lean").read().split("\n")
    out.append({"row": h["row"], "module": m, "token": h["token"], "confirmed": h["confirmed"],
                "const_at_token": h["const_at_token"], "visible_at_eof": h["visible_at_eof"],
                "decl_line": h["decl_line"], "decl_src": src[m][h["decl_line"] - 1][:160],
                "stmt": texts.get(h["c"])})
json.dump(out, open("ha01_pick.json", "w"), ensure_ascii=False, indent=1)
for o in out:
    print("=" * 100)
    print(o["row"], o["module"], "token", repr(o["token"]), "confirmed", o["confirmed"], "const", o["const_at_token"], "eofvis", o["visible_at_eof"])
    print("  DECL L%d: %s" % (o["decl_line"], o["decl_src"]))
    print("  STMT:", o["stmt"][:700])
