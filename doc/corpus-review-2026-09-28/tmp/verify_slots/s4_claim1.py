"""verify_slots — CLAIM 1: comments whose marker the slot renderer ate.

Mechanism test, from the SOURCE side, with my own head lexer (not strip_attributes, not any reviewer's
first-word heuristic): walk the head of each premise's stmt_source as Lean's lexer would — doc comments
`/-- -/` (nested), attributes `@[…]` (bracket-matched, strings and comments skipped), line comments
`--…\n`, block comments `/- -/` (nested). strip_attributes (scmd/lean/verify.py:124-156) removes only
doc comments and attributes, so a premise is EATEN iff the first head element that is not a doc
comment or an attribute is a line or block comment: that comment's first whitespace token is then
dropped by _from_source (scmd/data/premise.py:152-155) as if it were the written name.

Then, from the SHARD side: the decoded slot must begin with the comment's words (checked, not assumed),
and the Article 13 instrument (comment_spans, verbatim from corpus/constitution@463377e) is run on the
text the audit decodes, to count which eaten slots it can and cannot see. Also re-derives the audit's
committed slot figure (21,829 occ / 411 distinct token sequences) and the corrected one.
"""
import json, pickle, random, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

T0 = time.time()
WT = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
sys.path.insert(0, WT); sys.path.insert(0, str(OUT))
from scmd.tok.pure import PureTokenizer   # noqa: E402
from audit_lexer import comment_spans      # noqa: E402

idx = np.load(OUT / "idx.npz")
name_id, row_of_slot, occ = idx["name_id"], idx["row_of_slot"], idx["occ"]
meta = pickle.load(open(OUT / "names.pkl", "rb")); names = meta["names"]
rx = pickle.load(open(OUT / "records_extract.pkl", "rb")); prem = rx["prem"]
rt = pickle.load(open(OUT / "render_txt.pkl", "rb")); shard_txt = rt["shard_txt"]
ren = np.load(OUT / "render.npz"); srcs = ren["srcs"]
tok = PureTokenizer.from_artifact("ms16k")
N = len(names)


def block_end(s, i):
    """End of a (nesting) block comment opening at i."""
    depth, j, n = 1, i + 2, len(s)
    while j < n and depth:
        if s.startswith("/-", j):
            depth += 1; j += 2
        elif s.startswith("-/", j):
            depth -= 1; j += 2
        else:
            j += 1
    return j


def attr_end(s, i):
    depth, k, n = 0, i + 1, len(s)
    while k < n:
        c = s[k]
        if c == '"':
            k += 1
            while k < n and s[k] != '"':
                k += 2 if s[k] == "\\" else 1
        elif s.startswith("/-", k):
            k = block_end(s, k); continue
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return k + 1
        k += 1
    return n


def head(s):
    """[(kind, start, end)] for the head of a declaration, up to its first code token."""
    out, i, n = [], 0, len(s)
    while True:
        while i < n and s[i].isspace():
            i += 1
        if i >= n:
            return out
        if s.startswith("/--", i):
            j = block_end(s, i); out.append(("doc", i, j)); i = j
        elif s.startswith("/-", i):
            j = block_end(s, i); out.append(("block", i, j)); i = j
        elif s.startswith("--", i):
            j = s.find("\n", i); j = n if j < 0 else j; out.append(("line", i, j)); i = j
        elif s.startswith("@[", i):
            j = attr_end(s, i); out.append(("attr", i, j)); i = j
        else:
            out.append(("code", i, None)); return out


eaten = np.zeros(N, dtype=np.int8)       # 1 line, 2 block
prefix_ok = np.zeros(N, dtype=np.int8)   # shard slot begins with the comment's words
marker_left = np.zeros(N, dtype=np.int8)
audit_hit = np.zeros(N, dtype=bool)
comment_after_keyword = np.zeros(N, dtype=bool)  # a comment AFTER the code starts (marker kept)
info = {}
for nid in range(N):
    txt = shard_txt[nid]
    audit_txt = tok.codec.decode(txt)          # what the audit's _decode feeds comment_spans
    audit_hit[nid] = bool(comment_spans(audit_txt))
    rec = prem.get(names[nid]) if srcs[nid] == 0 else None
    if rec is None:
        continue
    s = rec["stmt_source"] or ""
    h = head(s)
    first = next((e for e in h if e[0] not in ("doc", "attr")), None)
    if first is not None and first[0] in ("line", "block"):
        eaten[nid] = 1 if first[0] == "line" else 2
        body = s[first[1]:first[2]]
        words = body.split()
        # _from_source drops the first whitespace token (or up to a binder opener); the slot then
        # starts with the rest of the comment. Check the next 1-3 words appear at the slot's head.
        want = " ".join(words[1:4]) if len(words) > 1 else ""
        got = " ".join(txt.split())
        prefix_ok[nid] = 1 if (want and got.startswith(want)) or (not want) else 0
        marker_left[nid] = int("--" in txt or "/-" in txt)
        info[nid] = {"comment": body[:200], "kind": first[0]}
    elif first is not None and first[0] == "code":
        # comment inside the signature, after the head: marker survives (visible to the audit)
        rest_src = s[first[1]:]
        if "--" in rest_src or "/-" in rest_src:
            comment_after_keyword[nid] = True

E = eaten > 0
print("eaten distinct premises", int(E.sum()), "line", int((eaten == 1).sum()), "block", int((eaten == 2).sum()),
      "prefix_ok", int(prefix_ok[E].sum()), f"{time.time()-T0:.0f}s", flush=True)

occ_mask = lambda m: int(occ[m].sum())
slot_flag = lambda m: m[name_id]
def rows_of(m):
    return int(len(np.unique(row_of_slot[slot_flag(m)])))

# the audit's own figure, re-derived
aud_occ = occ_mask(audit_hit)
aud_distinct_seq = len({shard_txt[i] for i in np.flatnonzero(audit_hit)})
aud_rows = rows_of(audit_hit)
# eaten and invisible to the audit
inv = E & ~audit_hit
vis = E & audit_hit
corr = audit_hit | E
res = {
    "audit_reproduced": {"slot_occurrences": aud_occ, "distinct_token_sequences": aud_distinct_seq,
                          "distinct_premises": int(audit_hit.sum()), "rows_with_slot_comment": aud_rows},
    "eaten": {"distinct_premises": int(E.sum()), "line": int((eaten == 1).sum()), "block": int((eaten == 2).sum()),
              "slot_occurrences": occ_mask(E), "rows": rows_of(E),
              "shard_slot_starts_with_comment_words": int(prefix_ok[E].sum()),
              "with_a_marker_left_in_slot": {"premises": int((E & (marker_left > 0)).sum()), "occ": occ_mask(E & (marker_left > 0))},
              "no_marker_left": {"premises": int((E & (marker_left == 0)).sum()), "occ": occ_mask(E & (marker_left == 0))},
              "invisible_to_audit": {"premises": int(inv.sum()), "occ": occ_mask(inv), "rows": rows_of(inv)},
              "visible_to_audit": {"premises": int(vis.sum()), "occ": occ_mask(vis)}},
    "corrected_article13_slot": {"slot_occurrences": occ_mask(corr), "distinct_premises": int(corr.sum()),
                                  "distinct_token_sequences": len({shard_txt[i] for i in np.flatnonzero(corr)}),
                                  "rows_with_slot_comment": rows_of(corr)},
    "comment_after_head_in_record_source": {"premises": int(comment_after_keyword.sum()),
                                             "occ": occ_mask(comment_after_keyword)},
}

# reviewer 01's detector, reimplemented from its docstring: slot rest whose first word is a letter-word
DECL = {"def", "abbrev", "noncomputable", "lemma", "theorem", "instance", "local", "scoped", "private",
        "protected", "nonrec", "partial", "unsafe", "irreducible_def", "structure", "class", "inductive",
        "opaque", "axiom", "alias", "where", "example", "macro", "syntax", "notation", "elab"}
r01 = np.zeros(N, dtype=bool)
for nid in range(N):
    t = shard_txt[nid].lstrip()
    if t and (t[0].isalpha() or t[0] == "_"):
        w = t.split()[0]
        if w not in DECL:
            r01[nid] = True
r01_nomark = r01 & np.array(["--" not in shard_txt[i] and "/-" not in shard_txt[i] for i in range(N)])
res["reviewer01_detector_reimplemented"] = {
    "occ": occ_mask(r01), "rows": rows_of(r01), "distinct_premises": int(r01.sum()),
    "occ_no_marker_left": occ_mask(r01_nomark),
    "precision_vs_mechanism_occ": round(occ_mask(r01 & E) / max(1, occ_mask(r01)), 4),
    "precision_vs_mechanism_premises": round(int((r01 & E).sum()) / max(1, int(r01.sum())), 4),
    "recall_of_mechanism_occ": round(occ_mask(r01 & E) / max(1, occ_mask(E)), 4),
    "flagged_not_eaten_top": Counter({names[i]: int(occ[i]) for i in np.flatnonzero(r01 & ~E)}).most_common(25),
    "eaten_missed_top": Counter({names[i]: int(occ[i]) for i in np.flatnonzero(E & ~r01)}).most_common(25),
}
# first word of the eaten comment prose, to show what a first-word detector cannot see
fw = Counter()
for nid in np.flatnonzero(E):
    t = shard_txt[nid].lstrip()
    fw[(t[:1] if t else "<empty>")] += int(occ[nid])
res["eaten_first_char_of_slot_by_occ"] = fw.most_common(20)
res["eaten_top_by_occ"] = [(names[i], int(occ[i]), info[i]["kind"], info[i]["comment"][:100])
                           for i in sorted(np.flatnonzero(E), key=lambda i: -occ[i])[:30]]
bylib = Counter()
for nid in np.flatnonzero(E):
    rec = prem[names[nid]]
    bylib[(rec.get("module") or "").split(".")[0]] += 1
res["eaten_by_top_module_prefix_premises"] = bylib.most_common(10)

# seeded samples for the hand check
rng = random.Random(20260928)
flag_ids = np.flatnonzero(E)
w = occ[flag_ids].astype(np.float64); w /= w.sum()
nprng = np.random.default_rng(20260928)
by_occ = nprng.choice(flag_ids, size=20, replace=True, p=w).tolist()
uni = rng.sample(sorted(flag_ids.tolist()), 20)
def show(nid):
    rec = prem[names[nid]]
    return {"premise": names[nid], "occ": int(occ[nid]), "file": rec.get("file"), "module": rec.get("module"),
            "stmt_head": (rec["stmt_source"] or "")[:400], "slot": shard_txt[nid][:300],
            "audit_sees": bool(audit_hit[nid])}
res["sample_by_occurrence"] = [show(i) for i in by_occ]
res["sample_uniform_premises"] = [show(i) for i in uni]
# reviewer-01 flagged but not eaten: a sample to classify
nf = sorted(np.flatnonzero(r01 & ~E).tolist())
res["sample_r01_not_eaten"] = [{"premise": names[i], "occ": int(occ[i]), "src": int(srcs[i]),
                                "stmt_head": ((prem.get(names[i]) or {}).get("stmt_source") or "")[:300],
                                "slot": shard_txt[i][:200]} for i in rng.sample(nf, min(20, len(nf)))]
np.save(OUT / "claim1_eaten.npy", eaten); np.save(OUT / "claim1_audit_hit.npy", audit_hit)
json.dump(res, open(OUT / "claim1.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if not k.startswith("sample") and k not in ("eaten_top_by_occ",)},
                 indent=1, ensure_ascii=False))
print("done", f"{time.time()-T0:.0f}s")
