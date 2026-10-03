"""s9 — what the validator's checks establish, measured where the code is weaker than the name.

(a) every_target_theorem_accounted compares COUNTS per module. Here: the identity
    {row consts} ∪ {exclusion consts} == {target-zone thm constants}, and every row const is one.
(b) text_status_accounted checks an ok row HAS a stmt render, not that the render is faithful.
    Here: every ok row's check is accepted and its stmt render's status is accepted; every refused
    row's check is not accepted.
(c) references_rendered is satisfied by a REFUSED render record. Here: referenced constants whose
    every render record is refused (no text), by role, and how many rows reference one.
(d) locals_are_canonical reads the rename's output pairs and accepted renders' locals, not the proof
    text. Here (heuristic): binder names written after `split_ifs with`, `by_cases`, `intro`,
    `rintro`, `fun`, `have`, `obtain ⟨` in ok proofs that are not canonical (xᵢ/hᵢ, `this`, `_`).
Writes out/s9_validation_strength.json.
"""
import collections
import json
import random
import re
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
ACC = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
rng = random.Random(20261003)

thm = set()
names = {}
with open(OUT / "target_consts.jsonl") as fh:
    for line in fh:
        c = json.loads(line)
        if c["k"] == "thm":
            thm.add(c["id"])
        names[c["id"]] = c["n"]
row_c, refs_role = [], {}
rows_refs = []
with open(REL / "rows.jsonl", "rb") as fh:
    for line in fh:
        r = json.loads(line)
        row_c.append(r["const"])
        rows_refs.append([c for c, _, _ in r["references"]])
        for c, role, _ in r["references"]:
            refs_role[c] = role
excl_c = [json.loads(l)["const"] for l in open(REL / "exclusions.jsonl", "rb")]
a = {"rows_plus_exclusions_eq_target_thm": set(row_c) | set(excl_c) == thm,
     "n_target_thm": len(thm), "n_rows": len(row_c), "n_excl": len(excl_c),
     "rows_not_target_thm": len(set(row_c) - thm), "excl_not_target_thm": len(set(excl_c) - thm),
     "target_thm_missing": len(thm - set(row_c) - set(excl_c))}

T = []
with open(REL / "text" / "rows.jsonl", "rb") as fh:
    for line in fh:
        T.append(json.loads(line))
ok_c = {t["c"]: t for t in T if t["status"] == "ok"}
best = {}          # const -> set of render statuses
stmt_status = {}
with open(REL / "text" / "renders.jsonl", "rb") as fh:
    for line in fh:
        o = json.loads(line)
        best.setdefault(o["c"], set()).add(o["status"])
        if o["form"] == "stmt" and o["c"] in ok_c:
            stmt_status[o["c"]] = o["status"]
b = {"ok_rows": len(ok_c),
     "ok_check_not_accepted": sum(1 for t in ok_c.values() if t["check"] not in ACC),
     "ok_stmt_field_not_stmt": sum(1 for t in ok_c.values() if t.get("stmt") != "stmt"),
     "ok_stmt_render_missing": sum(1 for c in ok_c if c not in stmt_status),
     "ok_stmt_render_not_accepted": sum(1 for c, s in stmt_status.items() if s not in ACC),
     "ok_stmt_render_status": dict(collections.Counter(stmt_status.values())),
     "refused_check_accepted": sum(1 for t in T if t["status"] == "refused" and t["check"] in ACC)}

refd = set(refs_role)
no_text = {c for c in refd if not (best.get(c, set()) & ACC)}
no_record = {c for c in refd if c not in best}
rows_with_untexted_ref = sum(1 for refs in rows_refs if any(c in no_text for c in refs))
c_ = {"n_referenced_constants": len(refd), "no_render_record": len(no_record),
      "only_refused_renders": len(no_text),
      "only_refused_by_role": dict(collections.Counter(refs_role[c] for c in no_text)),
      "only_refused_statuses": {",".join(k): v for k, v in collections.Counter(tuple(sorted(best.get(c, set()))) for c in no_text).most_common(12)},
      "rows_referencing_an_untexted_constant": rows_with_untexted_ref}

CANON = re.compile(r"^(?:[xh][₀-₉]+|this|_|[xh][₀-₉]+_[0-9]+)$")
PATS = {"split_ifs with": re.compile(r"split_ifs(?:\s+at\s+\S+)?\s+with\s+([^\n\]⟩|]+)"),
        "by_cases": re.compile(r"by_cases\s+([^\s:]+)\s*:"),
        "intro": re.compile(r"\bintro\s+([^\n;<|]+)"),
        "rintro": re.compile(r"\brintro\s+([^\n;<|]+)"),
        "have": re.compile(r"\bhave\s+([^\s:(⟨{\[]+)\s*[:(]"),
        "obtain": re.compile(r"\bobtain\s+⟨([^⟩]+)⟩"),
        "fun": re.compile(r"\bfun\s+([^=↦]+?)\s*(?:=>|↦)")}
TOK = re.compile(r"[^\s⟨⟩(),:|@\[\]{}⦃⦄←→]+")
noncanon = collections.Counter()
rows_hit = collections.Counter()
examples = collections.defaultdict(list)
for t in ok_c.values():
    p = t["proof"]
    for k, pat in PATS.items():
        bad = []
        for m in pat.finditer(p):
            for tok in TOK.findall(m.group(1)):
                if tok in ("rfl", "-", "*", "with", "at", "⊢", "<;>", "using", "..", "=") or tok[0].isdigit():
                    continue
                if not CANON.match(tok):
                    bad.append(tok)
        if bad:
            rows_hit[k] += 1
            noncanon[k] += len(bad)
            if len(examples[k]) < 6:
                examples[k].append((t["row"], names.get(t["c"]), bad[:4]))
d = {"ok_rows_with_noncanonical_binder_after": dict(rows_hit), "tokens": dict(noncanon),
     "examples": examples}
out = {"a_coverage_identity": a, "b_status_consistency": b, "c_references_rendered": c_,
       "d_noncanonical_binders_heuristic": d}
(OUT / "s9_validation_strength.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out, indent=1, ensure_ascii=False))
