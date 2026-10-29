# V-acc v4: ACC-01 severity. Over the corrected set of own-bound constants of `instance` commands
# (v3: bound at the declId or the `instance` keyword), classify the authored body and dump a seeded
# sample (seed 20261004) of 20 commands, plus every `where`/`let rec`/mutual candidate, for reading.
import collections, json, random, re

OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
A = [json.loads(l) for l in open(f"{OUT}/v3_authored_candidates.jsonl")]
inst = [a for a in A if a["cmd_kind"] == "instance" and a["pos"] in ("declId", "instance_kw")]
other = [a for a in A if a not in inst]
TRIV = {"inferInstance", "by infer_instance", "⟨⟩", "by exact inferInstance", "‹_›", "by assumption",
        "by inferInstance", "⟨by infer_instance⟩", "by constructor", "inferInstanceAs _", "by exact ⟨⟩"}


def form(v):
    if v is None:
        return "no_value", ""
    s = v.strip()
    if s.startswith(":="):
        b = s[2:].strip()
        if b.startswith("by"):
            return "by", b
        return "term", b
    if s.startswith("where"):
        return "where", s[5:].strip()
    if s.startswith("|"):
        return "equations", s
    return "other", s


forms = collections.Counter()
triv = collections.Counter()
lens = []
lines = []
for a in inst:
    f, b = form(a["value_text"])
    forms[f] += 1
    nb = re.sub(r"\s+", " ", b).strip()
    lens.append(len(nb))
    lines.append(b.count("\n") + 1)
    if nb in TRIV or nb.startswith("inferInstanceAs") or nb.startswith("by infer_instance") and len(nb) < 25:
        triv["instance-plumbing (inferInstance/inferInstanceAs/infer_instance/⟨⟩)"] += 1
    elif len(nb) <= 40:
        triv["short (<=40 chars) other"] += 1
    elif b.count("\n") + 1 >= 3:
        triv[">=3 lines"] += 1
    else:
        triv["41+ chars, 1-2 lines"] += 1
lens.sort(); lines.sort()
q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))]
res = {"n_instance_own": len(inst), "n_is_instance_flag": sum(a["is_instance"] for a in inst),
       "n_other_authored": len(other),
       "other_authored": [(a["row"], a["name"], a["cmd_kind"], a["pos"], a["module"], a["line"]) for a in other],
       "forms": dict(forms), "body_classes": dict(triv),
       "body_len_chars_median_p90_p99_max": [q(lens, .5), q(lens, .9), q(lens, .99), lens[-1]],
       "body_lines_median_p90_p99_max": [q(lines, .5), q(lines, .9), q(lines, .99), lines[-1]],
       "not_is_instance_examples": [(a["row"], a["name"], a["module"], a["line"]) for a in inst if not a["is_instance"]][:45]}
area = collections.Counter(a["module"].split(".")[1] if a["module"].count(".") >= 1 else a["module"] for a in A
                           if not (a["cmd_kind"] == "structure"))
res["authored_not_written_by_area_top"] = area.most_common(12)
json.dump(res, open(f"{OUT}/v4_acc01_bodies.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != "not_is_instance_examples"}, indent=1, ensure_ascii=False))
rng = random.Random(20261004)
pick = rng.sample(inst, 20)
with open(f"{OUT}/v4_acc01_sample.txt", "w") as fh:
    fh.write("# V-acc seeded sample (seed 20261004) of 20 own-bound instance-command rows, text status not_written\n\n")
    for a in pick:
        fh.write(f"## row {a['row']} `{a['name']}` — {a['module']}:{a['line']} ({a['pos']}, is_instance={a['is_instance']})\n\n```lean\n{a['cmd_text']}\n```\n\n")
    fh.write("# every where / let rec / mutual / other authored candidate\n\n")
    for a in other:
        fh.write(f"## row {a['row']} `{a['name']}` — {a['module']}:{a['line']} ({a['cmd_kind']} @ {a['pos']})\n\n```lean\n{a['cmd_text'][:1500]}\n```\n\n")
print("sample written", len(pick))
