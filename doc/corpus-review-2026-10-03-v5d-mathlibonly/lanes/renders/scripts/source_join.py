"""Join every accepted `stmt` render with its source declaration (text/modules decl records +
text/src), streamed module by module.

1. Inflation: length of the render (whitespace collapsed) over the length of the source's `declSig`
   region (comments blanked, whitespace collapsed), by ladder level. The source omits section
   `variable`s the render includes, so the ratio is > 1 even for a faithful L0 print; read it ACROSS
   levels.
2. Hand-review packets: a seeded uniform sample of 40 accepted stmt renders, and 6 per level L1..L6,
   each with the render, the source header (declId..value), and the file's scope lines above it.
"""
import collections
import json
import random
import re
import sys

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, REL, Names, constproj, pct, rss_mb  # noqa: E402

N = Names()
C = constproj()
rng = random.Random(20261003)

# accepted stmt renders: c -> (level, status, n)
stmt = {}
with open(OUT / "render_index2.tsv") as fh:
    hdr = fh.readline().rstrip("\n").split("\t")
    for line in fh:
        d = dict(zip(hdr, line.rstrip("\n").split("\t")))
        if d["form"] == "stmt" and d["status"] in ACCEPTED:
            stmt[int(d["c"])] = (int(d["level"]), d["status"], int(d["n"]))
ids = sorted(stmt)
uniform = set(rng.sample(ids, 40))
by_level = collections.defaultdict(list)
for c in ids:
    by_level[stmt[c][0]].append(c)
strat = set()
for lv in range(1, 7):
    strat |= set(rng.sample(by_level[lv], min(6, len(by_level[lv]))))
want = uniform | strat
# the texts of the sampled renders
texts = {}
WS0 = re.compile(r"\s+")
clen = {}
texts_all = {}
with open(REL / "text" / "renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"form":"stmt"' not in line[:200]:
            continue
        r = json.loads(line)
        if r["c"] not in stmt:
            continue
        clen[r["c"]] = len(WS0.sub(" ", r["text"]).strip())
        texts_all[r["c"]] = r["text"]
        if r["c"] in want:
            texts[r["c"]] = r["text"]
by_mod = collections.defaultdict(set)
for c in ids:
    by_mod[C["module"][c]].add(c)

WS = re.compile(r"\s+")
OPEN, CLOSE = "([{⦃⟨⟦", ")]}⦄⟩⟧"


def concl(t):
    """The text after the first top-level ` :` (the conclusion), whitespace collapsed."""
    depth = 0
    for i, ch in enumerate(t):
        if ch in OPEN:
            depth += 1
        elif ch in CLOSE:
            depth -= 1
        elif ch == ":" and depth == 0 and (i == 0 or t[i - 1] == " ") and (i + 1 < len(t) and t[i + 1] in " \n") :
            return WS.sub(" ", t[i + 1:]).strip()
    return None


cratio = collections.defaultdict(list)
SCOPE = re.compile(r"^\s*(variable|open|namespace|section|end|universe|local notation|notation|scoped|include|omit|noncomputable section|set_option)\b")
ratio = collections.defaultdict(list)
srclen = collections.defaultdict(list)
missing = 0
packets = []
for m, cs in sorted(by_mod.items()):
    p = REL / "text" / "modules" / f"{m}.jsonl"
    try:
        fh = open(p, encoding="utf-8")
    except FileNotFoundError:
        missing += len(cs)
        continue
    decl_of = {}
    comments = []
    with fh:
        for line in fh:
            if line.startswith('{"after_colon"'):
                o = json.loads(line)
                if "declSig" in o["regions"]:
                    for c in o["consts"]:
                        if c in cs and c not in decl_of:
                            decl_of[c] = o
            elif '"t":"comment"' in line:
                o = json.loads(line)
                comments.append((o["s"], o["e"]))
    src = (REL / "text" / "src" / f"{m}.lean").read_text(encoding="utf-8")
    blank = list(src)
    for a, b in comments:
        for k in range(a, min(b, len(blank))):
            if blank[k] != "\n":
                blank[k] = " "
    src_nc = "".join(blank)
    for c in cs:
        d = decl_of.get(c)
        if d is None:
            missing += 1
            continue
        a, b = d["regions"]["declSig"]
        s_txt = WS.sub(" ", src_nc[a:b]).strip()
        lv = stmt[c][0]
        n_r = clen.get(c)
        if s_txt and n_r:
            ratio[lv].append(round(n_r / len(s_txt), 3))
        sc = concl(s_txt)
        rc = concl(texts_all.get(c, ""))
        if sc and rc:
            cratio[lv].append(round(len(rc) / len(sc), 3))
            srclen[lv].append(len(s_txt))
        if c in want:
            hdr_a = d["regions"]["declId"][0] if "declId" in d["regions"] else d["s"]
            hdr_b = d["regions"].get("value", [b])[0]
            line_start = src.rfind("\n", 0, d["s"]) + 1
            scope = [ln for ln in src[:line_start].split("\n") if SCOPE.match(ln)]
            kw_a = src.rfind("\n", 0, hdr_a) + 1
            packets.append({"c": c, "name": N.user_joined(C["name"][c]), "module": m, "level": lv,
                            "status": stmt[c][1], "uniform": c in uniform, "render": texts.get(c, ""),
                            "source_header": src_nc[kw_a:hdr_b].rstrip(),
                            "scope_lines": scope[-25:]})

out = {"n_stmt_accepted": len(ids), "missing_decl": missing,
       "ratio_by_level": {f"L{k}": pct(v) for k, v in sorted(ratio.items())},
       "ratio_all": pct([x for v in ratio.values() for x in v]),
       "conclusion_ratio_by_level": {f"L{k}": pct(v) for k, v in sorted(cratio.items())},
       "conclusion_ratio_all": pct([x for v in cratio.values() for x in v]),
       "source_len_by_level": {f"L{k}": pct(v) for k, v in sorted(srclen.items())},
       "peak_rss_mb": rss_mb()}
json.dump(out, open(OUT / "source_join.json", "w"), ensure_ascii=False, indent=1)
packets.sort(key=lambda x: (not x["uniform"], x["level"], x["c"]))
with open(OUT / "faithful_packets.jsonl", "w") as fh:
    for p in packets:
        fh.write(json.dumps(p, ensure_ascii=False) + "\n")
with open(OUT / "faithful_packets.md", "w") as fh:
    for i, p in enumerate(packets):
        fh.write(f"\n\n## [{i}] {'U' if p['uniform'] else 'S'} c={p['c']} `{p['name']}` L{p['level']} {p['status']} ({p['module']})\n")
        fh.write("scope lines above:\n```\n" + "\n".join(p["scope_lines"]) + "\n```\n")
        fh.write("source header:\n```lean\n" + p["source_header"][:3000] + "\n```\n")
        fh.write("render:\n```lean\n" + p["render"][:3000] + "\n```\n")
print(json.dumps(out, indent=1)[:3000])
