"""V-renders: one streaming pass over text/renders.jsonl (never indexed whole).

Needs out/consts.pkl (proj.py). Writes out/rscan.pkl and out/rscan_summary.json.
"""
import json, pickle, re, sys, collections

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
ACC = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}

P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
DISP, FLAGS, FL = P["disp"], P["flags"], P["FL"]
INTERNAL = 1 << FL.index("is_internal")
del P

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from proj import idrest, idfirst  # noqa: E402  (my own Lean char classes; proj.main() guarded below)

# served statements: ok text rows -> (c, form)
served = {}
tstatus = collections.Counter()
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        tstatus[t["status"]] += 1
        if t["status"] == "ok":
            served[(t["c"], t["stmt"])] = t["row"]
print("ok rows", len(served), tstatus, file=sys.stderr)

CORE_NOT = {"Eq", "Ne", "Not", "And", "Or", "Iff", "LT.lt", "LE.le", "GT.gt", "GE.ge", "HAdd.hAdd",
            "HSub.hSub", "HMul.hMul", "HDiv.hDiv", "HPow.hPow", "HSMul.hSMul", "HVAdd.hVAdd", "Neg.neg",
            "Inv.inv", "Membership.mem", "HasSubset.Subset", "HasSSubset.SSubset", "Union.union",
            "Inter.inter", "SDiff.sdiff", "Function.comp", "Dvd.dvd", "HMod.hMod", "HAppend.hAppend",
            "Singleton.singleton", "Insert.insert", "EmptyCollection.emptyCollection", "Top.top",
            "Bot.bot", "Max.max", "Min.min", "HasCompl.compl", "Prod", "Exists", "setOf", "Set.image",
            "Set.preimage", "Function.Injective"}
CORE_NOT.discard("Function.Injective")
CORE_NOT.discard("Set.image")
CORE_NOT.discard("Set.preimage")
NAMED = re.compile(r"\((?:[^\s():,«»]+|«[^»]*») := ")
INTERNAL_TXT = re.compile(r"\._proof_\d+|\._simp_\d+")


def strip_head(seg):
    t = seg[1:] if seg.startswith("@") else seg
    esc = False
    for i, ch in enumerate(t):
        if ch == "«":
            esc = True
        elif ch == "»":
            esc = False
        elif not esc and ch == "." and t[i + 1:i + 2] == "{" and i > 0:
            return t[:i], t[i:]
    return t, ""


counts = collections.Counter()
head = collections.Counter()
head_bad, abbrev_ex, bound_bad = [], [], []
slot_tid = {}           # (c, form) -> text id (accepted only)
texts = {}              # text -> id
rstat = {}              # (c, form) -> (level, status)
served_info = {}        # row -> dict
defeq = []              # (c, form, level, text, [(kind, const)])
refused = []
eq_infix = collections.Counter()
n = 0
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        n += 1
        c, form, lvl, st = r["c"], r["form"], r["level"], r["status"]
        text = r["text"] or ""
        counts[(form, lvl, st)] += 1
        rstat[(c, form)] = (lvl, st)
        acc = st in ACC
        for a, b, kind, k, pos in r["spans"]:
            if kind not in ("head", "head_abbrev") or k is None:
                continue
            seg = text[a:b]
            nm, univ = strip_head(seg)
            d = DISP[k]
            if kind == "head":
                ok = nm == d
            else:
                ok = nm != "" and d.endswith("." + nm)
                if len(abbrev_ex) < 30:
                    abbrev_ex.append((c, form, nm, d))
            head[(kind, ok)] += 1
            if not ok and len(head_bad) < 200:
                head_bad.append((c, form, kind, seg, d))
            # boundary: the span must be a whole identifier, not a piece of a longer one
            prev = text[a - 1] if a > 0 else " "
            nxt = text[b] if b < len(text) else " "
            nxt2 = text[b + 1] if b + 1 < len(text) else " "
            bad_prev = idrest(prev) or prev == "."
            bad_next = idrest(nxt) or (nxt == "." and (idfirst(nxt2) or nxt2 == "«"))
            if bad_prev or bad_next:
                head[("boundary_bad", kind)] += 1
                if len(bound_bad) < 100:
                    bound_bad.append((c, form, kind, text[max(0, a - 15):b + 15], seg, d))
        if acc:
            tid = texts.setdefault(text, len(texts))
            slot_tid[(c, form)] = tid
            if form == "stmt" and lvl >= 0:
                eq_infix[(lvl, " = " in text)] += 1
        else:
            refused.append((c, form, lvl, st, (r["err"] or "")[:600], len(text), r.get("tries")))
        if st == "defeq_inst":
            defeq.append((c, form, lvl, text, [(sp[2], sp[3]) for sp in r["spans"] if sp[3] is not None]))
        row = served.get((c, form))
        if row is not None:
            sc = [(sp[2], sp[3]) for sp in r["spans"] if sp[3] is not None]
            f = {
                "level": lvl, "status": st, "len": len(text),
                "univ": ".{" in text,
                "named": bool(NAMED.search(text)),
                "at": "@" in text,
                "scmdb": "_scmdb" in text,
                "internal_span": any(FLAGS[k] & INTERNAL for _, k in sc),
                "internal_txt": bool(INTERNAL_TXT.search(text)),
                "prefixnot": any(kd in ("head", "head_abbrev") and DISP[k] in CORE_NOT for kd, k in sc),
                "long": len(text) > 2000,
                "spans": sc,
            }
            served_info[row] = f
        if n % 50000 == 0:
            print(n, file=sys.stderr)

pickle.dump({"counts": counts, "rstat": rstat, "slot_tid": slot_tid, "texts": list(texts),
             "served_info": served_info, "defeq": defeq, "refused": refused},
            open(f"{OUT}/rscan.pkl", "wb"), protocol=5)
summ = {"n_renders": n, "counts": {"|".join(map(str, k)): v for k, v in sorted(counts.items())},
        "head": {"|".join(map(str, k)): v for k, v in head.items()}, "head_bad": head_bad[:50],
        "abbrev_examples": abbrev_ex, "boundary_bad": bound_bad[:60],
        "eq_infix_stmt_accepted": {f"L{k[0]}|{k[1]}": v for k, v in sorted(eq_infix.items())},
        "n_served_found": len(served_info), "n_served": len(served), "n_refused": len(refused),
        "n_defeq": len(defeq), "n_distinct_texts": len(texts)}
json.dump(summ, open(f"{OUT}/rscan_summary.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: summ[k] for k in ("n_renders", "head", "n_served_found", "n_refused", "n_defeq")}),
      file=sys.stderr)
