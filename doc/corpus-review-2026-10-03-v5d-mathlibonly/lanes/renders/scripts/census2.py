"""Pass 2 over text/renders.jsonl, joined with the constants projection:

- an INDEPENDENT head-span check over every head/head_abbrev span (own name join, not the reader's);
- notation spans: the (token, constant) pairs, to spot a token mapped to an unlikely constant;
- hidden constants: kernel `type_refs` of the rendered constant with no span, by role;
- spans to constants that are not in the kernel type (auto-param tactic identifiers, ...);
- spans that point at INTERNAL constants (`_proof_N`, `_auto_N`, `match_N`), and their texts;
- refined readability flags (prefix-notation heads followed by `.{`/space/paren only), `_proof_` /
  `_auto` names in text, numbering gaps in canonical locals;
- a per-render index (out/render_index2.tsv) with the flags, for weighting by rows later.
"""
import collections
import json
import random
import re
import sys

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, NOTATION_HEADS, Names, constproj, renders, rss_mb  # noqa: E402

N = Names()
C = constproj()
NAME = C["name"]
INTERNAL = C["is_internal"]
ROLE = C["role"]
TREFS = C["type_refs"]
rng = random.Random(20261003)

RE_NOT2 = re.compile(r"(?<![\w.'@])@?(" + "|".join(re.escape(x) for x in NOTATION_HEADS) + r")(?=\.\{|[\s()]|$)")
RE_AUXNAME = re.compile(r"(?<![\w'])(?:[\w.']*\.)?(_proof_\d+|_auto_\d+|_auto\.\d+|match_\d+|_simp_\d+|_aux\w*|_lemma\w*|_private\.)")
RE_INFIX = re.compile(r" (=|≠|≤|<|≥|>|∈|∉|⊆|\+|\*|•|∣|↔|→|∘|⁻¹|∧|∨) ")
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")

head_ok = head_bad = 0
head_bad_ex = []
abbrev_ok = abbrev_bad = 0
abbrev_ex = []
esc_ok = 0
notation_pairs = collections.Counter()
hidden_role = collections.defaultdict(collections.Counter)   # form -> role -> hidden const occurrences (distinct per render)
shown_role = collections.defaultdict(collections.Counter)    # form -> role -> shown (distinct per render)
renders_hidden_nonaux = collections.Counter()                # form -> renders with a hidden non-instance constant
hidden_examples = collections.defaultdict(list)
span_not_in_type = collections.Counter()
span_not_in_type_ex = []
internal_spans = collections.Counter()
internal_span_names = collections.Counter()
internal_renders = collections.Counter()
internal_ex = []
flags_by = collections.defaultdict(collections.Counter)      # (form, level) -> flag -> renders
gap_renders = collections.Counter()
gap_ex = []
n = 0
idx = open(OUT / "render_index2.tsv", "w")
idx.write("c\tform\tlevel\tstatus\tn\tnothead\tinfix\tauxname\tinternal_spans\thidden\thidden_noninst\tgap\tscmdb\tuniv\tnamed\tat\n")
RE_SCMDB = re.compile(r"_scmdb\d+")
for r in renders():
    n += 1
    form, lvl, st = r["form"], r["level"], r["status"]
    c = r["c"]
    text = r.get("text") or ""
    spans = r.get("spans") or []
    span_consts = set()
    n_int = 0
    for s, e, kind, cc, pos in spans:
        if cc is None:
            continue
        span_consts.add(cc)
        t = text[s:e]
        if INTERNAL[cc]:
            n_int += 1
            internal_spans[(form, kind)] += 1
            internal_span_names[re.sub(r"\d+", "N", N.user_joined(NAME[cc]).split(".")[-1])] += 1
        if kind == "head":
            t2 = t[1:] if t.startswith("@") else t
            t2 = t2.split(".{")[0]
            want = N.user_joined(NAME[cc])
            if t2 == want:
                head_ok += 1
            elif t2.replace("«", "").replace("»", "") == want:
                esc_ok += 1
            else:
                head_bad += 1
                if len(head_bad_ex) < 30:
                    head_bad_ex.append((c, form, t, want))
        elif kind == "head_abbrev":
            want = N.user_joined(NAME[cc])
            t2 = (t[1:] if t.startswith("@") else t).split(".{")[0]
            if t2 and want.endswith("." + t2):
                abbrev_ok += 1
            else:
                abbrev_bad += 1
            if len(abbrev_ex) < 20:
                abbrev_ex.append((c, form, lvl, t, want))
        elif kind == "notation":
            notation_pairs[(t if len(t) <= 24 else t[:24] + "…", N.user_joined(NAME[cc]))] += 1
    if n_int:
        internal_renders[(form, st in ACCEPTED)] += 1
        if len(internal_ex) < 40:
            internal_ex.append((c, form, lvl, st, N.user_joined(NAME[c]),
                                sorted({N.user_joined(NAME[x]) for x in span_consts if INTERNAL[x]})[:5]))
    tr = set(TREFS[c])
    for x in span_consts - tr:
        span_not_in_type[(form, ROLE[x])] += 1
        if len(span_not_in_type_ex) < 30:
            span_not_in_type_ex.append((c, form, N.user_joined(NAME[c]), N.user_joined(NAME[x])))
    hid = [x for x in tr if x not in span_consts and x != c]
    acc = st in ACCEPTED and bool(text)
    h_noninst = 0
    if acc:
        for x in tr:
            if x == c:
                continue
            if x in span_consts:
                shown_role[form][ROLE[x]] += 1
            else:
                hidden_role[form][ROLE[x]] += 1
        nonaux = [x for x in hid if ROLE[x] not in ("instance",) and not INTERNAL[x]]
        h_noninst = len(nonaux)
        if nonaux:
            renders_hidden_nonaux[form] += 1
            k = (form, ROLE[nonaux[0]])
            if len(hidden_examples[k]) < 6 and rng.random() < 0.01:
                hidden_examples[k].append((c, lvl, N.user_joined(NAME[c]), [N.user_joined(NAME[x]) for x in nonaux][:6], text[:300]))
    # refined flags
    nothead = len(RE_NOT2.findall(text))
    infix = len(RE_INFIX.findall(text))
    aux = len(RE_AUXNAME.findall(text))
    scm = len(RE_SCMDB.findall(text))
    univ = text.count(".{")
    named = len(re.findall(r"\(([^\s()\[\]{}:,]+) := ", text))
    at = text.count("@")
    # numbering gaps among canonical locals (x and h separately)
    gap = 0
    if acc:
        used = collections.defaultdict(set)
        for a, b, li, nm, isp in r.get("locals") or []:
            s_nm = "".join(str(p) for _, p in nm)
            if CANON.match(s_nm):
                used[s_nm[0]].add(int(s_nm[1:].translate(SUB)))
        for cls, vs in used.items():
            if vs and max(vs) + 1 != len(vs):
                gap = 1
        if gap:
            gap_renders[(form, lvl)] += 1
            if len(gap_ex) < 15:
                gap_ex.append((c, form, lvl, N.user_joined(NAME[c]), {k: sorted(v) for k, v in used.items()}))
        fl = flags_by[(form, lvl)]
        fl["_n"] += 1
        noisy = False
        for name, v in (("univ", univ), ("named", named), ("at", at), ("scmdb", scm), ("nothead", nothead),
                        ("auxname", aux), ("internal_span", n_int), ("long2k", len(text) > 2000),
                        ("long10k", len(text) > 10000)):
            if v:
                fl[name] += 1
        if univ or named or at or scm or nothead or aux or n_int:
            noisy = True
            fl["any_noise"] += 1
        if not noisy and len(text) <= 2000:
            fl["clean_short"] += 1
    idx.write(f"{c}\t{form}\t{lvl}\t{st}\t{len(text)}\t{nothead}\t{infix}\t{aux}\t{n_int}\t{len(hid)}\t{h_noninst}\t{gap}\t{scm}\t{univ}\t{named}\t{at}\n")
idx.close()

# rare notation pairs: a seeded sample of pairs seen <= 3 times, to read by hand
rare = [p for p, v in notation_pairs.items() if v <= 3]
rng.shuffle(rare)
out = {
    "n_renders": n,
    "head_check": {"ok": head_ok, "ok_after_unescape": esc_ok, "bad": head_bad, "bad_examples": head_bad_ex},
    "head_abbrev_check": {"ok": abbrev_ok, "bad": abbrev_bad, "examples": abbrev_ex},
    "notation_pairs_top": [(a, b, v) for (a, b), v in notation_pairs.most_common(150)],
    "notation_pairs_distinct": len(notation_pairs),
    "notation_pairs_rare_sample": rare[:120],
    "hidden_by_role": {f: dict(v) for f, v in hidden_role.items()},
    "shown_by_role": {f: dict(v) for f, v in shown_role.items()},
    "renders_with_hidden_noninstance": dict(renders_hidden_nonaux),
    "hidden_examples": {f"{a}|{b}": v for (a, b), v in hidden_examples.items()},
    "span_not_in_type": {f"{a}|{b}": v for (a, b), v in span_not_in_type.items()},
    "span_not_in_type_examples": span_not_in_type_ex,
    "internal_spans": {f"{a}|{b}": v for (a, b), v in internal_spans.items()},
    "internal_span_names": internal_span_names.most_common(30),
    "internal_renders": {f"{a}|accepted={b}": v for (a, b), v in internal_renders.items()},
    "internal_examples": internal_ex,
    "flags_by_level": {f"{a}|L{b}": dict(v) for (a, b), v in sorted(flags_by.items())},
    "gap_renders": {f"{a}|L{b}": v for (a, b), v in sorted(gap_renders.items())},
    "gap_examples": gap_ex,
    "peak_rss_mb": rss_mb(),
}
json.dump(out, open(OUT / "census2.json", "w"), ensure_ascii=False, indent=1)
print("renders", n, "peak MB", rss_mb())
