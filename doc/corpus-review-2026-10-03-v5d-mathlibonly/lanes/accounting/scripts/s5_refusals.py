"""s5 — build the refusal reading set.

For every refused row: its check, raw status, tags, the FULL err of its check record (re-read from the
module file), its theorem command's source text, its stmt render (status, level, err, text) and its
stored canonical proof. Clusters the err messages of every refused row (first error line, with names
and numbers masked), and writes a seeded sample (seed 20261003) per class to out/samples/refused_<class>.md:
20 per class, or all when a class has fewer; elab_error is split into `elab_error_raw_fails` (the
uncanonicalised row fails too) and `elab_error_raw_ok` (the raw row passes: the rename broke it).
"""
import collections
import json
import random
import re
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
ACC = ("exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst")
rng = random.Random(20261003)

names = {}
with open(REL / "rows.jsonl", "rb") as fh:
    for line in fh:
        r = json.loads(line)
        names[r["const"]] = r["name"]
ref = {}
with open(REL / "text" / "rows.jsonl", "rb") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "refused":
            ref[t["c"]] = t


def cls_of(t):
    if t["check"] == "elab_error":
        return "elab_error_raw_ok" if t["raw"] in ACC else "elab_error_raw_fails"
    return t["check"]


# full err + decl source, per module
by_mod = collections.defaultdict(set)
for c, t in ref.items():
    by_mod[t["module"]].add(c)
info = {}
for m, cs in by_mod.items():
    src = (REL / "text" / "src" / f"{m}.lean").read_bytes().decode("utf-8")
    decl_of = {}
    with open(REL / "text" / "modules" / f"{m}.jsonl", "rb") as fh:
        for line in fh:
            if b'"t":"check"' in line or b'"t":"decl"' in line:
                o = json.loads(line)
                if o["t"] == "check" and o["const"] in cs:
                    info.setdefault(o["const"], {})["err"] = o["err"]
                elif o["t"] == "decl":
                    for c in o["consts"]:
                        if c in cs and o["kind"] in ("Lean.Parser.Command.theorem", "lemma"):
                            decl_of[c] = src[o["s"]:o["e"]]
    for c in cs:
        info.setdefault(c, {})["decl"] = decl_of.get(c)

# stmt renders of refused rows
with open(REL / "text" / "renders.jsonl", "rb") as fh:
    for line in fh:
        i = line.index(b",", 5)
        c = int(line[5:i])
        if c in ref:
            o = json.loads(line)
            if o["form"] == "stmt":
                info[c]["render"] = {"status": o["status"], "level": o["level"], "err": o["err"],
                                     "text": o["text"], "tries": o["tries"]}


def norm(err):
    first = next((l for l in err.splitlines() if l.strip()), "")
    first = re.sub(r"`[^`]*`", "`_`", first)
    first = re.sub(r"\d+", "N", first)
    return first[:140]


clusters = collections.defaultdict(collections.Counter)
by_cls = collections.defaultdict(list)
for c, t in ref.items():
    k = cls_of(t)
    by_cls[k].append(c)
    clusters[k][norm(info[c].get("err") or "")] += 1

summary = {"n_refused": len(ref), "classes": {k: len(v) for k, v in by_cls.items()},
           "err_clusters": {k: v.most_common(25) for k, v in clusters.items()}}
(OUT / "s5_refusals.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))

(OUT / "samples").mkdir(exist_ok=True)
for k, cs in by_cls.items():
    cs = sorted(cs)
    pick = cs if len(cs) <= 20 else sorted(rng.sample(cs, 20))
    with open(OUT / "samples" / f"refused_{k}.md", "w") as fo:
        fo.write(f"# refused, class `{k}`: {len(pick)} of {len(cs)} (seed 20261003)\n\n")
        for c in pick:
            t = ref[c]
            i = info[c]
            rd = i.get("render") or {}
            fo.write(f"## row {t['row']} `{names[c]}` ({t['module']})\n\n")
            fo.write(f"- check `{t['check']}`, raw `{t['raw']}`, tags `{t['tags']}`, stmt `{t.get('stmt')}`\n")
            fo.write(f"- render: status `{rd.get('status')}` level `{rd.get('level')}` tries `{rd.get('tries')}` err `{(rd.get('err') or '')[:300]}`\n")
            fo.write(f"- renamed: `{t.get('renamed')}`\n\n")
            fo.write("err:\n```\n" + (i.get("err") or "")[:1500] + "\n```\n\n")
            fo.write("source declaration:\n```lean\n" + (i.get("decl") or "<none>")[:2500] + "\n```\n\n")
            fo.write("stored statement render:\n```lean\n" + (rd.get("text") or "<none>")[:1200] + "\n```\n\n")
            fo.write("stored canonical proof:\n```lean\n" + (t.get("proof") or "<none>")[:1500] + "\n```\n\n")
print(json.dumps(summary, indent=1, ensure_ascii=False)[:12000])
