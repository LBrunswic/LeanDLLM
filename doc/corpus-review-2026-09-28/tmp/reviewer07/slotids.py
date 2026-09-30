"""Reviewer 07: list candidate constant tokens per slot (to be checked by hand).

Heuristic classification of identifier tokens in each slot text:
  bound  -- introduced by a binder in the slot ((x : ..), {x ..}, [x : ..], ∀ x, ∃ x, fun x, ⦃x⦄)
  field  -- `a.b` where `a` is bound/section-variable-like (lowercase or single letter) -> field notation
  const  -- anything else that is not a keyword/sort
Prints per slot: counts and the tokens, so the reviewer can strike section variables by eye.
Usage: python slotids.py <row> [j ...]
"""
import json
import re
import sys

KW = {"Type", "Sort", "Prop", "fun", "where", "by", "at", "with", "let", "have", "show", "from", "if", "then",
      "else", "do", "match", "deriving", "extends", "protected", "private", "noncomputable", "def", "abbrev",
      "theorem", "lemma", "instance", "class", "structure", "max", "imax", "outParam_", "u", "v", "w",
      "u_1", "u_2", "u_3", "u_4", "u'", "v'"}
ID = re.compile(r"[A-Za-z_Ͱ-Ͽᴀ-ᶿἀ-῿℀-⅏\U0001d400-\U0001d7ff𝒪𝒰][\w'.₀-ₜͰ-Ͽ!?]*")
BINDER = re.compile(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄]+?)\s*:")
QUANT = re.compile(r"(?:∀|∃|fun|λ|∃!)\s+([^,:=]+?)\s*(?:,|:|=>|↦)")

row = int(sys.argv[1])
want = set(map(int, sys.argv[2:]))
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
tot_c = tot_f = 0
for s in d["slots"]:
    if want and s["j"] not in want:
        continue
    t = s["slot_text"]
    bound = set()
    for m in BINDER.finditer(t):
        for nm in m.group(1).split():
            bound.add(nm.strip("⦃⦄ "))
    for m in QUANT.finditer(t):
        for nm in re.split(r"[\s()]+", m.group(1)):
            if nm:
                bound.add(nm)
    consts, fields = [], []
    for m in ID.finditer(t):
        tok = m.group(0).rstrip(".")
        start = m.start()
        if start > 0 and t[start - 1] == ".":
            continue  # handled with its head
        head = tok.split(".")[0]
        if tok in KW or head in KW:
            continue
        if head in bound:
            if "." in tok:
                fields.append(tok)
            continue
        if "." in tok and (head[:1].islower() or len(head) == 1) and not head[:1].isupper():
            fields.append(tok)
            continue
        consts.append(tok)
    # trailing field access after ) : `).foo`
    for m in re.finditer(r"\)\.([A-Za-z_][\w'.]*)", t):
        fields.append("." + m.group(1))
    tot_c += len(consts)
    tot_f += len(fields)
    print(f"P{s['j']:<3} {s['premise']}  consts={len(consts)} fields={len(fields)}")
    print("      C:", consts)
    if fields:
        print("      F:", fields)
print("TOTAL consts", tot_c, "fields", tot_f)
