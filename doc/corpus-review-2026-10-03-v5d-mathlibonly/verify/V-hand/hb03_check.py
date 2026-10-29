"""HB-03: does a scoped notation print in a statement exactly when its namespace is active in the module's
END-OF-FILE scope? For each module, from its source (my lexer, my scope tracker): the namespaces active at
EOF = names opened by an `open` (not `open … in`) whose enclosing scopes never close, plus every prefix of a
`namespace` that is still open at EOF. Then cross-tabulate, over L0 served statements, `≫` printed (span kind
`notation` on CategoryStruct.comp) vs spelled (span kind head) against `CategoryTheory` active at EOF; same for
`𝓝`/nhds (scoped Topology), `ℝ≥0∞`/ENNReal (scoped ENNReal), `π`/Real.pi (scoped Real).
Also records where the theorem itself sits (its own namespace / opens at its line), to show the declaration's
context does not decide."""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
from lexlean import strip_comments

R = "/data/scmd/scratch/v5d/ml-review/release"
H = os.path.dirname(os.path.abspath(__file__))
OPEN_SEC = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:(?:public|private|noncomputable|protected)\s+)*section\b")
OPEN_NS = re.compile(r"^namespace\s+(\S+)")
OPEN_MUT = re.compile(r"^mutual\b")
END = re.compile(r"^end\b")
OPEN = re.compile(r"^open\s+(.*)$")


def scopes(mod):
    s = strip_comments(open(f"{R}/text/src/{mod}.lean").read())
    lines = s.split("\n")
    # a stack of frames; each frame: kind, names activated in it (by `open` or by being a namespace)
    stack = [{"kind": "root", "act": set(), "ns": ""}]
    at_line = []          # per line: (current namespace, union of active names) BEFORE processing the line
    i = 0
    while i < len(lines):
        ln = lines[i]
        cur_ns = stack[-1]["ns"]
        act = set().union(*[f["act"] for f in stack])
        at_line.append((cur_ns, act))
        m = OPEN_SEC.match(ln)
        mn = OPEN_NS.match(ln)
        mo = OPEN.match(ln)
        if m:
            rest = ln[m.end():].split()
            k = len(rest[0].split(".")) if rest else 1
            for _ in range(k):
                stack.append({"kind": "section", "act": set(), "ns": cur_ns})
        elif mn:
            comps = mn.group(1).split(".")
            ns = cur_ns
            for c in comps:
                ns = (ns + "." + c) if ns else c
                stack.append({"kind": "namespace", "act": {ns}, "ns": ns})
        elif OPEN_MUT.match(ln):
            stack.append({"kind": "mutual", "act": set(), "ns": cur_ns})
        elif END.match(ln):
            rest = ln.split()[1:]
            k = len(rest[0].split(".")) if rest else 1
            for _ in range(k):
                if len(stack) > 1:
                    stack.pop()
        elif mo:
            # gather continuation lines (indented)
            body = mo.group(1)
            j = i + 1
            while j < len(lines) and lines[j].startswith((" ", "\t")) and lines[j].strip():
                body += " " + lines[j].strip()
                j += 1
            if re.search(r"\bin\s*$", body) or re.search(r"\bin\b", body):
                pass                      # `open … in` : one command only
            else:
                body = re.sub(r"\([^)]*\)", " ", body)          # open X (a b)
                body = re.sub(r"\b(hiding|renaming)\b.*", " ", body)
                for tok in body.split():
                    if tok in ("scoped",):
                        continue
                    tok = tok.replace("_root_.", "")
                    names = {tok}
                    if cur_ns:                                   # relative resolution
                        parts = cur_ns.split(".")
                        for q in range(len(parts), 0, -1):
                            names.add(".".join(parts[:q]) + "." + tok)
                    stack[-1]["act"] |= names
        i += 1
    eof = set().union(*[f["act"] for f in stack])
    return eof, at_line


cname = {}
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cname[int(p[0])] = p[1]
TRACK = {"CategoryTheory.CategoryStruct.comp": "CategoryTheory", "nhds": "Topology",
         "ENNReal": "ENNReal", "Real.pi": "Real", "NNReal": "NNReal"}
track_ids = {i: n for i, n in cname.items() if n in TRACK}
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["status"] == "ok":
            ok[t["c"]] = (t["row"], t["module"], t["stmt"])
start_line = {}
with open(f"{R}/constants.jsonl") as f:
    for i, line in enumerate(f):
        if i in ok:
            start_line[i] = json.loads(line)["range"][0]
tab = {n: collections.Counter() for n in TRACK}
decl_tab = {n: collections.Counter() for n in TRACK}
examples = {n: collections.defaultdict(list) for n in TRACK}
todo = collections.defaultdict(list)
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        c = r["c"]
        if c not in ok or r["form"] != ok[c][2] or r["level"] != 0:
            continue
        row, mod, form = ok[c]
        kinds = collections.defaultdict(set)
        for s_, e, k, cid, p in r.get("spans") or []:
            if cid in track_ids:
                kinds[track_ids[cid]].add("printed" if k == "notation" else ("spelled" if k in ("head", "head_abbrev") else k))
        if kinds:
            todo[mod].append((row, start_line[c] - 1, {k: sorted(v) for k, v in kinds.items()}))
for mod, items in todo.items():
    eof, at_line = scopes(mod)
    for row, sl, kinds in items:
        here_ns, here_act = at_line[sl] if sl < len(at_line) else ("", set())
        for nm, ks in kinds.items():
            ks = set(ks)
            nsname = TRACK[nm]
            st = "both" if ks >= {"printed", "spelled"} else ("printed" if "printed" in ks else ("spelled" if "spelled" in ks else "other"))
            a_eof = nsname in eof
            a_here = nsname in here_act
            tab[nm][(st, "eof_active" if a_eof else "eof_inactive")] += 1
            decl_tab[nm][(st, "decl_active" if a_here else "decl_inactive")] += 1
            key = (st, a_eof, a_here)
            if len(examples[nm][key]) < 8:
                examples[nm][key].append(row)
out = {nm: {"eof": {f"{a}|{b}": v for (a, b), v in tab[nm].items()},
            "decl": {f"{a}|{b}": v for (a, b), v in decl_tab[nm].items()},
            "examples": {repr(k): v for k, v in examples[nm].items()}} for nm in TRACK}
json.dump(out, open(f"{H}/hb03_check.json", "w"), indent=1)
for nm in TRACK:
    print(nm)
    print("   vs EOF scope :", dict(sorted(tab[nm].items())))
    print("   vs decl scope:", dict(sorted(decl_tab[nm].items())))
    print("   examples:", {repr(k): v[:4] for k, v in examples[nm].items()})
