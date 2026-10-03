"""Build lanes/hand-b/rows.jsonl from the hand judgments (judged.jsonl) plus each dossier's fields.
Each line: row_id, name, module, status, check, render (form/level/status), and the four verdict objects
statement / proof / references / row = {"verdict", "why"[, "text"]}; `text` (the exact offending text) is
attached to every `defect`. Refused rows also carry `refusal` = {"verdict", "why"}; `span_gaps` notes
statement references with no span (not graded, see report)."""
import json, re
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
LANE = ROOT / "lanes/hand-b"
J = {o["id"]: o for o in map(json.loads, open(LANE / "judged.jsonl"))}
# consistency: tactic-macro synthetic references are graded `minor` everywhere (see report §grading)
J[224561]["references"] = ["minor", J[224561]["references"][1]]
EXCERPT = {
    (166293, "proof"): lambda p: "\n".join(l for l in p.split("\n") if "split_ifs at h₂ with h" in l or "Ne.symm h," in l),
    (226372, "proof"): lambda p: p,
    (176415, "row"): lambda p: p,
    (224561, "row"): lambda p: p,
}
order = json.load(open(ROOT / "sample.json"))["hand-b"]
out = []
for r in order:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    o = J[r]
    st = j.get("statement") or {}
    line = {"row_id": r, "name": j["name"], "module": j["module"], "status": j["status"], "check": j["check"],
            "render": {"form": st.get("form"), "level": st.get("level"), "status": st.get("status")}}
    if "refusal" in o:
        line["refusal"] = {"verdict": o["refusal"][0], "why": o["refusal"][1]}
    for f in ("statement", "proof", "references", "row"):
        v, why = o[f]
        obj = {"verdict": v, "why": why}
        if v == "defect":
            if (r, f) in EXCERPT:
                obj["text"] = EXCERPT[(r, f)](j.get("proof") or "")
            elif f == "statement":
                obj["text"] = st.get("text") or "(no text: " + (st.get("err") or st.get("status") or "none") + ")"
            elif f == "references":
                obj["text"] = (j.get("proof") or "")[:200]
        line[f] = obj
    if "span_gaps" in o:
        line["span_gaps"] = o["span_gaps"]
    out.append(line)
with open(LANE / "rows.jsonl", "w") as fh:
    for l in out:
        fh.write(json.dumps(l, ensure_ascii=False) + "\n")
print(len(out), "rows written")
