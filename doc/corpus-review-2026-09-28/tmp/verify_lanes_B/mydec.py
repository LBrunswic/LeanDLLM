"""verify_lanes_B: an ms16k decoder written from tokenizer.json + the codec grammar, sharing no code
with scmd.tok (no PureTokenizer, no LayoutCodec, no HF).

Grammar (from reading scmd/tok/codec.py's encode): codec(text) = " " + line0 + for each further line
" ↵<indent>" + (" " + content if content). Metaspace: every " " -> "▁". Pointers (id >= V) are
replaced by one Supplementary-PUA character chr(PTR0 + j) BEFORE the single decode, so the codec's
separator-space rule sees the true neighbourhood.
"""
import json

V = 16384
PTR0 = 0x100000
TOKJSON = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c/scmd/tok/artifacts/{}/tokenizer.json"


def load_pieces(which="ms16k"):
    t = json.load(open(TOKJSON.format(which), encoding="utf-8"))
    vocab = t["model"]["vocab"]
    pieces = [None] * (max(vocab.values()) + 1)
    for p, i in vocab.items():
        pieces[i] = p
    for a in t["added_tokens"]:
        pieces[a["id"]] = "\x00SPECIAL%d\x00" % a["id"]
    return pieces


def codec_decode(s):
    """s already has ▁ -> ' '. Strip ONE lead space, expand ' ↵<digits>' markers."""
    if s.startswith(" "):
        s = s[1:]
    out = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == " " and i + 1 < n and s[i + 1] == "↵":
            j = i + 2
            while j < n and "0" <= s[j] <= "9":
                j += 1
            if j == i + 2:  # malformed: keep literally
                out.append(c)
                i += 1
                continue
            out.append("\n" + " " * int(s[i + 2:j]))
            if j < n and s[j] == " " and (j + 1 >= n or s[j + 1] != "↵"):
                j += 1
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def decode_ids(ids, pieces):
    """-> (text with PUA pointer chars, n_special, n_unk)."""
    parts = []
    nsp = nunk = 0
    for t in ids:
        t = int(t)
        if t >= V:
            parts.append(chr(PTR0 + t - V))
        else:
            if t < 8:
                if t == 7:
                    nunk += 1
                else:
                    nsp += 1
            parts.append(pieces[t])
    s = "".join(parts).replace("▁", " ")
    return codec_decode(s), nsp, nunk


def split_ptr(text):
    """-> list of ('t', str) / ('p', j) elements."""
    els, buf = [], []
    for ch in text:
        o = ord(ch)
        if o >= PTR0:
            if buf:
                els.append(("t", "".join(buf)))
                buf = []
            els.append(("p", o - PTR0))
        else:
            buf.append(ch)
    if buf:
        els.append(("t", "".join(buf)))
    return els


def written_forms(dep):
    """Every dotted suffix of the dep's name, longest first, plus '@' variants."""
    parts = dep.split(".")
    suf = [".".join(parts[k:]) for k in range(len(parts))]
    out = [(s, "exact" if k == 0 else "suffix") for k, s in enumerate(suf)]
    out += [("@" + s, "at_exact" if k == 0 else "at_suffix") for k, s in enumerate(suf)]
    return out


def align(els, ref, deps):
    """Align decoded elements onto ref. Returns (ok, spans) where spans = [(j, cs, ce, cls)] in ref
    coordinates, or (False, reason)."""
    # iterative DFS with memo over (element index, ref pos)
    n = len(els)
    stack = [(0, 0, [])]
    seen = set()
    while stack:
        k, pos, acc = stack.pop()
        if (k, pos) in seen:
            continue
        seen.add((k, pos))
        if k == n:
            if pos == len(ref):
                return True, acc
            continue
        kind, v = els[k]
        if kind == "t":
            if ref.startswith(v, pos):
                stack.append((k + 1, pos + len(v), acc))
            continue
        j = v
        if j >= len(deps):
            return False, ("ptr_out_of_range", j, len(deps))
        for w, cls in reversed(written_forms(deps[j])):  # longest pushed last -> tried first
            if ref.startswith(w, pos):
                stack.append((k + 1, pos + len(w), acc + [(j, pos, pos + len(w), cls)]))
    return False, ("no_alignment",)
