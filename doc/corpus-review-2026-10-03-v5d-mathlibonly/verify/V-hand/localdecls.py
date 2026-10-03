"""Every file-local notation-like declaration in the release's sources (text/src), by my own lexer.

For each module: strip comments (lexlean), walk lines tracking the scope stack (namespace/section/mutual
opened, `end` closes), and record every `local notation|notation3|infix|infixl|infixr|prefix|postfix|
macro|syntax|elab` command (with optional attribute / `set_option … in` / `open … in` prefixes): its
line, scope depth, whether every enclosing scope is still open at end of file, the string atoms of its
head (before the top-level `=>`), its RHS text, and its arity (identifier items in the head).
Also collects every NON-local notation atom in the sources (a token table for longest-match).
Writes localdecls.json.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from lexlean import strip_comments, idfirst, idrest

R = "/data/scmd/scratch/v5d/ml-review/release/text/src"
OPEN_SEC = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:(?:public|private|noncomputable|protected)\s+)*section\b")
OPEN_NS = re.compile(r"^namespace\s+\S")
OPEN_MUT = re.compile(r"^mutual\b")
END = re.compile(r"^end\b")
PFX = r"^[ \t]*(?:@\[[^\]\n]*\][ \t]*)?(?:(?:set_option\s+\S+\s+\S+|open\s+[^\n]*?)\s+in\s+)*"
LOCAL = re.compile(PFX + r"local\s+(notation3|notation|infixl|infixr|infix|prefix|postfix|macro_rules|macro|syntax|elab)\b", re.M)
ANYNOT = re.compile(PFX + r"(?:(?:scoped(?:\[[^\]\n]*\])?|local)\s+)?(notation3|notation|infixl|infixr|infix|prefix|postfix)\b", re.M)
STR = re.compile(r'"((?:[^"\\]|\\.)*)"')


def head_and_rhs(cmd: str):
    """split at the first `=>` at paren depth 0 outside strings"""
    depth = 0
    i = 0
    n = len(cmd)
    while i < n:
        c = cmd[i]
        if c == '"':
            j = i + 1
            while j < n and cmd[j] != '"':
                if cmd[j] == "\\":
                    j += 1
                j += 1
            i = j + 1
            continue
        if c in "([{⟨":
            depth += 1
        elif c in ")]}⟩":
            depth -= 1
        elif c == "=" and cmd[i:i + 2] == "=>" and depth == 0:
            return cmd[:i], cmd[i + 2:]
        i += 1
    return cmd, ""


def arity(kind: str, head: str) -> int:
    if kind in ("infix", "infixl", "infixr"):
        return 2
    if kind in ("prefix", "postfix"):
        return 1
    # notation / notation3 / macro / syntax: count identifier items outside strings after the keyword
    h = STR.sub(" ", head)
    h = re.sub(r":\s*\w+", " ", h)            # precedences  `:max`, `x:65`
    h = re.sub(r"\(\s*(name|priority)\s*:=[^)]*\)", " ", h)
    h = re.sub(r"^\s*(?:@\[[^\]]*\]\s*)?(?:set_option\s+\S+\s+\S+\s+in\s+)*", "", h)
    h = re.sub(r"\blocal\b|\bnotation3\b|\bnotation\b|\bmacro\b|\bsyntax\b|\belab\b", " ", h)
    toks = re.findall(r"[^\s()\[\]{},:]+", h)
    return sum(1 for t in toks if idfirst(t[0]) and t not in ("in", "open", "max", "arg", "lead", "min", "term", "prec"))


def scan(mod: str):
    src = open(f"{R}/{mod}.lean").read()
    s = strip_comments(src)
    lines = s.split("\n")
    offs = []
    o = 0
    for ln in lines:
        offs.append(o)
        o += len(ln) + 1
    # scope depth before each line (after processing the line's own open/close)
    depth_after = []
    d = 0
    for ln in lines:
        m1 = OPEN_SEC.match(ln)
        if m1:
            rest = ln[m1.end():].split()
            d += len(rest[0].split(".")) if rest and not rest[0].startswith("--") else 1
        elif OPEN_NS.match(ln):
            d += len(ln.split()[1].split("."))
        elif OPEN_MUT.match(ln):
            d += 1
        elif END.match(ln):
            rest = ln.split()[1:]
            d -= len(rest[0].split(".")) if rest else 1
        depth_after.append(d)
    # suffix minimum of depth
    suf = [0] * len(lines)
    m = 10 ** 9
    for i in range(len(lines) - 1, -1, -1):
        m = min(m, depth_after[i])
        suf[i] = m
    decls = []
    for mt in LOCAL.finditer(s):
        start = mt.start()
        line = s.count("\n", 0, start)
        # command extent: to the next line starting at column 0 with a non-space char
        k = line + 1
        while k < len(lines) and (lines[k] == "" or lines[k][0] in " \t"):
            k += 1
        end = offs[k] if k < len(lines) else len(s)
        cmd = s[start:end]
        kind = mt.group(1)
        head, rhs = head_and_rhs(cmd)
        atoms = [a for a in STR.findall(head)]
        dd = depth_after[line]
        decls.append({"line": line + 1, "off": start, "kind": kind, "atoms": [a.strip() for a in atoms],
                      "atoms_raw": atoms, "arity": arity(kind, head), "rhs": rhs.strip()[:300],
                      "head": head.strip()[:300], "depth": dd,
                      "visible_at_eof": suf[line] >= dd if line + 1 < len(lines) else True})
    globals_ = []
    for mt in ANYNOT.finditer(s):
        line = s.count("\n", 0, mt.start())
        k = line + 1
        while k < len(lines) and (lines[k] == "" or lines[k][0] in " \t"):
            k += 1
        end = offs[k] if k < len(lines) else len(s)
        head, _ = head_and_rhs(s[mt.start():end])
        if re.match(PFX + r"local\b", s[mt.start():end]):
            continue
        globals_.extend(a.strip() for a in STR.findall(head))
    return decls, globals_, depth_after[-1] if depth_after else 0


def main():
    out = {}
    table = set()
    eof_depth = {}
    for fn in sorted(os.listdir(R)):
        mod = fn[:-len(".lean")]
        decls, g, d = scan(mod)
        table.update(x for x in g if x)
        eof_depth[mod] = d
        if decls:
            out[mod] = decls
    json.dump({"decls": out, "global_atoms": sorted(table), "eof_depth": eof_depth},
              open(os.path.join(os.path.dirname(__file__), "localdecls.json"), "w"), ensure_ascii=False)
    import collections
    n = sum(len(v) for v in out.values())
    print("modules with local decls:", len(out), "decls:", n)
    print(collections.Counter(d["kind"] for v in out.values() for d in v))
    print("visible at eof:", collections.Counter((d["kind"], d["visible_at_eof"]) for v in out.values() for d in v))
    print("eof depth != 0 modules:", sum(1 for v in eof_depth.values() if v != 0),
          collections.Counter(eof_depth.values()))
    print("global atoms:", len(table))


if __name__ == "__main__":
    main()
