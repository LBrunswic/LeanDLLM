"""Build the hand-review dossiers for corpus_v5c: 200 rows, stratified by atlas ROLE, seed 20260928.

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 \
        ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/build_dossiers.py

Analysis, not evidence. Joins each sampled shard row to (a) its own record by decl_ord (the build's
join), (b) its deps list by (module, name) from deps_ilean_v5c.jsonl (the build's key), and (c) each
dep's type record with the build's semantics (`premise_universe`: FIRST record carrying a pp_type
wins), or the hypothesis bank when no record has one.
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer
from scmd.tok.artifacts import ARTIFACTS, tokenizer_id
from scmd.tok.corpus import load_deps_by_module

SHARD = Path("/data/scmd/shards/corpus_v5c")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
BANK = Path("/data/scmd/data/v5c/bank_merged_v5c.jsonl")
OUT = Path("/data/scmd/scratch/v5c-review")
SEED = 20260928
ALLOC = {5: 60, 2: 60, 1: 30, 3: 25, 4: 25}
ROLE_NAMES = {1: "solution (FLT/P2M flagship)", 2: "solution_helper (local lemma in a P2M solution file)",
              3: "theorem_shim (FLT Theorems.*)", 4: "definition_support (FLT Definitions.*)",
              5: "library (mathlib)"}
ATLAS_COLS = ["library", "module", "keyword", "role", "theory", "topic", "subject", "split_file",
              "split_temporal", "split_novel_premises", "is_degenerate", "row_dup_rank", "n_premises",
              "n_gold_unpointed", "n_literal_outside_base", "n_resolved_outside_base",
              "n_thm_outside_base", "n_deps", "proof_len", "target_len", "sum_premise_len",
              "max_premise_len", "type_truncated", "n_tactics", "has_tactic_proof", "is_private",
              "n_rows_same_name", "proof_lines", "stmt_chars", "proof_chars"]

atlas = json.load(open(SHARD / "atlas.json"))
z = np.load(SHARD / "atlas.npz")
tables = atlas["tables"]
rng = np.random.default_rng(SEED)
sample = []
for role, n in ALLOC.items():
    idx = np.flatnonzero(z["role"] == role)
    sample += sorted(int(x) for x in rng.choice(idx, size=n, replace=False))
print("sampled", len(sample), flush=True)

reader = ShardReader(SHARD, check_geometry=False)
V = reader.manifest.geometry.vocab_size
LP_REST = reader.manifest.geometry.lp - reader.manifest.geometry.name_lp
key = next(k for k in ARTIFACTS if k != "legacy" and tokenizer_id(k) == reader.manifest.tokenizer_id)
tok = PureTokenizer.from_artifact(key)
ords = reader.decl_ords()

def atlas_row(i):
    out = {}
    for c in ATLAS_COLS:
        v = z[c][i].item()
        out[c] = tables[c][v] if c in tables else v
    return out

want_ord = {int(ords[i]): i for i in sample}
rec_of_row, dep_names = {}, set()
# pass 1 over records: the sampled rows' own records (by ordinal)
ordinal = 0
with RECORDS.open("r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            if ordinal in want_ord:
                rec_of_row[want_ord[ordinal]] = d
            ordinal += 1
print("records joined", len(rec_of_row), flush=True)

deps_by_key = load_deps_by_module(DEPS)
deps_of_row = {}
for i in sample:
    r = rec_of_row[i]
    deps_of_row[i] = list(deps_by_key.get((str(r.get("module") or ""), r["full_name"]), ()))
    dep_names.update(deps_of_row[i])
del deps_by_key
print("dep names", len(dep_names), flush=True)

# pass 2: the deps' type records, build semantics = FIRST record carrying pp_type; plus every home
first, homes = {}, defaultdict(list)
with RECORDS.open("r", encoding="utf-8") as fh:
    for line in fh:
        if not any(n in line for n in ()):  # placeholder: no cheap prefilter on names
            pass
        for d in (json.loads(line).get("decls") or ()):
            n = d.get("full_name")
            if n in dep_names:
                homes[n].append(d.get("module"))
                if n not in first and d.get("pp_type"):
                    first[n] = d
bank = {}
with BANK.open("r", encoding="utf-8") as fh:
    for line in fh:
        try:
            ch = json.loads(line)
        except json.JSONDecodeError:
            continue
        for r in ch.get("rows", ()):
            if r.get("name") in dep_names and r.get("hyp_type"):
                bank.setdefault(r["name"], r["hyp_type"])
print("dep records", len(first), "bank", len(bank), flush=True)

def dec(ids, names=None):
    """Codec-level join, then ONE layout decode: `PureTokenizer.decode` per run would drop each run's
    leading space (GAP-M4-003) and show `⟦P0⟧basis_tl` where the stream holds `▁ <P0> ▁basis_tl`."""
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run:
                parts.append(tok.decode_codec(run)); run = []
            j = x - V
            parts.append(f"⟦P{j}⟧" if names is None else f"⟦P{j}={names[j] if j < len(names) else '?'}⟧")
        else:
            run.append(x)
    if run:
        parts.append(tok.decode_codec(run))
    return tok.codec.decode("".join(parts))

def fence(s):
    return "```lean\n" + s + "\n```"

index = []
for i in sample:
    ex = reader.example(i)
    r = rec_of_row[i]
    deps = deps_of_row[i]
    a = atlas_row(i)
    pointed_t = sorted({int(x) - V for x in ex["target"] if int(x) >= V})
    pointed_p = sorted({int(x) - V for x in ex["proof"] if int(x) >= V})
    slots = []
    for j, p in enumerate(ex["premises"]):
        d = deps[j] if j < len(deps) else None
        fr = first.get(d)
        slots.append({
            "j": j, "premise": d, "slot_text": dec(p), "slot_tokens": len(p),
            "truncated_at_lp": len(p) >= LP_REST,
            "pointed_by": ("target" if j in pointed_t else "") + ("+proof" if j in pointed_p else ""),
            "type_source": ("record" if fr else ("bank" if d in bank else "NONE")),
            "premise_module": fr.get("module") if fr else None,
            "premise_keyword": fr.get("keyword") if fr else None,
            "premise_stmt_source": (fr.get("stmt_source") or "")[:1500] if fr else None,
            "premise_pp_type": (fr.get("pp_type") or "")[:800] if fr else None,
            "premise_bank_type": bank.get(d, "")[:800] if not fr else None,
            "n_records_with_this_name": len(homes.get(d, [])),
            "homes": sorted(set(m for m in homes.get(d, []) if m))[:6],
        })
    row = {
        "row": i, "decl": ex["decl"], "decl_ord": ex["decl_ord"], "role": ROLE_NAMES[a["role"]],
        "atlas": a, "n_deps": len(deps), "n_slots": len(ex["premises"]),
        "deps_match_slots": len(deps) == len(ex["premises"]),
        "target_model_view": dec(ex["target"]), "target_annotated": dec(ex["target"], deps),
        "proof_model_view": dec(ex["proof"]), "proof_annotated": dec(ex["proof"], deps),
        "target_tokens": len(ex["target"]), "proof_tokens": len(ex["proof"]),
        "n_tactic_spans": 0 if ex["spans"] is None else len(ex["spans"]),
        "pointed_by_target": pointed_t, "pointed_by_proof": pointed_p,
        "unpointed_slots": [j for j in range(len(ex["premises"])) if j not in pointed_t and j not in pointed_p],
        "source": {k: r.get(k) for k in ("full_name", "source_name", "module", "file", "keyword",
                                         "decl_start", "decl_end", "opens", "prefix_source",
                                         "is_private", "is_thm")},
        "stmt_source": r.get("stmt_source"), "proof_source": r.get("proof_source"),
        "pp_type": (r.get("pp_type") or "")[:3000],
        "slots": slots,
    }
    (OUT / "dossiers" / f"row_{i}.json").write_text(json.dumps(row, ensure_ascii=False, indent=1))
    md = [f"# corpus_v5c row {i} — `{ex['decl']}`", "",
          f"- **role:** {row['role']} · **library:** {a['library']} · **keyword:** {a['keyword']} · **module:** `{a['module']}`",
          f"- **source file:** `{r.get('file')}` lines {r.get('decl_start')}–{r.get('decl_end')} · opens: {r.get('opens')} · prefix_source: `{(r.get('prefix_source') or '')[:200]}`",
          f"- **splits:** file={'HELD-OUT' if a['split_file'] else 'train'} · temporal={'HELD-OUT' if a['split_temporal'] else 'train'} · novel_premises={'HELD-OUT' if a['split_novel_premises'] else 'train'}",
          f"- **atlas:** " + ", ".join(f"{k}={a[k]}" for k in ATLAS_COLS if k not in ('library', 'module', 'keyword', 'role', 'split_file', 'split_temporal', 'split_novel_premises')),
          f"- **shape:** target {row['target_tokens']} tok · proof {row['proof_tokens']} tok · {row['n_slots']} slots (deps list {row['n_deps']}; match={row['deps_match_slots']}) · tactic spans {row['n_tactic_spans']}",
          f"- **pointers:** target→{pointed_t} · proof→{pointed_p} · unpointed slots {row['unpointed_slots']}",
          "", "## 1. What the model reads — TARGET (⟦Pj⟧ = pointer to slot j)", fence(row["target_model_view"]),
          "", "## 2. What the model must write — PROOF (⟦Pj⟧ = pointer to slot j)", fence(row["proof_model_view"]),
          "", "## 3. Same two streams with the hidden premise names filled in (⟦Pj=Name⟧) — for checking only", "TARGET:", fence(row["target_annotated"]), "PROOF:", fence(row["proof_annotated"]),
          "", "## 4. BASE — the gold slots, in deps order (the model sees `<random name> <slot text>`; distractors are added at assembly time and are NOT in the shard)"]
    for s in slots:
        md += [f"### slot {s['j']} — hidden name `{s['premise']}` · pointed by: {s['pointed_by'] or 'NOTHING'} · {s['slot_tokens']} tok{' · TRUNCATED at Lp' if s['truncated_at_lp'] else ''} · type from {s['type_source']} · premise keyword {s['premise_keyword']} · module `{s['premise_module']}` · {s['n_records_with_this_name']} record(s) carry this name {s['homes']}",
               "slot text as shown:", fence(s["slot_text"])]
        if s["premise_stmt_source"] is not None:
            md += ["premise's own source (the record the build rendered from — first record carrying pp_type):", fence(s["premise_stmt_source"])]
        elif s["premise_bank_type"]:
            md += ["premise's bank type (verified binder type):", fence(s["premise_bank_type"])]
    md += ["", "## 5. The original source (records.jsonl)", "stmt_source:", fence(r.get("stmt_source") or ""),
           "proof_source:", fence(r.get("proof_source") or ""), "pp_type (elaborator's type):", fence((r.get("pp_type") or "")[:3000])]
    (OUT / "dossiers" / f"row_{i}.md").write_text("\n".join(md))
    index.append({"row": i, "decl": ex["decl"], "role": a["role"], "library": a["library"]})

# batches: written separately (10 size-balanced batches, LPT over dossier size) — see README
(OUT / "sample.json").write_text(json.dumps({"seed": SEED, "alloc": ALLOC, "corpus_id": reader.manifest.corpus_id,
                                              "rows": index}, indent=1))
print("done", len(index))
