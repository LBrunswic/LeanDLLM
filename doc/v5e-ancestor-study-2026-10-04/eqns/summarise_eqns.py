"""The eqns measurement's figures, from `eqns.out.gz`: statuses, lemma counts, generation cost.
usage: python3 summarise_eqns.py eqns.out.gz"""
import gzip, json, statistics, sys
L = [json.loads(l) for l in gzip.open(sys.argv[1], "rt") if l.strip()]
gen = [o for o in L if o.get("generated")]
ms_gen = sorted(o["ms"] for o in gen)
q = lambda xs, f: xs[min(len(xs) - 1, int(len(xs) * f))]
out = {
    "n_definitions": len(L),
    "statuses": {s: sum(1 for o in L if o["status"] == s) for s in sorted({o["status"] for o in L})},
    "with_lemmas": sum(1 for o in L if o.get("lemmas")),
    "without_lemmas": [o["def"] for o in L if not o.get("lemmas")],
    "pre_existing_with_lemmas": sum(1 for o in L if not o.get("generated") and o.get("lemmas")),
    "generating_definitions": len(gen),
    "generated_lemmas": sum(o["generated"] for o in gen),
    "ms_all_median": statistics.median(o["ms"] for o in L),
    "ms_generated_quartiles": [q(ms_gen, 0.25), q(ms_gen, 0.5), q(ms_gen, 0.75)],
    "ms_generated_p95": q(ms_gen, 0.95), "ms_max": max(o["ms"] for o in L),
}
print(json.dumps(out, indent=1))
