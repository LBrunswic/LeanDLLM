"""All defeq_inst renders matching subject_loss.py's pattern, with the conclusion text, for hand
classification. Writes out/subject_loss_list.tsv."""
import json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import OUT, Names, constproj, renders
N = Names(); C = constproj()
PAT = re.compile(json.load(open(OUT / "subject_loss.json"))["pattern"])
with open(OUT / "subject_loss_list.tsv", "w") as fh:
    for r in renders():
        if r["status"] != "defeq_inst" or not PAT.search(r["text"]):
            continue
        t = r["text"]
        # conclusion: after the last top-level " :\n" or ": " heuristic — print the last 220 chars
        fh.write(f"{r['c']}\t{r['form']}\tL{r['level']}\t{N.user_joined(C['name'][r['c']])}\t{' '.join(t.split())[-230:]}\n")
