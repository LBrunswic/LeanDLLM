"""Save a lane's report that the harness refused to let the subagent write: the text after the
'# FULL REPORT' marker line in the subagent's LAST assistant message, verbatim.
python extract_report.py <transcript.jsonl> <out.md>"""
import json, sys
last = None
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        o = json.loads(line)
    except ValueError:
        continue
    msg = o.get("message") or {}
    if (o.get("type") == "assistant" or msg.get("role") == "assistant"):
        content = msg.get("content")
        # an assistant text block, or the hand-back tool call's `message` input
        texts = ([c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"] +
                 [str((c.get("input") or {}).get("message", "")) for c in content
                  if isinstance(c, dict) and c.get("type") == "tool_use"]) \
            if isinstance(content, list) else [content] if isinstance(content, str) else []
        t = "\n".join(x for x in texts if x)
        if any(l.startswith("# FULL REPORT") for l in t.split("\n")):     # a marker LINE, not a mention
            last = t
if last is None:
    sys.exit("no message with a '# FULL REPORT' marker")
lines = last.split("\n")
k = next(i for i, l in enumerate(lines) if l.startswith("# FULL REPORT"))
body = "\n".join(lines[k + 1:]).lstrip("\n")
open(sys.argv[2], "w", encoding="utf-8").write(body.rstrip("\n") + "\n")
print(len(body), "chars;", body.split("\n", 1)[0][:100])
