"""Step 14 (splits lane): how much of a seed-0 per-file holdout survives ONE file change, at FLT's size.
Mirrors scmd/tok/split.py:86-94 (sorted list, random.Random(0).shuffle, first n//20 held out) on a
synthetic 29,513-file list (flt_p2m's count). Chance overlap is 1475^2/29513 ~ 73.7."""
import random
def held(files):
    files = sorted(files); r = random.Random(0); r.shuffle(files); return set(files[:len(files) // 20])
base = [f"f{i:06d}" for i in range(29513)]
a = held(base)
print("one file added     : common held", len(a & held(base + ["f000100x"])), "of", len(a))
print("one file renamed   : common held", len(a & held([x for x in base if x != "f000100"] + ["zzz"])), "of", len(a))
print("one file removed   : common held", len(a & held(base[:100] + base[101:])), "of", len(a))
print("last file renamed  : common held", len(a & held(base[:-1] + ["zzzz"])), "of", len(a))
