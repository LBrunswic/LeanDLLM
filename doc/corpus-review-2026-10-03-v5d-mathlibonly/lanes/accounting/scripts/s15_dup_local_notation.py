"""s15 — files that define the same NULLARY `local notation "tok" => rhs` token more than once with
different right-hand sides (Elab.lean:1241 looks a written-out notation up by its token text alone),
and how many ok/refused rows of those files carry written-out notation (row_refs) or the tag."""
import collections, json, re
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
pat = re.compile(r'^\s*(?:[^\n]*\bin\s+)?local\s+notation(?::\d+)?\s+"([^"]+)"\s*=>\s*(.+)$', re.M)
files = {}
for p in sorted((REL / "text/src").glob("*.lean")):
    s = p.read_text()
    defs = collections.defaultdict(set)
    for m in pat.finditer(s):
        defs[m.group(1)].add(m.group(2).strip())
    multi = {t: sorted(v) for t, v in defs.items() if len(v) > 1}
    if multi:
        files[p.name[:-5]] = multi
rows = collections.Counter()
for line in open(REL / "text/rows.jsonl", "rb"):
    t = json.loads(line)
    if t["module"] in files:
        rows[(t["status"], "row_refs" in t)] += 1
out = {"n_files_with_redefined_nullary_local_notation": len(files),
       "examples": dict(list(files.items())[:12]),
       "rows_in_those_files_by_status_and_written_out": {f"{s}|written_out={w}": v for (s, w), v in rows.items()}}
(OUT / "s15_dup_local_notation.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out, indent=1, ensure_ascii=False)[:4000])
