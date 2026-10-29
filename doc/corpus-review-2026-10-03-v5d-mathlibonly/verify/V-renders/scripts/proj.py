"""V-renders: my own projection of names.jsonl + constants.jsonl (no reader helpers).

Writes out/consts.pkl: per const_id lists of
  plain   - joined components, private prefix stripped (what pp.privateNames false prints), unescaped
  disp    - the same with MY OWN Lean Name.toString escaping («» around a non-identifier component)
  full    - joined components, unstripped
  kind, role, flags (dict of bools packed as int), type, value, module, zone, parent_name (name id of parent)
and name ids (name), plus per-constant number of components.
"""
import json, pickle, sys, collections
from array import array

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"


# Lean 4 Init/Meta: isLetterLike / isSubScriptAlnum / isIdFirst / isIdRest (written from Lean's source)
def letterlike(v):
    return ((0x3B1 <= v <= 0x3C9 and v != 0x3BB) or (0x391 <= v <= 0x3A9 and v not in (0x3A0, 0x3A3))
            or (0x3CA <= v <= 0x3FB) or (0x1F00 <= v <= 0x1FFE) or (0x2100 <= v <= 0x214F)
            or (0x1D49C <= v <= 0x1D59F))


def subalnum(v):
    return (0x2080 <= v <= 0x2089) or (0x2090 <= v <= 0x209C) or (0x1D62 <= v <= 0x1D6A)


def idfirst(ch):
    v = ord(ch)
    return (ch.isascii() and ch.isalpha()) or ch == "_" or letterlike(v)


def idrest(ch):
    v = ord(ch)
    return ((ch.isascii() and ch.isalnum()) or ch in "_'!?" or letterlike(v) or subalnum(v))


def esc(p):
    if p and idfirst(p[0]) and all(idrest(c) for c in p[1:]):
        return p
    return "«" + p + "»"


def main():
    parent = array("l", [0])
    kindb = bytearray(b"\0")
    part = [None]
    with open(f"{REL}/names.jsonl", encoding="utf-8") as fh:
        for line in fh:
            p, k, s = json.loads(line)[:3]
            parent.append(p)
            kindb.append(1 if k == "s" else 2)
            part.append(s)
    print("names", len(part) - 1, file=sys.stderr)

    def comps(i):
        out = []
        while i:
            out.append((kindb[i], part[i]))
            i = parent[i]
        out.reverse()
        return out

    P = collections.defaultdict(list)
    keysets = collections.Counter()
    kinds = collections.Counter()
    roles = collections.Counter()
    modules = {}
    FL = ["is_aux_recursor", "is_class", "is_instance", "is_internal", "is_matcher", "is_no_confusion",
          "is_projection", "is_prop_type", "is_reserved", "has_value", "private", "protected"]
    with open(f"{REL}/constants.jsonl", encoding="utf-8") as fh:
        for ln, line in enumerate(fh):
            c = json.loads(line)
            assert c["id"] == ln
            keysets[tuple(sorted(c))] += 1
            cs = comps(c["name"])
            full = ".".join(str(x[1]) for x in cs)
            u = cs
            if cs and cs[0] == (1, "_private"):
                k = next((j for j, x in enumerate(cs) if x[0] == 2), None)
                if k is not None:
                    u = cs[k + 1:]
            plain = ".".join(str(x[1]) for x in u)
            disp = ".".join(esc(x[1]) if x[0] == 1 else str(x[1]) for x in u)
            P["full"].append(full)
            P["plain"].append(plain)
            P["disp"].append(disp)
            P["ncomp"].append(len(cs))
            P["name"].append(c["name"])
            P["parent_name"].append(parent[c["name"]])
            P["kind"].append(c["kind"])
            P["role"].append(c["role"])
            kinds[c["kind"]] += 1
            roles[c["role"]] += 1
            f = 0
            for b, key in enumerate(FL):
                if c.get(key):
                    f |= 1 << b
            P["flags"].append(f)
            P["type"].append(c["type"])
            P["value"].append(c["value"])
            m = modules.setdefault(c["module"], len(modules))
            P["module"].append(m)
            P["zone"].append(c["zone"])
            P["nlparams"].append(len(c["lparams"]))
            P["lparams"].append(tuple(".".join(str(x[1]) for x in comps(l)) for l in c["lparams"]))
    P = dict(P)
    P["FL"] = FL
    P["modules"] = list(modules)
    with open(f"{OUT}/consts.pkl", "wb") as fh:
        pickle.dump(P, fh, protocol=5)
    json.dump({"n_consts": len(P["kind"]), "keysets": {"|".join(k): v for k, v in keysets.items()},
               "kinds": kinds, "roles": roles},
              open(f"{OUT}/proj_summary.json", "w"), indent=1)
    print("done", len(P["kind"]), kinds, roles, file=sys.stderr)


if __name__ == "__main__":
    main()
