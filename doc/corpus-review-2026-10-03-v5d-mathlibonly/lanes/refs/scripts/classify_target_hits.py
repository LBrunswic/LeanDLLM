"""Classify every NC-11 TARGET hit (out/hit_renders.jsonl: the hit joined to its statement render) by
the render's own spans, never by the hit's resolved name alone.

Classes, first match wins:
- shape:<s>          the instrument already gave a recorded shape (notation_front, autoparam_tactic);
                     re-checked below for what the notation actually is
- pct_notation       the token is directly followed by `%` (Mathlib's manifold elaborators
                     `mfderiv%`, `HasMFDerivAt%`, ...): a notation with no span on any token
- type_keyword       `Type`/`Sort`/`Prop` (a sort keyword the resolver read as `PSet.Type` &c.)
- universe           the token is one of the rendered constant's universe parameters, in a universe
                     position (after `Type`/`Sort`, inside `.{...}`, or in a `max`/`imax`/`+` level)
- field_label        a `label` span (structure-instance field) covers it: labels carry no const_id,
                     so the view makes no reference of them
- named_arg          `(name := ...)`: a named argument's label
- universe_keyword   `max`/`imax` inside a universe level
- name_literal       a `Name` literal (`` `CommSemiring ``): data, not a constant occurrence
- dup_position       no head/notation span covers the token, and the same text is a head span
                     elsewhere in the render naming the same constant: one delaborator position
                     printed twice (Lean's `delabForall` arrow fold reuses one `stxT`)
- other              read by hand
Output: out/target_hit_classes.json (counts by status x class x token, and every hit's class), and
out/target_hits_other.txt (every `other` hit with its spans, for reading).
"""
import collections, json, pickle, re

LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
by_name = collections.defaultdict(list)
for i, n in enumerate(T["name"]):
    by_name[n].append(i)


def universe_position(text, s):
    """Is text[s] inside `.{...}` or in a sort's level (`Type u`, `Sort (max (max u v) w)`, `Type (u + 1)`)?
    The text between the nearest `Type`/`Sort` before `s` and `s` must be level syntax only, with a
    parenthesis still open or no parenthesis at all."""
    j = text.rfind(".{", 0, s)
    if j >= 0 and "}" not in text[j:s]:
        return True
    m = None
    for m in re.finditer(r"(?<![\w.])(?:Type|Sort)\b", text[:s]):
        pass
    if m is None:
        return False
    between = text[m.end():s]
    if not re.fullmatch(r"[\s()+0-9,]*(?:(?:max|imax|[\w'₀-₉]+)[\s()+0-9,]*)*", between):
        return False
    depth = between.count("(") - between.count(")")
    return depth > 0 or (depth == 0 and "(" not in between and between.strip() == "")


H = [json.loads(l) for l in open(f"{LANE}/out/hit_renders.jsonl", encoding="utf-8")]
out, counts, other = [], collections.Counter(), []
for h in H:
    t, s, tok = h["text"], h["start"], h["token"]
    e = s + len(tok)
    spans = h["spans"]
    nxt = t[e:e + 1]
    lps = set(T["lparams"][h["c"]])
    cls = None
    if h["shape"]:
        cls = "shape:" + h["shape"] + (":pct" if nxt == "%" else ":bracket" if nxt == "[" else "")
    elif nxt == "%":
        cls = "pct_notation"
    elif tok in ("Type", "Sort", "Prop"):
        cls = "type_keyword"
    elif tok in ("max", "imax") and universe_position(t, s):
        cls = "universe_keyword"
    elif s > 0 and t[s - 1] == "`":
        cls = "name_literal"
    elif tok in lps and universe_position(t, s):
        cls = "universe"
    elif any(sp[2] == "label" and sp[0] <= s and e <= sp[1] for sp in spans):
        cls = "field_label"
    elif t[:s].rstrip().endswith("(") and t[e:].lstrip().startswith(":="):
        cls = "named_arg"
    else:
        named = [sp for sp in spans if sp[2] in ("head", "head_abbrev", "notation") and sp[3] is not None
                 and sp[0] <= s < sp[1]]
        same = [sp for sp in spans if sp[2] in ("head", "head_abbrev") and sp[3] is not None
                and t[sp[0]:sp[1]].lstrip("@").split(".{")[0] == tok]
        if not named and same and any(T["name"][sp[3]] == h["constant"] or
                                            T["name"][sp[3]].endswith("." + tok) or T["name"][sp[3]] == tok
                                            for sp in same):
            cls = "dup_position"
        else:
            cls = "other"
    h2 = {k: h[k] for k in ("row", "status", "module", "name", "token", "constant", "start", "shape", "level", "rstatus", "c", "form")}
    h2["class"] = cls
    out.append(h2)
    counts[(h["status"], cls)] += 1
    if cls == "other":
        near = [(sp, t[sp[0]:sp[1]][:60]) for sp in spans if sp[1] > s - 40 and sp[0] < e + 40]
        other.append(f"==== row {h['row']} {h['status']} {h['name']} | {tok!r} -> {h['constant']} @ {s} "
                     f"level {h['level']} {h['rstatus']} lparams {sorted(lps)}\n{t[max(0, s - 120):e + 80]!r}\n"
                     + "\n".join(f"    {sp} {x!r}" for sp, x in near))
by_tok = collections.Counter((h["status"], h["class"], h["token"]) for h in out)
json.dump({"counts": {"|".join(k): v for k, v in sorted(counts.items())},
           "by_status_class_token": {"|".join(k): v for k, v in sorted(by_tok.items(), key=lambda x: -x[1])},
           "hits": out}, open(f"{LANE}/out/target_hit_classes.json", "w"), ensure_ascii=False, indent=1)
open(f"{LANE}/out/target_hits_other.txt", "w").write("\n".join(other) + "\n")
for k, v in sorted(counts.items()):
    print(k, v)
print("other:", len(other))
