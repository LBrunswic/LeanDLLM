import pickle, collections, json
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
FULL, FLAGS, FL = P["full"], P["flags"], P["FL"]
B = {k: 1 << i for i, k in enumerate(FL)}
c = collections.Counter((x[1], x[3], bool(x[4])) for x in R["refused"])
ints = sorted({FULL[k] for (k, f) in R["rstat"] if FLAGS[k] & B["is_internal"]})
out = {"refused_by_form_status_errnonempty": {f"{a}|{b}|err={e}": v for (a, b, e), v in sorted(c.items())},
       "internal_with_render": ints}
json.dump(out, open(f"{OUT}/checks4.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
