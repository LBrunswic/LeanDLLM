"""Tight count: `ok` proofs where `split_ifs … with` binds a NON-canonical name. Names are only the
identifiers immediately after `with` (stopping at the first token that is not an identifier, `_` or `-`),
so `split_ifs with h <;> simp [foo]` counts `h` only. Also counts the analogous `by_cases`-free
binders that Lean records no binder for, for comparison: `rcases … with`, `obtain … :=`, `intro` are
not counted here (their binders are recorded and renamed). Writes scale_split_ifs.json."""
import collections, json, re
REL = "/data/scmd/scratch/v5d/ml-review/release"
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
IDENT = re.compile(r"[A-Za-zα-ωΑ-Ω_][\w'!?₀-₉]*")
rows_with, rows_bad, names = 0, 0, collections.Counter()
ex = []
n_ok = 0
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] != "ok":
            continue
        n_ok += 1
        p = t.get("proof") or ""
        found, bad = False, []
        for m in re.finditer(r"split_ifs\b[^\n]*?\bwith\b", p):
            found = True
            rest = p[m.end():].split("\n")[0]
            for tok in rest.split():
                if tok in ("_", "-"):
                    continue
                if not IDENT.fullmatch(tok):
                    break
                if not CANON.match(tok):
                    bad.append(tok)
        rows_with += found
        if bad:
            rows_bad += 1
            names.update(bad)
            if len(ex) < 15:
                ex.append((t["row"], t["module"], bad))
res = {"n_ok": n_ok, "ok_rows_with_split_ifs_with": rows_with, "ok_rows_with_noncanonical_split_ifs_name": rows_bad,
       "most_common_names": names.most_common(15), "examples": ex}
json.dump(res, open("/data/scmd/scratch/v5d/ml-review/lanes/hand-b/scale_split_ifs.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
