#!/usr/bin/env python3
"""End-to-end smoke of a running scmd-explore against REAL data: every endpoint of the API contract.

    python3 -I tools/e2e_smoke.py [BASE_URL] [--out results.json]

BASE_URL defaults to http://127.0.0.1:8790. Stdlib only. Exit 0 iff every check passes. Each check prints
`PASS|FAIL  <name>  <ms>  <detail>`; the JSON summary (checks + latencies) goes to --out if given.

Fixtures (v6b release rows, chosen from the gold150 control set):
  mathlib  row 726126  SemigroupIdeal.mem_closure_of_mem  (Mathlib.Algebra.Group.Ideal; view 477415)
  init     row 132849  Function.comp_const               (Init.Core; view 74729)
"""
import json, sys, time, urllib.request, urllib.parse

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = None
if "--out" in sys.argv:
    OUT = sys.argv[sys.argv.index("--out") + 1]
    args = [a for a in args if a != OUT]
B = (args[0] if args else "http://127.0.0.1:8790").rstrip("/")

ML_ROW, ML_C, ML_VIEW = 726126, 1521744, 477415
INIT_ROW = 132849
S43F = "s43f_v1:none/seed1/epoch100"
GOLD = "v6:verify/gold150/verify-auto"

results, lat = [], {}


def call(method, path, body=None, timeout=600):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(B + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"} if data else {})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, code, ctype = r.read(), r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        raw, code, ctype = e.read(), e.code, e.headers.get("Content-Type", "")
    ms = (time.monotonic() - t0) * 1000
    try:
        j = json.loads(raw) if "json" in ctype or raw[:1] in (b"{", b"[") else None
    except ValueError:
        j = None
    return code, j, raw, ms


def check(name, ok, ms, detail=""):
    results.append({"name": name, "ok": bool(ok), "ms": round(ms, 1), "detail": detail})
    lat[name] = round(ms, 1)
    print(f"{'PASS' if ok else 'FAIL'}  {name:<44} {ms:9.1f} ms  {detail}", flush=True)


def get(name, path, pred, detail=lambda j: ""):
    code, j, raw, ms = call("GET", path)
    try:
        ok = code == 200 and j is not None and "error" not in (j if isinstance(j, dict) else {}) and pred(j)
        d = detail(j) if j is not None else raw[:200]
    except Exception as e:  # a shape the predicate did not expect is a failure, not a crash
        ok, d = False, f"{type(e).__name__}: {e}"
    if not ok and j is not None and isinstance(j, dict) and "error" in j:
        d = f"error: {j['error']}"
    check(name, ok, ms, f"[{code}] {d}")
    return j


# --- status / search -------------------------------------------------------------------------------
get("status", "/api/status",
    lambda j: {d["id"] for d in j["datasets"]} >= {"v6b", "b5"} and j["surface"]["headline"] == "open",
    lambda j: f"datasets={[d['id'] for d in j['datasets']]} headline={j['surface']['headline']} "
              f"registers={j['surface'].get('counts')}")
get("search prefix (Nat.add_comm)", "/api/search?q=Nat.add_comm&limit=50",
    lambda j: any(r["name"] == "Nat.add_comm" and r["row"] for r in j["results"]),
    lambda j: f"n={len(j['results'])} server_ms={j.get('ms')}")
get("search substring (mem_closure_of_mem)", "/api/search?q=mem_closure_of_mem&limit=50",
    lambda j: any(r["c"] == ML_C for r in j["results"]),
    lambda j: f"n={len(j['results'])} server_ms={j.get('ms')}")
get("search kind+in_view", "/api/search?q=sum_comm&limit=20&kind=thm&in_view=1",
    lambda j: all(r.get("view") is not None for r in j["results"]) and len(j["results"]) > 0,
    lambda j: f"n={len(j['results'])}")

# --- row / const / view ----------------------------------------------------------------------------
row = get("row mathlib", f"/api/row/{ML_ROW}?ds=v6b",
          lambda j: j["name"] == "SemigroupIdeal.mem_closure_of_mem" and j["statement"]["spans"]
          and j["source"]["decl"] and j["premises"] and j["view"] == ML_VIEW,
          lambda j: f"{j['name']} spans={len(j['statement']['spans'])} premises={len(j['premises'])} "
                    f"refs={len(j['references'])} axioms={j['axioms']}")
ML_GOLD = row["proof"]["text"] if row else ":=\n  SubMulAction.mem_closure_of_mem h₀"
irow = get("row init", f"/api/row/{INIT_ROW}?ds=v6b",
           lambda j: j["module"] == "Init.Core" and j["proof"]["text"].strip().endswith("rfl"),
           lambda j: f"{j['name']} proof={j['proof']['text']!r}")
get("row b5 (v5e release)", "/api/row/0?ds=b5", lambda j: "name" in j, lambda j: f"{j['name']} {j['module']}")
get("const", f"/api/const/{ML_C}", lambda j: j["row"] == ML_ROW and j["statement"]["text"],
    lambda j: f"{j['name']} role={j['role']} view_universe={j.get('view_universe')}")
get("view example", f"/api/view/{ML_VIEW}",
    lambda j: j["row"] == ML_ROW and j["proof"]["text"] and len(j["proof"]["tokens"]) == len(j["proof"]["ids"]),
    lambda j: f"target_tokens={len(j['target']['tokens'])} proof={j['proof']['text']!r:.80}")
get("view by row", f"/api/view?row={INIT_ROW}", lambda j: j["c"] == 307445 and j["target"]["text"],
    lambda j: f"i={j['i']} family={j.get('family_name')}")

# --- sampling --------------------------------------------------------------------------------------
asm = get("assemble", f"/api/assemble?row={ML_ROW}&seed=20261004&epoch=0&arm=pilot40m-v6",
          lambda j: j["slots"] and any(s["role"] == "gold" for s in j["slots"]) and j["base"]["allowed_count"] > 0
          and j["collated"],
          lambda j: f"k_bucket={j['k_bucket']} slots={len(j['slots'])} "
                    f"roles={sorted({s['role'] for s in j['slots']})} allowed={j['base']['allowed_count']} "
                    f"helper_ms={j.get('timing_ms')}")
get("noise", f"/api/noise?row={ML_ROW}&t=0.5&seed=3",
    lambda j: set(j["mask"]) <= {0, 1} and 0 <= j["masked_frac"] <= 1,
    lambda j: f"t={j['t']} len={len(j['mask'])} masked_frac={j['masked_frac']:.3f}")

# --- draws -----------------------------------------------------------------------------------------
get("draws datasets", "/api/draws/datasets", lambda j: any(d["id"] == S43F for d in j["datasets"]),
    lambda j: f"n={len(j['datasets'])}")
tg = get("draws targets (S43f)", f"/api/draws/targets?dataset={urllib.parse.quote(S43F)}&limit=20&sort=accepted",
         lambda j: len(j["targets"]) > 0, lambda j: f"total={j.get('total')} first={j['targets'][0]}")
if tg:
    t = tg["targets"][0]["target"]
    get("draws for a S43f target", f"/api/draws?dataset={urllib.parse.quote(S43F)}&target={urllib.parse.quote(t)}&limit=200",
        lambda j: j["n"] > 0 and "1" in {str(k) for k in j["pass_at"]} and all("verdict" in d for d in j["draws"]),
        lambda j: f"{t}: n={j['n']} accepted={j['accepted']} pass_at={j['pass_at']}")
gt = get("draws targets (v6 gold150)", f"/api/draws/targets?dataset={urllib.parse.quote(GOLD)}&limit=200",
         lambda j: len(j["targets"]) > 0, lambda j: f"total={j.get('total')}")
if gt:
    acc = sum(t.get("accepted", 0) for t in gt["targets"])
    get("draws for a gold150 target", f"/api/draws?dataset={urllib.parse.quote(GOLD)}&target=SemigroupIdeal.mem_closure_of_mem",
        lambda j: j["n"] == 1 and j["accepted"] == 1, lambda j: f"verdict={j['draws'][0]['verdict']}")
    check("gold150 recorded accepted count", acc >= 149, 0, f"accepted {acc}/{len(gt['targets'])} (recorded 149/150)")


# --- live verify -----------------------------------------------------------------------------------
def verify(name, proof, want, row=ML_ROW, mode="kernel", base="eval", extra=lambda j: True):
    code, j, raw, ms = call("POST", "/api/verify", {"row": row, "proof": proof, "mode": mode, "base": base})
    ok = code == 200 and j is not None and want(j.get("verdict", "")) and extra(j)
    par = (j or {}).get("parity") or {}
    tm = (j or {}).get("timings") or {}
    errs = [(e.get("line"), e.get("col"), e.get("text", "")[:60]) for e in (j or {}).get("errors") or []][:2]
    check(name, ok and par.get("agree") is True, ms,
          f"[{code}] verdict={(j or {}).get('verdict')} reason={(j or {}).get('reason')} parity={par.get('python_verdict')}/"
          f"{par.get('agree')} cites_outside={(j or {}).get('cites_outside')} errors={errs} "
          f"timings={{queue:{tm.get('queue_ms')},load:{tm.get('load_ms')},request:{tm.get('request_ms')},total:{tm.get('total_ms')}}}"
          + ("" if j is not None else f" raw={raw[:200]!r}"))
    return j


# a COLD module: the gold text comes from the gold150 draw record (no row GET, which would pre-warm the worker)
code, gj, _, _ = call("GET", f"/api/draws?dataset={urllib.parse.quote(GOLD)}&target=le_div_iff_of_neg")
if gj and gj.get("draws"):
    cold_row = gj.get("row") or 968337
    verify("verify (a0) cold module, first request", gj["draws"][0]["text"], lambda v: v == "accepted", row=968337)
    verify("verify (a0') same row, second edit", gj["draws"][0]["text"] + "\n", lambda v: v == "accepted", row=968337)
verify("verify (a) mathlib gold, first (module load)", ML_GOLD, lambda v: v == "accepted")
verify("verify (a') mathlib gold, second edit", ML_GOLD.replace(":=\n  ", ":= by\n  exact "), lambda v: v == "accepted")
verify("verify (b) broken proof", ":= by\n  exact SubMulAction.mem_closure_of_mem h₁",
       lambda v: v == "rejected", extra=lambda j: any(e.get("line") is not None and e.get("col") is not None
                                                      for e in j.get("errors") or []))
verify("verify (c) cite outside BASE", ":= by\n  have _h := @Nat.succ_le_of_lt\n  exact SubMulAction.mem_closure_of_mem h₀",
       lambda v: v == "refused_citation", extra=lambda j: "Nat.succ_le_of_lt" in " ".join(map(str, j.get("cites_outside") or [])))
verify("verify (d) search tactic exact?", ":= by\n  exact?", lambda v: v.startswith("refused"))
verify("verify (d') sorry", ":= by\n  sorry", lambda v: v.startswith("refused"))
verify("verify syntax mode, init gold", ":=\n  rfl", lambda v: v == "accepted", row=INIT_ROW, mode="syntax")
verify("verify init broken (goals)", ":= by\n  intro h", lambda v: v == "rejected", row=INIT_ROW, mode="syntax")

# --- static ----------------------------------------------------------------------------------------
for p, want in [("/", b"<!doctype html"), ("/static/style.css", b""), ("/static/js/app.js", b"")]:
    code, j, raw, ms = call("GET", p)
    check(f"static {p}", code == 200 and raw.lower().startswith(want) and len(raw) > 100, ms, f"[{code}] {len(raw)}B")

n_ok = sum(r["ok"] for r in results)
print(f"\n{n_ok}/{len(results)} checks passed against {B}")
if OUT:
    json.dump({"base": B, "passed": n_ok, "total": len(results), "checks": results, "at": time.time()},
              open(OUT, "w"), indent=1, ensure_ascii=False)
sys.exit(0 if n_ok == len(results) else 1)
