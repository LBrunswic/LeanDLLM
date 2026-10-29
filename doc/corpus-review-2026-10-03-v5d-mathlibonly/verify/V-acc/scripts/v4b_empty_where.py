# V-acc v4b: own-bound instance-command rows whose body is an empty `where` (no proof text at all).
import json, re
A = [json.loads(l) for l in open("/data/scmd/scratch/v5d/ml-review/verify/V-acc/out/v3_authored_candidates.jsonl")]
inst = [a for a in A if a["cmd_kind"] == "instance" and a["pos"] in ("declId", "instance_kw")]
empty = [a for a in inst if a["value_text"] is not None and re.sub(r"\s+", "", a["value_text"]) == "where"]
print("instance own-bound", len(inst), "| empty where", len(empty), [a["name"] for a in empty[:6]])
