"""Pass E (labels lane): what does `ilean_occurrences.py` DROP as `text_mismatch`?

`scmd/lean/ilean.py:216-221` keeps a reference only if its range's text is a written form of its
constant (`written_matches`); the full run dropped 1,666,819 proof-range references that way
(occurrences.meta.json). Dropped references reach neither `deps` (BASE) nor pointers. This pass
re-reads the `.ilean` files of a random sample of modules that carry emitted corpus_v5c rows and
classifies each dropped reference inside an emitted row's proof or statement by the text it covers.

    PYTHONNOUSERSITE=1 python pass_e.py N_MODULES [seed]

Reads .ilean JSON and .lean source files only. No Lean. Analysis, not evidence.
"""
import json
import pickle
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.lean import ilean  # noqa: E402

REC = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
WS = Path("/data/scmd/lean/library-v4.33.1/flt")


def lib_root(library):
    if library == "mathlib":
        return WS / ".lake" / "packages" / "mathlib" / ".lake" / "build" / "lib" / "lean"
    return WS / ".lake" / "build" / "lib" / "lean"


IDENT = re.compile(r"^@?(?:_root_\.)?[^\s()\[\]{}⟨⟩,:;]+$")


def classify(w, const):
    if not w:
        return "empty"
    if w.isdigit():
        return "projection_by_index"            # h.1 -> And.left / Prod.fst
    if w.startswith(".") and IDENT.match(w[1:]):
        return "leading_dot_identifier"          # .inl -> Sum.inl
    if ".{" in w:
        return "universe_instantiation"          # Foo.{u}
    if "«" in w:
        return "guillemets"
    if IDENT.match(w) and any(ch.isalpha() for ch in w):
        last = const.split(".")[-1]
        wl = w.lstrip("@")
        if wl.split(".")[-1] == last:
            return "identifier_same_last_component"   # alias / export / namespace alias
        return "identifier_other"                # an identifier naming a different-looking const
    return "notation"                            # ℕ, +, ∑, ∈, ⟨, ↑, …


def main():
    n_mod = int(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20260928
    t0 = time.time()
    A = pickle.loads((TMP / "pass_a.pkl").read_bytes())
    reader = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
    emitted = set(int(x) for x in reader.decl_ords())
    lines, first = [], 0
    for off, n, mod in A["lines"]:
        if any(o in emitted for o in range(first, first + n)):
            lines.append((off, first, mod))
        first += n
    rng = random.Random(seed)
    pick = rng.sample(lines, min(n_mod, len(lines)))
    c = Counter()
    by_class_const = defaultdict(Counter)
    by_class_written = defaultdict(Counter)
    ex = defaultdict(list)
    with open(REC, "rb") as f:
        for off, first, mod in pick:
            f.seek(off)
            rec = json.loads(f.readline())
            decls = rec.get("decls") or ()
            want = [(first + k, d) for k, d in enumerate(decls) if (first + k) in emitted and d.get("proof_source")]
            if not want:
                continue
            fp = Path(want[0][1].get("file") or "")
            try:
                text = fp.read_text(encoding="utf-8")
            except OSError:
                c["file_missing"] += 1
                continue
            ip = ilean.ilean_path(rec["module"], lib_root(rec.get("library", "")))
            if not ip.is_file():
                c["ilean_missing"] += 1
                continue
            _d, usages = ilean.read_ilean(ip)
            offs = ilean.usages_as_offsets(usages, text)
            c["modules"] += 1
            for o, d in want:
                proof = d["proof_source"]
                po = int(d["char_end"]) - len(proof)
                if text[po:int(d["char_end"])] != proof:
                    c["proof_mislocated"] += 1
                    continue
                c["rows"] += 1
                regions = [("proof", po, int(d["char_end"]))]
                stmt = d.get("stmt_source") or ""
                so = text.rfind(stmt, 0, po + 1) if stmt else -1
                if so >= 0:
                    regions.append(("statement", so, so + len(stmt)))
                for where, lo, hi in regions:
                    for s, e, const in ilean.refs_in(offs, lo, hi, 0):
                        const = ilean.demangle(const)
                        w = text[s:e]
                        if ilean.written_matches(w, const):
                            c[f"{where}.kept"] += 1
                            continue
                        if where == "statement" and const == d["full_name"]:
                            continue
                        k = classify(w, const)
                        c[f"{where}.dropped"] += 1
                        c[f"{where}.dropped.{k}"] += 1
                        by_class_const[k][const] += 1
                        by_class_written[k][w] += 1
                        if len(ex[k]) < 12:
                            ex[k].append({"module": rec["module"], "decl": d["full_name"], "where": where, "written": w,
                                          "const": const, "ctx": text[max(0, s - 50):e + 30]})
    out = {"n_modules_sampled": len(pick), "seed": seed, "counts": dict(sorted(c.items())),
           "by_class_const_top": {k: v.most_common(30) for k, v in by_class_const.items()},
           "by_class_written_top": {k: v.most_common(30) for k, v in by_class_written.items()},
           "examples": ex, "elapsed_s": round(time.time() - t0, 1)}
    (TMP / f"pass_e_{n_mod}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out["counts"], indent=1))
    for k, v in out["by_class_written_top"].items():
        print(k, v[:15])
    for k, v in out["by_class_const_top"].items():
        print(k, v[:12])


if __name__ == "__main__":
    main()
