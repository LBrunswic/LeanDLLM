"""One streamed pass over the served statements (ok text rows' stmt renders in text/renders.jsonl).

  HA-01  file-local notation printed in a statement: tokens of the module's own `local` notation-like
         declarations (localdecls.json, my lexer) declared BEFORE the theorem (constants.jsonl range),
         matched with my own boundary rules and a longest-match check against the global atom table;
         each hit's covering const-span is resolved (cnames.tsv) as a precision signal.
  HB-01  statements naming an internal auxiliary `._proof_N` / `._simp_N` (text AND span const).
  HB-03  per head constant, spans of kind `notation` (printed) vs `head`/`head_abbrev` (spelled), L0 only.
Writes stmt_scan.json.
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
from lexlean import idfirst, idrest

R = "/data/scmd/scratch/v5d/ml-review/release"
HERE = os.path.dirname(os.path.abspath(__file__))

# 1. ok rows
ok = {}          # c -> (row, module, form)
status = collections.Counter()
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        status[(t["status"], t.get("check") if t["status"] == "refused" else None)] += 1
        if t["status"] == "ok":
            ok[t["c"]] = (t["row"], t["module"], t["stmt"])
print("ok rows", len(ok))

# 2. names (all) and ranges (ok rows only)
cname = {}
with open(f"{HERE}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cname[int(p[0])] = p[1]
start_line = {}
with open(f"{R}/constants.jsonl") as f:
    for i, line in enumerate(f):
        if i in ok:
            c = json.loads(line)
            start_line[i] = c["range"][0] if c.get("range") else None

# 3. local notation decls
LD = json.load(open(f"{HERE}/localdecls.json"))
decls = LD["decls"]
gatoms = set(LD["global_atoms"])
PRINTING = {"notation", "notation3", "infix", "infixl", "infixr", "prefix", "postfix"}


def is_ident_atom(a):
    return a and idfirst(a[0]) and all(idrest(c) for c in a[1:])


def find_atom(text, a, frm=0):
    """positions of atom a in text with token boundaries"""
    out = []
    i = text.find(a, frm)
    while i >= 0:
        ok_ = True
        if is_ident_atom(a):
            if i > 0 and (idrest(text[i - 1]) or text[i - 1] in ".«"):
                ok_ = False
            j = i + len(a)
            if j < len(text) and (idrest(text[j]) or (text[j] == "." and j + 1 < len(text) and idfirst(text[j + 1]))):
                ok_ = False
            for g in longer.get(a, ()):          # a longer token (e.g. `SL(`) wins over the identifier
                if text.startswith(g, i):
                    ok_ = False
                    break
        else:
            # longest match: a longer global atom starting here that extends a
            for g in longer.get(a, ()):
                if text.startswith(g, i):
                    ok_ = False
                    break
        if ok_:
            out.append(i)
        i = text.find(a, i + 1)
    return out


longer = collections.defaultdict(list)
all_local_atoms = {a for v in decls.values() for d in v for a in d["atoms"] if a}
for a in all_local_atoms:
    for g in gatoms | all_local_atoms:
        if g != a and g.startswith(a) and len(g) > len(a):
            longer[a].append(g)

AUX = re.compile(r"\._(proof|simp)_\d+")
WATCH = {}   # head constant name -> label for HB-03
for nm in ["CategoryTheory.CategoryStruct.comp", "CategoryTheory.CategoryStruct.id", "CategoryTheory.Functor",
           "CategoryTheory.MonoidalCategoryStruct.tensorObj", "CategoryTheory.MonoidalCategoryStruct.tensorHom",
           "nhds", "ENNReal", "NNReal", "Cardinal.aleph0", "Polynomial", "MeasureTheory.Measure.AbsolutelyContinuous",
           "Real.pi", "Complex.I"]:
    WATCH[nm] = nm
watch_ids = {i for i, n in cname.items() if n in WATCH}

ha01 = []
hb01 = []
hb03 = collections.defaultdict(lambda: collections.Counter())
hb03_rows = collections.defaultdict(lambda: {"printed": [], "spelled": []})
levels = collections.Counter()
n_stmt = 0
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        c = r["c"]
        if c not in ok or r["form"] != ok[c][2]:
            continue
        row, mod, form = ok[c]
        n_stmt += 1
        text = r.get("text") or ""
        levels[r["level"]] += 1
        spans = r.get("spans") or []
        # HB-01
        am = AUX.findall(text)
        if am:
            auxspans = [(s, e, k, cname.get(cid)) for s, e, k, cid, p in spans
                        if cid is not None and AUX.search(cname.get(cid, "") or "")]
            hb01.append({"row": row, "c": c, "module": mod, "level": r["level"],
                         "n_text": len(AUX.findall(text)), "aux_span_consts": sorted({x[3] for x in auxspans}),
                         "aux_span_kinds": sorted({x[2] for x in auxspans})})
        # HB-03 (L0 only)
        if r["level"] == 0:
            seen = set()
            for s, e, k, cid, p in spans:
                if cid in watch_ids:
                    nm = cname[cid]
                    kk = "printed" if k == "notation" else ("spelled" if k in ("head", "head_abbrev") else k)
                    seen.add((nm, kk))
            for nm, kk in seen:
                hb03[nm][kk] += 1
                if kk in ("printed", "spelled") and len(hb03_rows[nm][kk]) < 4000:
                    hb03_rows[nm][kk].append(row)
        # HA-01
        sl = start_line.get(c)
        for d in decls.get(mod, ()):
            if d["kind"] not in PRINTING or not d["atoms"]:
                continue
            if sl is None or d["line"] >= sl:
                continue
            atoms = [a for a in d["atoms"] if a]
            lead = atoms[0]
            pos = find_atom(text, lead)
            if not pos:
                continue
            # all atoms in order after the lead
            good = []
            for p in pos:
                q = p + len(lead)
                fine = True
                for a in atoms[1:]:
                    js = find_atom(text, a, q)
                    if not js:
                        fine = False
                        break
                    q = js[0] + len(a)
                if fine:
                    good.append(p)
            if not good:
                continue
            p = good[0]
            cov = [(e - s, s, e, k, cid) for s, e, k, cid, pp in spans if cid is not None and s <= p < e]
            cov.sort()
            const_at = cname.get(cov[0][4]) if cov else None
            m_head = re.match(r"[(@]*\s*([^\s()]+)", d["rhs"])
            rhs_head = m_head.group(1) if m_head else ""
            confirmed = bool(const_at) and (
                (const_at == rhs_head or const_at.endswith("." + rhs_head)) or
                (const_at == "OfNat.ofNat" and re.match(r"[(]*\s*\d", d["rhs"]) is not None))
            ha01.append({"row": row, "c": c, "module": mod, "token": lead, "atoms": atoms, "decl_line": d["line"],
                         "kind": d["kind"], "arity": d["arity"], "visible_at_eof": d["visible_at_eof"],
                         "rhs": d["rhs"][:120], "n_occ": len(good), "const_at_token": const_at,
                         "span_kind": cov[0][3] if cov else None, "level": r["level"], "rhs_head": rhs_head, "confirmed": confirmed,
                         "snippet": text[max(0, p - 40):p + 40]})

out = {"n_ok": len(ok), "n_stmt_seen": n_stmt, "levels": dict(levels),
       "text_status": {repr(k): v for k, v in status.items()},
       "ha01_hits": ha01, "hb01_hits": hb01,
       "hb03_counts": {k: dict(v) for k, v in hb03.items()}, "hb03_rows": hb03_rows}
json.dump(out, open(f"{HERE}/stmt_scan.json", "w"), ensure_ascii=False)
rows_ha = {h["row"] for h in ha01}
print("stmt seen", n_stmt, "levels", dict(levels))
print("HA01 hit rows", len(rows_ha), "modules", len({h["module"] for h in ha01}))
conf = [h for h in ha01 if h["confirmed"]]
print("HA01 confirmed rows", len({h["row"] for h in conf}), "modules", len({h["module"] for h in conf}))
print("HB01 rows", len(hb01))
for k, v in hb03.items():
    print("HB03", k, dict(v))
