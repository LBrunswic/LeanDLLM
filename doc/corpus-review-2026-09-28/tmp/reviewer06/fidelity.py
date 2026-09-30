"""Reviewer 06 helper: is the decoded stream equal to the source up to pointer substitution?

For target and proof, turn the model view into a regex in which each ⟦Pj⟧ is a capture group of
identifier characters and everything else is literal (whitespace in the target is flexible, since
the target's wrapping is flattened), match it against the source, and print what each pointer
covered, whether that text is a written form of deps[j] (a dot-suffix of the full name), and the
first point of divergence if the match fails. Read-only.
"""
import json, re, sys

D = "/data/scmd/scratch/v5c-review/dossiers"
IDENT = r"([^\s()\[\]{}⟨⟩,:;@`]+?)"

def build(view, flexible_ws):
    parts, pos, js = [], 0, []
    for m in re.finditer(r"⟦P(\d+)⟧", view):
        lit = view[pos:m.start()]
        parts.append(esc(lit, flexible_ws))
        parts.append(IDENT)
        js.append(int(m.group(1)))
        pos = m.end()
    parts.append(esc(view[pos:], flexible_ws))
    return "".join(parts), js

def esc(s, flexible_ws):
    if not flexible_ws:
        return re.escape(s)
    return r"\s*".join(re.escape(tok) if tok else "" for tok in re.split(r"(\s+)", s) if not tok.isspace()) if s.strip() else (r"\s*" if s else "")

def divergence(a, b):
    n = min(len(a), len(b))
    for k in range(n):
        if a[k] != b[k]:
            return k
    return n

def main():
  for arg in sys.argv[1:]:
      i = int(arg)
      d = json.load(open(f"{D}/row_{i}.json"))
      deps = [s["premise"] for s in d["slots"]]
      print(f"=== row {i} {d['decl']}")
      for name, view, src, flex in (("target", d["target_model_view"], d["stmt_source"] or "", True),
                                    ("proof", d["proof_model_view"], d["proof_source"] or "", False)):
          pat, js = build(view, flex)
          if name == "target":
              # the target drops attributes/keyword/written name and prefixes the full name: match the tail
              m = re.search(pat.split(re.escape(d["decl"]), 1)[-1] + r"\s*$", src, re.S) if view.startswith(d["decl"]) else None
              if m is None:
                  m = re.search(pat + r"\s*$", src, re.S)
          else:
              m = re.fullmatch(pat, src, re.S)
          if m is None:
              # show the first divergence of the pointer-free parts
              plain_v = re.sub(r"⟦P\d+⟧", "\x00", view)
              k = divergence(plain_v, src)
              print(f"  {name}: NO MATCH (view vs source first differ near char {k}):")
              print("    view:", repr(view[max(0, k-60):k+60]))
              print("    src :", repr(src[max(0, k-60):k+60]))
              continue
          bad = []
          for g, j in enumerate(js, start=1):
              txt = m.group(g)
              full = deps[j] if j < len(deps) else "?"
              ok = full == txt or full.endswith("." + txt) or txt.split(".")[-1] == full.split(".")[-1]
              if not ok:
                  bad.append((j, txt, full))
          print(f"  {name}: MATCH, {len(js)} pointer occurrences; suspicious: {bad}")


if __name__ == '__main__':
    main()
