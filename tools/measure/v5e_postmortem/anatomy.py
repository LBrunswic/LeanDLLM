"""[S43f] post-mortem: why the v5e pilot scores what it scores (step 2 of 2; REPORT-ONLY).

Nothing gated reads this file or its output; it moves no `[m]` figure and emits no stage report.

Inputs (read-only):
  /data/scmd/data/s43f_v1/draws/<arm>/seed<s>/epoch<e>/draws.jsonl   (one record per draw)
  /data/scmd/data/s43f_v1/verdicts/<arm>/seed<s>/epoch<e>.jsonl      (one record per distinct (target, proof_sha))
  /data/scmd/data/s43f_v1/score/{SUMMARY.json,per_target.jsonl}      (floor flag; validation of the join)
  /data/scmd/data/s43f_v1/heldout/*.json                              (held-out loss curves)
  /data/scmd/data/s43f_v1/controls/<arm>/gold.verdicts.jsonl          (gold positive control)
  /data/scmd/data/s43f_v1/postmortem/gold_<arm>.jsonl                 (gold_info.py: gold token anatomy per arm)
  cst2k tokenizer /home/maxbrain/LeanDLLM-v5e-view/scmd/tok/artifacts/cst2k (to render decode-error token ids)

Output: /data/scmd/data/s43f_v1/postmortem/anatomy.json

Run (CPU only), from /home/maxbrain/LeanDLLM-v5e-train:
  PYTHONPATH=. PYTHONNOUSERSITE=1 nice -n 19 taskset -c 16-31 \
     ~/miniconda3/envs/scmd/bin/python /data/scmd/data/s43f_v1/postmortem/anatomy.py

Join rule = scmd.eval.v5e_score.join: a draw with a decode error is `decode_error`; otherwise its
verdict is looked up by (target, proof_sha) in the run's own verdict file (missing -> unverified).
pass@k = Codex unbiased estimator 1 - C(n-c,k)/C(n,k), as v5e_score.pass_at_k.
"""
from __future__ import annotations

import json
import math
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path("/data/scmd/data/s43f_v1")
OUT = ROOT / "postmortem"
TOK_DIR = "/home/maxbrain/LeanDLLM-v5e-view/scmd/tok/artifacts/cst2k"
ARMS = ("none", "lean_core", "top100")
SEEDS = (1, 2)
EPOCHS = (16, 50, 100)
RUNS = [(a, s, e) for a in ARMS for s in SEEDS for e in EPOCHS]

# ── the rejection-reason regex table (first line of the verifier's `reason`; first match wins) ──
TACTIC_WORDS = ("rw|rwa|apply|exact|simp|simpa|simp_all|simp_rw|refine|refine'|intro|intros|constructor|ext|"
                "obtain|rcases|cases|induction|subst|classical|only|convert!?|convert|change|grind|aesop|omega|"
                "decide|norm_num|linarith|nlinarith|positivity|ring|field_simp|use|exists|have|show|calc|"
                "unfold|dsimp|by_cases|by_contra|congr|gcongr|trivial|tauto|exact_mod_cast|norm_cast|push_cast|"
                "specialize|rintro|filter_upwards|apply_fun|split|left|right|exfalso|contradiction|assumption|"
                "nth_rewrite|nth_rw|rewrite|erw|symm|trans|infer_instance|at|using|with|fun_prop|continuity|"
                "measurability|bound|abel|group|lift|set|let|suffices|generalize|clear|revert|replace|choose|"
                "peel|wlog|interval_cases|fin_cases|push_neg|contrapose!?|absurd|mono|exacts|iterate|repeat|first|"
                "try|all_goals|any_goals|on_goal|case|next|rename_i|nofun|nomatch|funext|apply_rules|refold_let|"
                "conv|arg|enter|lhs|rhs|ring_nf|simp_arith|norm_num1|positivity|zify|qify|push_cast|module|"
                "linear_combination|nlinarith|polyrith|decreasing_tactic|aesop_cat|cat_disch|by|fun|from")
REASON_TABLE = [
    # (class, group, regex)
    ("truncated_proof", "syntax", r"unexpected token '#eval'|unexpected end of input"),
    ("unknown_tactic", "syntax", r"^elab_error: unknown tactic"),
    ("parse_other", "syntax", r"^elab_error: (?:unexpected |expected )|^elab_error: missing exponent digits|"
                              r"^elab_error: Unexpected syntax"),
    ("tactic_keyword_as_term", "syntax_misplaced", r"^elab_error: Unknown identifier `(?:" + TACTIC_WORDS + r")`"),
    ("unknown_local", "name", r"^elab_error: Unknown identifier `(?:h|x|y|z|a|b|c|n|m|i|j|k|f|g|s|t|p|q|"
                              r"α|β|γ|ι|ε|δ)[₀-₉0-9]*'*`"),
    ("unknown_constant_or_field", "name", r"^elab_error: (?:Unknown identifier|Unknown constant|unknown identifier|"
                                          r"unknown constant)|^elab_error: Invalid field |^elab_error: Invalid dotted "
                                          r"identifier|is not a field of structure|^elab_error: Invalid field notation|"
                                          r"^elab_error: Invalid argument name|^elab_error: Ambiguous term|"
                                          r"^elab_error: overloaded"),
    ("type_mismatch", "elaboration", r"type mismatch|Type mismatch|^elab_error: Function expected|"
                                     r"^elab_error: type expected|numerals are data|'calc' expression has type|"
                                     r"mod_cast has type|^elab_error: Invalid projection|invalid 'calc' step"),
    ("underdetermined", "elaboration", r"requires either an expected type|don't know how to synthesize|"
                                       r"could not be determined|expected type has not been provided|"
                                       r"cannot be used where a function is expected|Failed to infer type of binder|"
                                       r"expected type is not available|^elab_error: Invalid .* notation: The expected type"),
    ("instance", "elaboration", r"failed to synthesize|typeclass instance problem is stuck|"
                                r"type class instance expected|could not synthesize default value"),
    ("structure_or_pattern", "elaboration", r"Fields missing|Insufficient number of fields|Invalid pattern|"
                                            r"named pattern|Invalid alternative name|Too many variable names|"
                                            r"invalid binder name|Duplicate alternative|Alternative .* has not been "
                                            r"provided|Missing cases|Nested action|invalid occurrence of .* notation|"
                                            r"Invalid argument: Variable|Argument .* was already set|Unexpected term|"
                                            r"invalid \{\.\.\.\} notation|Expected a function, but found the named"),
    ("unsolved_goals", "proof_search", r"^elab_error: unsolved goals"),
    ("tactic_failed", "proof_search", r"^elab_error: Tactic .* failed|made no progress|^elab_error: \S+ failed|"
                                      r"No applicable extensionality|Failed to rewrite|linarith failed|"
                                      r"was unable to prove|did not make progress|No goals to be solved|"
                                      r"This extensionality tactic|Invalid rewrite argument|Invalid simp theorem|"
                                      r"Invalid target|failed to elaborate eliminator|Insufficient number of targets|"
                                      r"Expected resulting type of eliminator|fail to show termination|"
                                      r"failed to prove|Invalid configuration option|Variable .* cannot be generalized"),
    ("timeout", "resource", r"deterministic\) timeout|maximum recursion depth|heartbeats"),
]
_RT = [(c, g, re.compile(rx)) for c, g, rx in REASON_TABLE]
GROUP_OF = {c: g for c, g, _ in REASON_TABLE}
GROUP_OF.update({"other_elab": "other", "refused_text": "refused", "refused_axiom": "refused",
                 "unverified": "unverified", "accepted": "accepted", "decode_error": "decode_error"})


def reason_class(verdict: str, reason: str) -> str:
    if verdict == "accepted":
        return "accepted"
    if verdict in ("refused_text", "refused_axiom", "unverified"):
        return verdict
    first = (reason or "").split("\n", 1)[0]
    for c, _g, rx in _RT:
        if rx.search(first):
            return c
    return "other_elab"


# ── decode errors ──
DE_HOLE = re.compile(r"id (\d+) at (\d+) fills a hole but is not a name")
DE_SHORT = re.compile(r"template (\d+) is short of a filler at the end")
DE_SPECIAL = re.compile(r"special id (\d+) at (\d+) inside a text")


def decode_subcause(msg: str):
    m = DE_HOLE.search(msg)
    if m:
        return "hole_filled_by_non_name", int(m.group(1)), int(m.group(2))
    m = DE_SHORT.search(msg)
    if m:
        return "template_short_of_filler_at_end", int(m.group(1)), None
    m = DE_SPECIAL.search(msg)
    if m:
        return "special_inside_text", int(m.group(1)), int(m.group(2))
    if "PointerError" in msg:
        return "pointer_error", None, None
    return "other:" + msg.split(":")[0], None, None


# ── accepted-proof style ──
AUTOMATION = {"simp", "simp_all", "simpa", "aesop", "omega", "decide", "rfl", "norm_num", "ring", "ring_nf",
              "linarith", "nlinarith", "positivity", "tauto", "trivial", "grind", "field_simp", "assumption",
              "exact_mod_cast", "norm_cast", "push_cast", "continuity", "measurability", "fun_prop",
              "infer_instance", "inferInstance", "gcongr", "bound", "abel", "group", "noncomm_ring",
              "contradiction", "simp_arith", "dsimp", "exact?", "simp?", "ac_rfl", "cc", "itauto", "polyrith",
              "mono", "aesop_cat", "cat_disch", "module", "linear_combination", "decide!", "simpa?", "rfl'",
              "exact_decide", "norm_num1", "subsingleton", "tfae_finish", "compute_degree", "nofun", "nomatch"}


def split_tactics(body: str) -> list[str]:
    """Top-level tactics of a `by` block: split at newlines, `;` and `<;>` at bracket depth 0."""
    out, cur, depth, i = [], [], 0, 0
    while i < len(body):
        ch = body[i]
        if ch in "([{⟨":
            depth += 1
        elif ch in ")]}⟩":
            depth = max(0, depth - 1)
        if depth == 0 and (ch == "\n" or ch == ";"):
            if body.startswith("<;>", i - 1) or body.startswith("<;>", i - 2):
                pass
            out.append("".join(cur))
            cur = []
            i += 1
            continue
        if depth == 0 and body.startswith("<;>", i):
            out.append("".join(cur))
            cur = []
            i += 3
            continue
        cur.append(ch)
        i += 1
    out.append("".join(cur))
    return [t.strip().lstrip("·").strip() for t in out if t.strip().lstrip("·").strip()]


def proof_style(text: str) -> dict:
    t = text.strip()
    if t.startswith(":="):
        body = t[2:].strip()
        if body.startswith("by") and (len(body) == 2 or not (body[2].isalnum() or body[2] in "_'")):
            tacs = split_tactics(body[2:])
            heads = [re.split(r"[\s\[(]", x, maxsplit=1)[0] for x in tacs]
            return {"style": "tactic", "n_tactics": len(tacs), "heads": heads,
                    "all_automation": bool(heads) and all(h in AUTOMATION for h in heads)}
        return {"style": "term", "n_tactics": 0, "heads": [], "all_automation": False}
    return {"style": "other", "n_tactics": 0, "heads": [], "all_automation": False}


def accepted_category(st: dict, n_ptr: int) -> str:
    if st["style"] != "tactic":
        return f"{st['style']}_{'ptr' if n_ptr else 'noptr'}"
    if st["n_tactics"] <= 2 and st["all_automation"]:
        return f"tactic_automation_le2_{'ptr' if n_ptr else 'noptr'}"
    if st["n_tactics"] <= 2:
        return f"tactic_other_le2_{'ptr' if n_ptr else 'noptr'}"
    return f"tactic_ge3_{'ptr' if n_ptr else 'noptr'}"


def words(text: str) -> int:
    return len(text.split())


def pass_at_k(n: int, c: int, k: int) -> float:
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def qbin(x, edges):
    """Label of the bin x falls in; edges are inclusive upper bounds."""
    lo = edges[0][0]
    for a, b in edges:
        if a <= x <= b:
            return f"{a}-{b}" if b < 10**8 else f"{a}+"
    return "?"


LEN_BINS = [(1, 8), (9, 16), (17, 32), (33, 64), (65, 128), (129, 10**9)]
WORD_BINS = [(1, 2), (3, 4), (5, 7), (8, 11), (12, 19), (20, 34), (35, 59), (60, 10**9)]
PTR_BINS = [(0, 0), (1, 1), (2, 3), (4, 7), (8, 10**9)]


# ── one run ──
def load_floor() -> set[str]:
    out = set()
    for l in open(ROOT / "score/per_target.jsonl"):
        r = json.loads(l)
        if r["floor"]:
            out.add(r["target"])
    return out


LEN_BINS2 = [(1, 8), (9, 16), (17, 32), (33, 64), (65, 128), (129, 255), (256, 511), (512, 512)]


def process_run(run):
    arm, seed, ep = run
    floor = load_floor()
    gcore = {}
    gptr = {}
    for l in open(OUT / f"gold_{arm}.jsonl"):
        g = json.loads(l)
        gcore[g["target"]] = g["n_core"] > 0
        gptr[g["target"]] = g["n_ptr"]
    xt = defaultdict(Counter)   # extra tables, complement only
    ver: dict[tuple[str, str], tuple[str, str]] = {}
    vstat = Counter()
    for l in open(ROOT / f"verdicts/{arm}/seed{seed}/epoch{ep}.jsonl"):
        r = json.loads(l)
        cls = reason_class(r["verdict"], r.get("reason") or "")
        ver[(r["target"], r["proof_sha"])] = (r["verdict"], cls)
        vstat[(r["verdict"], r.get("status"))] += 1
    pops = {"complement": defaultdict(Counter), "floor": defaultdict(Counter)}
    distinct = {"complement": {}, "floor": {}}
    per_target: dict[str, list] = {}       # target -> [n, c, n_dec, n_ptr, n_core, n_real, n_draws_with_ptr, n_draws_with_core]
    de_detail = {"complement": defaultdict(Counter), "floor": defaultdict(Counter)}
    accepted = {}                           # (target, sha) -> [count, text, n_ptr, n_core]
    texts_per_target = defaultdict(set)
    for l in open(ROOT / f"draws/{arm}/seed{seed}/epoch{ep}/draws.jsonl"):
        d = json.loads(l)
        t = d["target"]
        pop = "floor" if t in floor else "complement"
        F = pops[pop]["draws"]
        F["draws"] += 1
        pt = per_target.setdefault(t, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        pt[0] += 1
        pt[3] += d["n_ptr"]
        pt[4] += d["n_core"]
        pt[5] += d["n_real"]
        pt[6] += d["n_ptr"] > 0
        pt[7] += d["n_core"] > 0
        lb = qbin(d["n_real"], LEN_BINS) if d["n_real"] > 0 else "0"
        DD = de_detail[pop]
        DD["by_len_draws"][lb] += 1
        if d.get("decode_error") is not None or d.get("text") is None:
            oc = "decode_error"
        else:
            v0 = ver.get((t, d["proof_sha"]), ("unverified", ""))[0]
            oc = "accepted" if v0 == "accepted" else ("rejected" if v0 != "unverified" else "unverified")
        if pop == "complement":
            lb2 = qbin(d["n_real"], LEN_BINS2) if d["n_real"] > 0 else "0"
            xt["len2_by_outcome"][f"{lb2}|{oc}"] += 1
            xt["core_by_outcome"][f"gold_core={gcore[t]}|draw_core={d['n_core'] > 0}|{oc}"] += 1
            xt["ptr_vs_gold"][f"{'lt' if d['n_ptr'] < gptr[t] else 'eq' if d['n_ptr'] == gptr[t] else 'gt'}|{oc}"] += 1
            xt["sum"]["n_ptr"] += d["n_ptr"]; xt["sum"]["n_core"] += d["n_core"]; xt["sum"]["n_real"] += d["n_real"]
            xt["sum"]["draws"] += 1
            if oc == "accepted":
                xt["sum"]["acc_n_real"] += d["n_real"]; xt["sum"]["acc_n_ptr"] += d["n_ptr"]; xt["sum"]["acc"] += 1
        if d["n_core"] == 0:
            pt[8] += 1
            pt[9] += oc == "accepted"
        if oc == "decode_error":
            F["decode_error"] += 1
            pt[2] += 1
            sub, x, j = decode_subcause(d.get("decode_error") or "")
            F["decode_error:" + sub] += 1
            DD["by_len_errors"][lb] += 1
            if sub == "hole_filled_by_non_name":
                DD["filler_id"][x] += 1
                if d["n_real"]:
                    DD["rel_pos_decile"][min(9, int(10 * j / max(1, d["n_real"])))] += 1
            elif sub == "template_short_of_filler_at_end":
                DD["short_template_id"][x] += 1
            continue
        F["decodable"] += 1
        key = (t, d["proof_sha"])
        texts_per_target[t].add(d["proof_sha"])
        v, cls = ver.get(key, ("unverified", "unverified"))
        if key not in distinct[pop]:
            distinct[pop][key] = cls
        F["class:" + cls] += 1
        if v == "accepted":
            F["accepted"] += 1
            pt[1] += 1
            a = accepted.setdefault(key, [0, d["text"], d["n_ptr"], d["n_core"]])
            a[0] += 1
        elif v == "unverified":
            F["unverified"] += 1
        else:
            F["rejected"] += 1
    out_f = {}
    for pop in pops:
        F = dict(pops[pop]["draws"])
        dc = Counter(distinct[pop].values())
        F["distinct_texts"] = len(distinct[pop])
        F["distinct_by_class"] = dict(dc)
        out_f[pop] = F
    de = {pop: {k: {str(kk): vv for kk, vv in v.items()} for k, v in DD.items()} for pop, DD in de_detail.items()}
    acc = [[k[0], k[1], v[0], v[1], v[2], v[3]] for k, v in accepted.items()]
    ntex = {t: len(s) for t, s in texts_per_target.items()}
    return run, {"funnel": out_f, "per_target": per_target, "decode_detail": de, "accepted": acc,
                 "verdict_status": {f"{a}|{b}": c for (a, b), c in vstat.items()}, "n_distinct_per_target": ntex,
                 "extra": {k: dict(v) for k, v in xt.items()}}


# ── assembly ──
def frac(a, b):
    return round(a / b, 6) if b else None


def summarize_funnel(F: dict) -> dict:
    n = F.get("draws", 0)
    out = {"draws": n, "decode_error": F.get("decode_error", 0), "decode_error_frac": frac(F.get("decode_error", 0), n),
           "decode_error_by_subcause": {k.split(":", 1)[1]: v for k, v in F.items() if k.startswith("decode_error:")},
           "decodable": F.get("decodable", 0), "distinct_texts": F.get("distinct_texts", 0),
           "draws_per_distinct_text": frac(F.get("decodable", 0), F.get("distinct_texts", 0)),
           "rejected": F.get("rejected", 0), "rejected_frac_of_draws": frac(F.get("rejected", 0), n),
           "accepted": F.get("accepted", 0), "accepted_frac_of_draws": frac(F.get("accepted", 0), n),
           "unverified": F.get("unverified", 0)}
    cls = {k.split(":", 1)[1]: v for k, v in F.items() if k.startswith("class:")}
    out["draws_by_class"] = dict(sorted(cls.items(), key=lambda kv: -kv[1]))
    out["draws_by_class_frac_of_draws"] = {k: frac(v, n) for k, v in out["draws_by_class"].items()}
    grp = Counter()
    for k, v in cls.items():
        grp[GROUP_OF.get(k, "other")] += v
    grp["decode_error"] = F.get("decode_error", 0)
    out["draws_by_group_frac_of_draws"] = {k: frac(v, n) for k, v in sorted(grp.items(), key=lambda kv: -kv[1])}
    rej = sum(v for k, v in cls.items() if k not in ("accepted", "unverified"))
    out["rejected_by_group_frac_of_rejected"] = {k: frac(v, rej) for k, v in sorted(grp.items(), key=lambda kv: -kv[1])
                                                 if k not in ("accepted", "unverified", "decode_error")}
    dbc = F.get("distinct_by_class", {})
    out["distinct_by_class"] = dict(sorted(dbc.items(), key=lambda kv: -kv[1]))
    syn = cls.get("truncated_proof", 0) + cls.get("unknown_tactic", 0) + cls.get("parse_other", 0)
    out["syntax_error_rate_x064_def"] = frac(F.get("decode_error", 0) + syn, n)
    return out


def main():
    t0 = time.time()
    floor = load_floor()
    summary = json.load(open(ROOT / "score/SUMMARY.json"))
    meas = {m["key"]: m["measured"] for m in summary["measurements"]}
    gold = {a: {json.loads(l)["target"]: json.loads(l) for l in open(OUT / f"gold_{a}.jsonl")} for a in ARMS}
    gold_ok = {}
    for l in open(ROOT / "controls/none/gold.verdicts.jsonl"):
        r = json.loads(l)
        gold_ok[r["target"]] = r["verdict"] == "accepted"
    targets = sorted(gold["none"])
    comp = [t for t in targets if t not in floor]
    assert len(comp) == 881 and len(floor) == 119, (len(comp), len(floor))

    with Pool(9) as pool:
        res = dict(pool.map(process_run, RUNS))
    print("runs processed", round(time.time() - t0, 1), file=sys.stderr)

    def rk(a, s, e):
        return f"{a}.seed{s}.e{e}"

    # ── validation against score/per_target.jsonl and SUMMARY ──
    ref = {json.loads(l)["target"]: json.loads(l) for l in open(ROOT / "score/per_target.jsonl")}
    mism = 0
    for (a, s, e), R in res.items():
        for t, pt in R["per_target"].items():
            if ref[t][f"{a}.seed{s}.e{e}"] != [pt[0], pt[1]]:
                mism += 1
    p32 = {}
    for a in ARMS:
        for s in SEEDS:
            pt = res[(a, s, 100)]["per_target"]
            p32[f"{a}.seed{s}"] = round(statistics.fmean(pass_at_k(pt[t][0], pt[t][1], 32) for t in comp), 6)
    validation = {"per_target_nc_mismatches_vs_score_per_target": mism,
                  "pass32_complement_recomputed": p32,
                  "pass32_complement_SUMMARY": {f"{a}.seed{s}": meas[f"eval.pass32_v5e_complement.{a}.seed{s}"]
                                                for a in ARMS for s in SEEDS}}
    tot = Counter()
    for a in ARMS:
        for s in SEEDS:
            for pop in ("complement", "floor"):
                F = res[(a, s, 100)]["funnel"][pop]
                tot["accepted"] += F.get("accepted", 0)
                tot["decode_error"] += F.get("decode_error", 0)
                tot["rejected"] += F.get("rejected", 0)
                tot["unverified"] += F.get("unverified", 0)
    validation["headline_candidate_counts_recomputed_epoch100_all1000"] = dict(tot)
    validation["refused_text_or_axiom_anywhere"] = sum(
        v for R in res.values() for k, v in R["verdict_status"].items() if k.split("|")[0].startswith("refused"))

    # ── 1. funnels ──
    funnel = {pop: {rk(a, s, e): summarize_funnel(res[(a, s, e)]["funnel"][pop]) for (a, s, e) in RUNS}
              for pop in ("complement", "floor")}

    # ── 2. decode errors ──
    tok_info = {}
    try:
        from scmd.tok.cst.tokenizer import Cst2k
        tok = Cst2k.load(TOK_DIR)
        A = tok.alphabet

        def render_key(k: str) -> str:
            kind, body = k[0], k[1:]
            if kind == "s":
                return body
            if kind == "l":
                return f"<newline+indent{body}>"
            if kind == "x":
                return f"<local{body}>"
            if k == "_":
                return "<space>"
            return f"<{k}>"

        def render_id(i: int) -> dict:
            i = int(i)
            if i < A.n_special:
                return {"id": i, "kind": "special", "text": f"<special{i}>"}
            v = tok.token_view[i]
            parts = ["□" if c == "P" else render_key(A.key_of_char[c]) for c in v]
            if i < len(A):
                k = A.keys[i]
                kind = {"s": "symbol", "l": "layout", "x": "local", "t": "t-key", "n": "n-key", "g": "g-key"}.get(k[0], k)
            else:
                kind = "merged_template" if "P" in v else "merged_no_hole"
            return {"id": i, "kind": kind, "text": "".join(parts)}
        tok_info = {"tokenizer_id": tok.tokenizer_id, "V": len(tok.token_view), "n_alphabet": len(A),
                    "n_templates_with_hole": sum(1 for v in tok.token_view if "P" in v)}
    except Exception as ex:  # noqa: BLE001
        render_id = lambda i: {"id": int(i), "kind": "?", "text": "?"}  # noqa: E731
        tok_info = {"error": repr(ex)}

    dec = {"mechanism": (
        "cst2k decode (scmd/tok/cst/decode.py ids_to_symbols, called via scmd/data/view/decode2.decode_proof "
        "from scmd/train/v5e.py V5eSource.decode, from scmd/eval/v5e_draw.py draw_target). 540 of the 2,560 "
        "token ids are fitted TEMPLATES whose merge view holds one or more holes 'P'; each hole takes the NEXT id "
        "as its filler, and a filler must be a name: a pointer (id >= V_out), a core token (V..V_out), <self>, "
        "or a LOCAL alphabet key. (a) hole_filled_by_non_name: the id after a template is an ordinary token "
        "(symbol, layout, or another merged token). (b) template_short_of_filler_at_end: a template is the "
        "last id before <eos>. (c) special_inside_text: a special id (pad/mask/etc. other than the stop) "
        "inside the proof. decode2 can also raise PointerError (pointer to an empty slot / core id the arm "
        "lacks / index ids); it never occurs in these draws. A decode error is a FAILURE in scoring and is "
        "never sent to Lean (v5e_draw docstring; v5e_score.join)."),
        "tokenizer": tok_info}
    rate = {}
    for (a, s, e) in RUNS:
        for pop in ("complement", "floor"):
            F = res[(a, s, e)]["funnel"][pop]
            rate.setdefault(pop, {})[rk(a, s, e)] = {
                "decode_error_frac": frac(F.get("decode_error", 0), F.get("draws", 0)),
                **{k.split(":", 1)[1] + "_frac": frac(v, F["draws"]) for k, v in F.items() if k.startswith("decode_error:")}}
    dec["rate_by_run"] = rate
    # epoch trajectory per arm (complement, mean over seeds)
    traj = {}
    for a in ARMS:
        for e in EPOCHS:
            vals = [rate["complement"][rk(a, s, e)]["decode_error_frac"] for s in SEEDS]
            traj.setdefault(a, {})[f"e{e}"] = round(statistics.fmean(vals), 6)
    dec["complement_decode_error_frac_mean_over_seeds"] = traj
    # pooled details at epoch 100, complement
    fill = Counter(); short = Counter(); rel = Counter(); bl_d = Counter(); bl_e = Counter()
    for a in ARMS:
        for s in SEEDS:
            DD = res[(a, s, 100)]["decode_detail"]["complement"]
            fill.update({int(k): v for k, v in DD.get("filler_id", {}).items()})
            short.update({int(k): v for k, v in DD.get("short_template_id", {}).items()})
            rel.update({int(k): v for k, v in DD.get("rel_pos_decile", {}).items()})
            bl_d.update(DD.get("by_len_draws", {}))
            bl_e.update(DD.get("by_len_errors", {}))
    nf = sum(fill.values())
    kinds = Counter()
    for i, v in fill.items():
        kinds[render_id(i)["kind"]] += v
    dec["epoch100_complement_pooled"] = {
        "hole_filler_kind_frac": {k: frac(v, nf) for k, v in kinds.most_common()},
        "hole_filler_top20": [{**render_id(i), "n": v, "frac": frac(v, nf)} for i, v in fill.most_common(20)],
        "short_template_top15": [{**render_id(i), "n": v, "frac": frac(v, sum(short.values()))}
                                 for i, v in short.most_common(15)],
        "hole_error_relative_position_decile": {str(k): frac(v, sum(rel.values())) for k, v in sorted(rel.items())},
        "decode_error_rate_by_sampled_length_bin": {
            b: {"draws": bl_d[b], "decode_error_frac": frac(bl_e[b], bl_d[b])}
            for b in ["0"] + [qbin(x[0], LEN_BINS) for x in LEN_BINS] if bl_d[b]},
    }
    # decode error vs GOLD length (complement, epoch 100, none arm pooled seeds)
    gl = defaultdict(lambda: [0, 0])
    for a in ARMS:
        for s in SEEDS:
            pt = res[(a, s, 100)]["per_target"]
            for t in comp:
                b = qbin(gold["none"][t]["n_real"], LEN_BINS)
                gl[(a, b)][0] += pt[t][0]
                gl[(a, b)][1] += pt[t][2]
    dec["epoch100_complement_decode_error_by_gold_token_length"] = {
        a: {qbin(x[0], LEN_BINS): frac(gl[(a, qbin(x[0], LEN_BINS))][1], gl[(a, qbin(x[0], LEN_BINS))][0])
            for x in LEN_BINS} for a in ARMS}

    # ── gold anatomy per target ──
    def gold_feats(t):
        g = gold["none"][t]
        st = proof_style(g["text"])
        return {"words": words(g["text"]), "tokens": g["n_real"], "n_ptr": g["n_ptr"], "style": st["style"],
                "n_tactics": st["n_tactics"], "n_slots": g["n_slots"],
                "core_lean_core": gold["lean_core"][t]["n_core"], "core_top100": gold["top100"][t]["n_core"]}
    GF = {t: gold_feats(t) for t in targets}

    # ── 3. paired per target ──
    def pt_of(a, s):
        return res[(a, s, 100)]["per_target"]
    paired = {}
    for A in ("lean_core", "top100"):
        core_key = "core_lean_core" if A == "lean_core" else "core_top100"
        P = {"seeds": {}}
        for s in SEEDS:
            pn, pa = pt_of("none", s), pt_of(A, s)
            none_only = [t for t in comp if pn[t][1] > 0 and pa[t][1] == 0]
            arm_only = [t for t in comp if pa[t][1] > 0 and pn[t][1] == 0]
            both = [t for t in comp if pa[t][1] > 0 and pn[t][1] > 0]
            P["seeds"][f"seed{s}"] = {
                "none_solves_arm_not": len(none_only), "arm_solves_none_not": len(arm_only), "both_solve": len(both),
                "none_only_with_gold_core": sum(GF[t][core_key] > 0 for t in none_only),
                "arm_only_with_gold_core": sum(GF[t][core_key] > 0 for t in arm_only),
                "accepted_draws_none": sum(pn[t][1] for t in comp), "accepted_draws_arm": sum(pa[t][1] for t in comp),
                "decode_error_frac_none": frac(sum(pn[t][2] for t in comp), sum(pn[t][0] for t in comp)),
                "decode_error_frac_arm": frac(sum(pa[t][2] for t in comp), sum(pa[t][0] for t in comp)),
                "accepted_frac_none": frac(sum(pn[t][1] for t in comp), sum(pn[t][0] for t in comp)),
                "accepted_frac_arm": frac(sum(pa[t][1] for t in comp), sum(pa[t][0] for t in comp)),
                "accepted_frac_of_decodable_none": frac(sum(pn[t][1] for t in comp), sum(pn[t][0] - pn[t][2] for t in comp)),
                "accepted_frac_of_decodable_arm": frac(sum(pa[t][1] for t in comp), sum(pa[t][0] - pa[t][2] for t in comp)),
            }
        # pooled over seeds: union solved
        pooled_none = {t for t in comp if any(pt_of("none", s)[t][1] > 0 for s in SEEDS)}
        pooled_arm = {t for t in comp if any(pt_of(A, s)[t][1] > 0 for s in SEEDS)}
        P["pooled_two_seeds_union"] = {"none_solves_arm_not": len(pooled_none - pooled_arm),
                                       "arm_solves_none_not": len(pooled_arm - pooled_none),
                                       "both": len(pooled_none & pooled_arm)}
        # delta pass@32 per target, mean over seeds
        delta = {}
        for t in comp:
            dd = [pass_at_k(*pt_of(A, s)[t][:2], 32) - pass_at_k(*pt_of("none", s)[t][:2], 32) for s in SEEDS]
            delta[t] = statistics.fmean(dd)
        P["paired_gain_pass32_mean_over_seeds"] = round(statistics.fmean(delta.values()), 6)
        neg = sorted(delta.values())
        P["targets_with_delta_lt0"] = sum(1 for v in neg if v < -1e-9)
        P["targets_with_delta_gt0"] = sum(1 for v in neg if v > 1e-9)
        P["targets_with_delta_0"] = sum(1 for v in neg if abs(v) <= 1e-9)
        totneg = sum(v for v in neg if v < 0)
        P["loss_concentration"] = {"sum_negative_delta_over_881": round(totneg / 881, 6),
                                   "sum_positive_delta_over_881": round(sum(v for v in neg if v > 0) / 881, 6),
                                   "share_of_negative_mass_in_worst_10_targets": round(sum(neg[:10]) / totneg, 4) if totneg else None,
                                   "share_of_negative_mass_in_worst_25_targets": round(sum(neg[:25]) / totneg, 4) if totneg else None}

        def bucket(fn, name):
            B = defaultdict(list)
            for t in comp:
                B[fn(t)].append(t)
            rows = {}
            for b, ts in sorted(B.items(), key=lambda kv: str(kv[0])):
                pn32 = statistics.fmean(statistics.fmean(pass_at_k(*pt_of("none", s)[t][:2], 32) for s in SEEDS) for t in ts)
                pa32 = statistics.fmean(statistics.fmean(pass_at_k(*pt_of(A, s)[t][:2], 32) for s in SEEDS) for t in ts)
                rows[str(b)] = {"n_targets": len(ts), "mean_pass32_none": round(pn32, 4), "mean_pass32_arm": round(pa32, 4),
                                "mean_delta": round(statistics.fmean(delta[t] for t in ts), 4),
                                "contribution_to_paired_gain": round(sum(delta[t] for t in ts) / 881, 5)}
            return rows
        P["by_gold_uses_arm_core_constant"] = bucket(lambda t: GF[t][core_key] > 0, "core")
        P["by_gold_pointer_count_none_arm"] = bucket(lambda t: qbin(GF[t]["n_ptr"], PTR_BINS), "ptr")
        P["by_gold_words"] = bucket(lambda t: qbin(GF[t]["words"], WORD_BINS), "words")
        P["by_gold_style"] = bucket(lambda t: GF[t]["style"], "style")
        P["by_gold_core_x_ptr"] = bucket(lambda t: f"core={GF[t][core_key] > 0}|ptr={qbin(GF[t]['n_ptr'], [(0,0),(1,1),(2,10**9)])}", "x")
        paired[A] = P

    # ── emission: does the core arm emit core tokens where none emits pointers? ──
    emis = {}
    for a in ARMS:
        for s in SEEDS:
            pt = pt_of(a, s)
            for grp_name, sel in (("all_complement", lambda t: True),
                                  ("gold_uses_lean_core_const", lambda t: GF[t]["core_lean_core"] > 0),
                                  ("gold_no_lean_core_const", lambda t: GF[t]["core_lean_core"] == 0),
                                  ("gold_uses_top100_const", lambda t: GF[t]["core_top100"] > 0),
                                  ("gold_no_top100_const", lambda t: GF[t]["core_top100"] == 0)):
                ts = [t for t in comp if sel(t)]
                nreal = sum(pt[t][5] for t in ts)
                emis.setdefault(grp_name, {})[f"{a}.seed{s}"] = {
                    "n_targets": len(ts), "mean_draw_len": frac(nreal, sum(pt[t][0] for t in ts)),
                    "pointer_share": frac(sum(pt[t][3] for t in ts), nreal),
                    "core_share": frac(sum(pt[t][4] for t in ts), nreal),
                    "name_share_ptr_plus_core": frac(sum(pt[t][3] + pt[t][4] for t in ts), nreal),
                    "draws_with_ge1_ptr_frac": frac(sum(pt[t][6] for t in ts), sum(pt[t][0] for t in ts)),
                    "draws_with_ge1_core_frac": frac(sum(pt[t][7] for t in ts), sum(pt[t][0] for t in ts)),
                    "decode_error_frac": frac(sum(pt[t][2] for t in ts), sum(pt[t][0] for t in ts)),
                    "accepted_frac": frac(sum(pt[t][1] for t in ts), sum(pt[t][0] for t in ts)),
                    "pass32": round(statistics.fmean(pass_at_k(pt[t][0], pt[t][1], 32) for t in ts), 4),
                    "mean_distinct_texts_per_target": round(statistics.fmean(
                        res[(a, s, 100)]["n_distinct_per_target"].get(t, 0) for t in ts), 2)}
    gold_share = {}
    for a in ARMS:
        G = gold[a]
        nreal = sum(G[t]["n_real"] for t in comp)
        gold_share[a] = {"pointer_share": frac(sum(G[t]["n_ptr"] for t in comp), nreal),
                         "core_share": frac(sum(G[t]["n_core"] for t in comp), nreal),
                         "mean_gold_len": frac(nreal, len(comp)),
                         "targets_gold_has_core": sum(G[t]["n_core"] > 0 for t in comp),
                         "targets_gold_has_ptr": sum(G[t]["n_ptr"] > 0 for t in comp),
                         "mean_BASE_slots": round(statistics.fmean(G[t]["n_slots"] for t in comp), 2)}
    core_names = {a: Counter(n for t in comp for n, h in gold[a][t]["names"] if h == "core").most_common(20)
                  for a in ("lean_core", "top100")}

    # ── 4. what the model solves ──
    solved_any = {t for t in comp if any(pt_of(a, s)[t][1] > 0 for a in ARMS for s in SEEDS)}
    solved_none = {t for t in comp if any(pt_of("none", s)[t][1] > 0 for s in SEEDS)}

    def dist(ts, key):
        xs = [GF[t][key] for t in ts]
        return {"n": len(xs), "median": statistics.median(xs) if xs else None,
                "mean": round(statistics.fmean(xs), 2) if xs else None}

    def solve_rate_by(fn, label_order=None):
        B = defaultdict(lambda: [0, 0])
        for t in comp:
            b = fn(t)
            B[b][0] += 1
            B[b][1] += t in solved_any
        return {str(b): {"n_targets": v[0], "solved_by_any_run": v[1], "solve_rate": frac(v[1], v[0])}
                for b, v in sorted(B.items(), key=lambda kv: str(kv[0]))}
    never = [t for t in comp if t not in solved_any]
    solved_anat = {
        "definition": "complement target 'solved' = >=1 accepted draw in any of the 6 epoch-100 runs (6 x 160 draws)",
        "n_solved_any_run": len(solved_any), "n_never_solved": len(never),
        "n_solved_by_none_arm_either_seed": len(solved_none),
        "never_solved_gold_verifies": sum(gold_ok.get(t, False) for t in never),
        "gold_words": {"solved": dist(solved_any, "words"), "never": dist(never, "words")},
        "gold_tokens": {"solved": dist(solved_any, "tokens"), "never": dist(never, "tokens")},
        "gold_pointers": {"solved": dist(solved_any, "n_ptr"), "never": dist(never, "n_ptr")},
        "gold_tactics": {"solved": dist(solved_any, "n_tactics"), "never": dist(never, "n_tactics")},
        "BASE_slots": {"solved": dist(solved_any, "n_slots"), "never": dist(never, "n_slots")},
        "gold_style_counts": {"solved": dict(Counter(GF[t]["style"] for t in solved_any)),
                              "never": dict(Counter(GF[t]["style"] for t in never))},
        "solve_rate_by_gold_words": solve_rate_by(lambda t: qbin(GF[t]["words"], WORD_BINS)),
        "solve_rate_by_gold_tokens": solve_rate_by(lambda t: qbin(GF[t]["tokens"], LEN_BINS)),
        "solve_rate_by_gold_pointers": solve_rate_by(lambda t: qbin(GF[t]["n_ptr"], PTR_BINS)),
        "solve_rate_by_gold_style": solve_rate_by(lambda t: GF[t]["style"]),
        "solve_rate_by_gold_tactic_count": solve_rate_by(lambda t: "term" if GF[t]["style"] != "tactic" else
                                                         ("1" if GF[t]["n_tactics"] == 1 else "2" if GF[t]["n_tactics"] == 2 else
                                                          "3-5" if GF[t]["n_tactics"] <= 5 else "6+")),
    }
    # accepted proofs on the complement, epoch 100
    acc_tab = {}
    acc_pool_distinct = Counter(); acc_pool_draws = Counter()
    heads_counter = Counter()
    eq_gold = Counter()
    for a in ARMS:
        for s in SEEDS:
            cat_d, cat_w = Counter(), Counter()
            ptr_d = ptr_w = core_d = core_w = n_d = n_w = 0
            for t, sha, cnt, text, nptr, ncore in res[(a, s, 100)]["accepted"]:
                if t in floor:
                    continue
                st = proof_style(text)
                c = accepted_category(st, nptr)
                cat_d[c] += 1
                cat_w[c] += cnt
                n_d += 1; n_w += cnt
                ptr_d += nptr > 0; ptr_w += cnt * (nptr > 0)
                core_d += ncore > 0; core_w += cnt * (ncore > 0)
                if " ".join(text.split()) == " ".join(gold[a][t]["text"].split()):
                    eq_gold[f"{a}.seed{s}"] += 1
                if st["style"] == "tactic":
                    heads_counter[" ; ".join(st["heads"][:2]) if st["n_tactics"] <= 2 else "(>=3 tactics)"] += cnt
                else:
                    heads_counter[f"({st['style']} proof)"] += cnt
            acc_pool_distinct.update(cat_d); acc_pool_draws.update(cat_w)
            acc_tab[f"{a}.seed{s}"] = {
                "accepted_distinct": n_d, "accepted_draws": n_w,
                "distinct_cites_ge1_BASE_pointer": ptr_d, "distinct_cites_ge1_BASE_pointer_frac": frac(ptr_d, n_d),
                "draws_cite_ge1_BASE_pointer_frac": frac(ptr_w, n_w),
                "distinct_uses_core_token": core_d, "draws_use_core_token_frac": frac(core_w, n_w),
                "distinct_equal_gold_up_to_ws": eq_gold[f"{a}.seed{s}"],
                "category_distinct_frac": {k: frac(v, n_d) for k, v in cat_d.most_common()},
                "category_draws_frac": {k: frac(v, n_w) for k, v in cat_w.most_common()}}
    nD, nW = sum(acc_pool_distinct.values()), sum(acc_pool_draws.values())
    accepted_proofs = {
        "categories_note": ("term_*: ':=' not followed by 'by'; tactic_automation_le2_*: <=2 top-level tactics, every "
                            "head in AUTOMATION; tactic_other_le2_*: <=2 tactics, some head not automation (exact/rw/"
                            "apply/ext/intro...); tactic_ge3_*: >=3 tactics. *_ptr: the draw emitted >=1 BASE pointer id "
                            "(n_ptr>0 in the draw record); *_noptr: none (core tokens/locals/self only)."),
        "automation_heads": sorted(AUTOMATION),
        "per_run": acc_tab,
        "pooled_6_runs_category_distinct_frac": {k: frac(v, nD) for k, v in acc_pool_distinct.most_common()},
        "pooled_6_runs_category_draws_frac": {k: frac(v, nW) for k, v in acc_pool_draws.most_common()},
        "pooled_top_tactic_heads_by_draws": [[k, v, frac(v, nW)] for k, v in heads_counter.most_common(25)],
    }

    # ── extra: sampled length, pointer count vs gold, core-token use by outcome (complement) ──
    extra = {}
    gold_len_med = statistics.median(gold["none"][t]["n_real"] for t in comp)
    for (a, s, e) in RUNS:
        X = res[(a, s, e)]["extra"]
        S_ = X["sum"]
        L2 = Counter()
        for k, v in X["len2_by_outcome"].items():
            L2[k.split("|")[0]] += v
        acc_by_len = {}
        for k, v in X["len2_by_outcome"].items():
            b, oc = k.split("|")
            acc_by_len.setdefault(b, Counter())[oc] += v
        extra[rk(a, s, e)] = {
            "mean_sampled_len": frac(S_["n_real"], S_["draws"]),
            "mean_ptr_per_draw": frac(S_["n_ptr"], S_["draws"]),
            "mean_core_per_draw": frac(S_["n_core"], S_["draws"]),
            "accepted_mean_len": frac(S_.get("acc_n_real", 0), S_.get("acc", 0)),
            "accepted_mean_ptr": frac(S_.get("acc_n_ptr", 0), S_.get("acc", 0)),
            "sampled_len_dist_frac": {b: frac(L2[b], S_["draws"]) for b in [qbin(x[0], LEN_BINS2) for x in LEN_BINS2]},
            "outcome_by_sampled_len": {b: {oc: frac(c, sum(acc_by_len[b].values())) for oc, c in acc_by_len[b].items()}
                                       for b in [qbin(x[0], LEN_BINS2) for x in LEN_BINS2] if b in acc_by_len},
            "ptr_count_vs_gold_by_outcome": X["ptr_vs_gold"],
            "core_use_by_outcome": X["core_by_outcome"]}
    gold_ptr_per = statistics.fmean(gold["none"][t]["n_ptr"] for t in comp)
    extra["gold_reference"] = {"median_gold_len_tokens": gold_len_med,
                               "mean_gold_len_tokens": round(statistics.fmean(gold["none"][t]["n_real"] for t in comp), 2),
                               "mean_gold_ptr_none_arm": round(gold_ptr_per, 3),
                               "gold_len_dist_frac": {b: frac(sum(1 for t in comp if qbin(gold["none"][t]["n_real"], LEN_BINS2) == b), len(comp))
                                                      for b in [qbin(x[0], LEN_BINS2) for x in LEN_BINS2]}}
    # core-token use vs acceptance, core arms, epoch 100
    cu = {}
    for a in ("lean_core", "top100"):
        for s in SEEDS:
            X = res[(a, s, 100)]["extra"]["core_by_outcome"]
            rows = {}
            for gc in ("True", "False"):
                for dc in ("True", "False"):
                    tot_ = sum(v for k, v in X.items() if k.startswith(f"gold_core={gc}|draw_core={dc}|"))
                    acc_ = X.get(f"gold_core={gc}|draw_core={dc}|accepted", 0)
                    dec_ = X.get(f"gold_core={gc}|draw_core={dc}|decode_error", 0)
                    rows[f"gold_core={gc}|draw_core={dc}"] = {"draws": tot_, "accepted_frac": frac(acc_, tot_),
                                                              "decode_error_frac": frac(dec_, tot_)}
            cu[f"{a}.seed{s}"] = rows
    extra["core_token_use_vs_acceptance_e100"] = cu
    # BASE-presence cue: in the none arm, how informative is a core-list constant's presence in BASE?
    cs = {k: set(v) for k, v in json.load(open(OUT / "core_sets.json")).items()}
    cue = {}
    for A in ("lean_core", "top100"):
        C = cs[A]
        pres = cit = slots = npres = ncit = tp = tc = inarm = 0
        for t in comp:
            g = gold["none"][t]
            p_ = {c for c in g["slot_consts"] if c in C}
            c_ = {c for c in g["cited_slot_consts"] if c in C}
            pres += len(p_); cit += len(c_); slots += len(g["slot_consts"]); tp += bool(p_); tc += bool(c_)
            npres += sum(1 for c in g["slot_consts"] if c not in C)
            ncit += sum(1 for c in g["cited_slot_consts"] if c not in C)
            inarm += sum(1 for c in gold[A][t]["slot_consts"] if c in C)
        cue[A] = {"n_core_list": len(C), "none_arm_BASE_slots_total": slots, "none_arm_BASE_slots_in_core_list": pres,
                  "of_which_cited_by_gold": cit, "P(cited | core-list const in BASE)": frac(cit, pres),
                  "P(cited | other const in BASE)": frac(ncit, npres),
                  "targets_with_core_list_const_in_BASE": tp, "targets_citing_one": tc,
                  "core_list_consts_in_arm_BASE": inarm}
    extra["base_presence_cue_none_arm"] = cue
    # noise floor for exclusive solves: seed vs seed within an arm
    nf_ = {}
    for a in ARMS:
        p1, p2 = pt_of(a, 1), pt_of(a, 2)
        nf_[a] = {"seed1_solves_seed2_not": sum(1 for t in comp if p1[t][1] > 0 and p2[t][1] == 0),
                  "seed2_solves_seed1_not": sum(1 for t in comp if p2[t][1] > 0 and p1[t][1] == 0),
                  "both": sum(1 for t in comp if p1[t][1] > 0 and p2[t][1] > 0)}
    extra["exclusive_solve_noise_floor_seed_vs_seed"] = nf_
    # counterfactual by rejection: core-arm draws WITHOUT any core token, on targets whose gold needs none
    cf = {}
    for A in ("lean_core", "top100"):
        core_key = "core_lean_core" if A == "lean_core" else "core_top100"
        ts = [t for t in comp if GF[t][core_key] == 0]
        for s in SEEDS:
            pa, pn = pt_of(A, s), pt_of("none", s)
            ok = [t for t in ts if pa[t][8] > 32]
            cf[f"{A}.seed{s}"] = {
                "n_gold_no_core_targets": len(ts), "n_with_gt32_core_free_draws": len(ok),
                "pass32_arm_all_draws": round(statistics.fmean(pass_at_k(pa[t][0], pa[t][1], 32) for t in ok), 4),
                "pass32_arm_core_free_draws_only": round(statistics.fmean(pass_at_k(pa[t][8], pa[t][9], 32) for t in ok), 4),
                "pass32_none": round(statistics.fmean(pass_at_k(pn[t][0], pn[t][1], 32) for t in ok), 4)}
    extra["counterfactual_drop_core_draws_on_no_core_targets"] = {
        "note": ("rejection-sampling reading: pass@32 over only the arm's draws that emit no core token, on targets whose "
                 "gold proof uses no core constant of the arm (n' = core-free draws > 32). Uses gold knowledge, so it is a "
                 "diagnostic of where the loss sits, not a deployable sampler."), "rows": cf}
    # paired: base rate of gold-core among targets the none arm solves, and delta split by solve status
    for A in ("lean_core", "top100"):
        core_key = "core_lean_core" if A == "lean_core" else "core_top100"
        for s in SEEDS:
            pn = pt_of("none", s)
            solved_n = [t for t in comp if pn[t][1] > 0]
            paired[A]["seeds"][f"seed{s}"]["none_solved_total"] = len(solved_n)
            paired[A]["seeds"][f"seed{s}"]["none_solved_with_gold_core"] = sum(GF[t][core_key] > 0 for t in solved_n)
        st = defaultdict(list)
        for t in comp:
            sn = any(pt_of("none", s)[t][1] > 0 for s in SEEDS)
            sa = any(pt_of(A, s)[t][1] > 0 for s in SEEDS)
            dd = statistics.fmean(pass_at_k(*pt_of(A, s)[t][:2], 32) - pass_at_k(*pt_of("none", s)[t][:2], 32) for s in SEEDS)
            st["both" if sn and sa else "none_only" if sn else "arm_only" if sa else "neither"].append(dd)
        paired[A]["delta_by_union_solve_status"] = {k: {"n_targets": len(v), "contribution_to_paired_gain": round(sum(v) / 881, 5),
                                                        "mean_delta": round(statistics.fmean(v), 4)} for k, v in st.items()}

    # ── 5. learning curve ──
    lc = {"pass32_complement": {}, "pass128_complement_e100": meas.get("eval.s43f_pass128"),
          "pass1_complement_e100": meas.get("eval.s43f_pass1")}
    for a in ARMS:
        for s in SEEDS:
            k = f"{a}.seed{s}"
            lc["pass32_complement"][k] = {"e16": meas["eval.s43f_pass32_epoch16"].get(k),
                                          "e50": meas["eval.s43f_pass32_epoch50"].get(k),
                                          "e100": meas[f"eval.pass32_v5e_complement.{k}"]}
    # recomputed pass@k per epoch (complement) incl. pass@8 so epoch 16/50 (n=64) and 100 (n=160) compare
    rec = {}
    for (a, s, e) in RUNS:
        pt = res[(a, s, e)]["per_target"]
        rec[rk(a, s, e)] = {f"pass@{k}": round(statistics.fmean(pass_at_k(pt[t][0], pt[t][1], k) for t in comp), 6)
                            for k in (1, 8, 32)}
    lc["recomputed_complement"] = rec
    held = {}
    for a in ARMS:
        for s in SEEDS:
            d = json.load(open(ROOT / f"heldout/{a}.seed{s}.json"))
            p = d["points"]
            ks = sorted(p, key=int)
            held[f"{a}.seed{s}"] = {"denom": p[ks[-1]]["denom"], "design_sha": d["design_sha"],
                                    **{f"e{k}": round(p[k]["loss"], 5) for k in ("1", "16", "50", "80", "90", "100") if k in p},
                                    "min_loss": round(min(p[k]["loss"] for k in ks), 5),
                                    "argmin_epoch": int(min(ks, key=lambda k: p[k]["loss"])),
                                    "delta_e90_to_e100": round(p["100"]["loss"] - p["90"]["loss"], 5) if "90" in p else None,
                                    "delta_e50_to_e100": round(p["100"]["loss"] - p["50"]["loss"], 5)}
    lc["heldout_loss"] = held

    out = {
        "meta": {"script": str(Path(__file__).resolve()), "gold_script": str(OUT / "gold_info.py"),
                 "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "report_only": "nothing gated reads this; no [m] figure moved",
                 "inputs": {"draws": str(ROOT / "draws"), "verdicts": str(ROOT / "verdicts"),
                            "score": str(ROOT / "score"), "heldout": str(ROOT / "heldout"),
                            "gold": [str(OUT / f"gold_{a}.jsonl") for a in ARMS],
                            "gold_control_verdicts": str(ROOT / "controls/none/gold.verdicts.jsonl")},
                 "populations": {"complement": len(comp), "floor": len(floor)},
                 "reason_regex_table": [{"class": c, "group": g, "regex": rx} for c, g, rx in REASON_TABLE],
                 "reason_fallback": "other_elab (group other)",
                 "notes": ["draw counts per run: epoch 100 = 160/target, epochs 16 and 50 = 64/target",
                           "verdicts are per distinct (target, proof_sha); draw-weighted classes multiply by draw count",
                           "syntax_error_rate_x064_def = (decode_error + truncated_proof + unknown_tactic + parse_other)/draws, "
                           "matching X-064's PARSE regex ^elab_error: (unexpected |unknown tactic|expected )"]},
        "validation": validation,
        "funnel": funnel,
        "decode_errors": dec,
        "paired_vs_none": paired,
        "emission": {"draws": emis, "gold_reference_complement": gold_share, "gold_core_names_top20": core_names},
        "solved_anatomy": solved_anat,
        "accepted_proofs_complement_e100": accepted_proofs,
        "learning_curve": lc,
        "extra_complement": extra,
    }
    (OUT / "anatomy.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), "utf-8")
    print("wrote", OUT / "anatomy.json", round(time.time() - t0, 1), "s", file=sys.stderr)


if __name__ == "__main__":
    main()
