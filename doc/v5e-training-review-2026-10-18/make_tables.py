"""Regenerate every numeric table of doc/v5e-training-review-2026-10-18.md from the artifacts it cites.
Writes tables.md beside this script. Read-only over /data/scmd and the evidence dir.

    python make_tables.py
"""
from __future__ import annotations
import json, glob, os, statistics as st
from pathlib import Path

EV = Path(__file__).resolve().parent
D = "/data/scmd/data"
out = []


def P(s=""):
    out.append(s)


def load(p):
    return json.load(open(p))


def epoch_means(mf):
    by = {}
    with open(mf) as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("kind") == "step":
                by.setdefault(o["epoch"] + 1, {})[o["step"]] = o["loss"]  # 1-based; last row per step wins
    return {e: st.mean(v.values()) for e, v in by.items()}


# ── T1: logged training loss vs held-out loss, every S43f run ──
P("### T1 — logged training loss (epoch mean) against the held-out script, [S43f] runs\n")
P("Held-out = `/data/scmd/data/s43f_v1/heldout/<arm>.seed<s>.json` (test1000, EMA, 4 draws, micro 16). Training = "
  "`/data/scmd/runs/<run>/metrics.jsonl`, mean of the per-step `loss` over the epoch's 2,523 steps, 1-based epochs "
  "(epoch e = the checkpoint after e epochs). Content shares from `d0_scale.json`.\n")
P("| run | content share (train batching) | ep 1 train / held | ep 10 | ep 50 | ep 100 | held ÷ train at 100 |")
P("|---|---|---|---|---|---|---|")
d0 = load(EV / "d0_scale.json")
for run in ["s43f-none-s1", "s43f-none-s2", "s43f-leancore-s1", "s43f-leancore-s2", "s43f-top100-s1", "s43f-top100-s2"]:
    arm = {"none": "none", "leancore": "lean_core", "top100": "top100"}[run.split("-")[1]]
    s = run[-1]
    h = load(f"{D}/s43f_v1/heldout/{arm}.seed{s}.json")["points"]
    tm = epoch_means(f"/data/scmd/runs/{run}/metrics.jsonl")
    cs = d0["runs"][run]["content_share_train"]
    cells = [f"{tm[e]:.4f} / {h[str(e)]['loss']:.4f}" for e in (1, 10, 50, 100)]
    P(f"| {run} | {cs:.4f} | " + " | ".join(cells) + f" | {h['100']['loss'] / tm[100]:.3f} |")
P("")

# ── T2: the scale — canvases and content shares ──
P("### T2 — the scale of the number: canvas per example and content share of the denominator\n")
P("| where | mean canvas positions per example | content share of Σ(1/t) | source |")
P("|---|---|---|---|")
for run, v in d0["runs"].items():
    if "missing" in v:
        continue
    P(f"| training, {run} | {v['mean_canvas_per_example']} | {v['content_share_train']} | `canvas_ly*` counters, last checkpoint event |")
for pop, v in d0["populations"].items():
    P(f"| held-out script, {pop} | {v['heldout_script_canvas_per_row_simulated']} (stored denominator ÷ row-draws: {v.get('heldout_denominator_per_row_draw_stored')}) | {v['content_share_heldout']} | 16 rows per batch in population order, canvas = next power of two above the longest proof + 1 |")
P("")
P("Proof lengths (tokens, no eos): train rows mean %.1f / median %.0f / p90 %.0f; test1000 mean %.1f; val1000 mean %.1f; train1000 mean %.1f.\n" % (
    d0["view"]["proof_len_mean_train"], d0["view"]["proof_len_median_train"], d0["view"]["proof_len_p90_train"],
    d0["populations"]["test1000"]["proof_len_mean"], d0["populations"]["val1000"]["proof_len_mean"], d0["populations"]["train1000"]["proof_len_mean"]))
P("Per canvas bucket (training, micro 8): content share of the step's denominator, upper bound (all eight proofs at the bucket's mean) and lower bound (the other seven at the mean of proofs that fit):\n")
P("| canvas Ly | train proofs landing here | mean length incl. eos | content share upper | lower |")
P("|---|---|---|---|---|")
for ly, b in sorted(d0["buckets"].items(), key=lambda kv: int(kv[0])):
    P(f"| {ly} | {b['n_train_rows_whose_proof_lands_here']:,} | {b['mean_len_incl_eos']:.1f} | {b['content_share_upper']} | {b['content_share_lower']} |")
P("")

# ── T3: D1 class decomposition ──
def pt(fn):
    p = EV / "d1" / fn
    return load(p)["points"] if p.exists() else {}


P("### T3 — D1: the loss by position class (none s1; probe `v5e_loss_probe.py`, EMA weights, 1 draw unless stated)\n")
P("| rows | epoch | loss (Σ/Σ) | content: share of denominator / of numerator / CE per weight | pointer: denom / num / CE | eos CE | tail: denom share / num share / CE |")
P("|---|---|---|---|---|---|---|")
for label, fn in [("test1000 (4 draws)", "none.s1.test1000.4draws.json"), ("val1000 (unseen)", "none.s1.val1000.ablate.json"),
                  ("train1000 (seen, uniform)", "none.s1.train1000.ablate.json"), ("train1000lm, bin-ordered (seen, length-matched)", "none.s1.train1000lm.ablate.json"),
                  ("train1000lm, shuffled (seen, length-matched)", "none.s1.train1000lmshuf.ablate.json"),
                  ("val1000 (4 draws)", "none.s1.val1000.4draws.json"), ("train1000 (4 draws)", "none.s1.train1000.4draws.json"),
                  ("train1000lm, shuffled (4 draws)", "none.s1.train1000lmshuf.4draws.json"), ("train1000lm, bin-ordered (4 draws)", "none.s1.train1000lm.4draws.json")]:
    for e, r in sorted(pt(fn).items(), key=lambda kv: int(kv[0])):
        c = r["right"]["classes"]
        f = lambda k, w: (f"{c[k]['denom_share']:.3f} / {c[k]['numerator_share']:.3f} / {c[k]['ce_mean_w']:.3f}") if c[k]["n"] else "—"
        P(f"| {label} | {e} | {r['right']['loss']:.4f} | {f('content', 0)} | {f('pointer', 0)} | {c['eos']['ce_mean_w']:.3f} | {f('tail', 0)} |")
P("")

# ── T4: seen vs unseen per content position ──
P("### T4 — seen against unseen rows on one scale (content CE per content weight, none s1, EMA, 4-draw design where marked)\n")
P("| epoch | logged train ÷ content share (tail CE≈0) | train1000 uniform seen (4 draws) | train1000lm shuffled seen, length-matched (4 draws) | val1000 unseen (4 draws) | unseen ÷ seen, length-matched | unseen ÷ seen, uniform |")
P("|---|---|---|---|---|---|---|")
tr4 = pt("none.s1.train1000.4draws.json"); lm4 = pt("none.s1.train1000lmshuf.4draws.json"); va4 = pt("none.s1.val1000.4draws.json")
tr = pt("none.s1.train1000.ablate.json"); va = pt("none.s1.val1000.ablate.json")
lt = d0["runs"]["s43f-none-s1"]["logged_train_loss_per_content_position_if_tail_ce_0"]
for e in ("10", "50", "100"):
    g = lambda d: f"{d[e]['right']['content_loss_per_content_weight']:.4f}" if e in d else "—"
    r1 = (f"{va4[e]['right']['content_loss_per_content_weight'] / lm4[e]['right']['content_loss_per_content_weight']:.3f}" if e in va4 and e in lm4 else "—")
    r2 = (f"{va4[e]['right']['content_loss_per_content_weight'] / tr4[e]['right']['content_loss_per_content_weight']:.3f}" if e in va4 and e in tr4 else "—")
    P(f"| {e} | {lt.get(e, '—')} | {g(tr4)} | {g(lm4)} | {g(va4)} | {r1} | {r2} |")
P("")
P("Order dependence of the raw number — the SAME 1,000 length-matched seen rows, same checkpoints, same corruption seed, batched in length-bin order (canvases tight) against shuffled order (canvases like val1000's):\n")
P("| epoch | bin-ordered: loss / tail share of denominator / content CE per weight | shuffled: loss / tail share / content CE per weight |")
P("|---|---|---|")
lmb = pt("none.s1.train1000lm.4draws.json")
for e in ("10", "50", "100"):
    f = lambda d: (f"{d[e]['right']['loss']:.4f} / {d[e]['right']['classes']['tail']['denom_share']:.3f} / {d[e]['right']['content_loss_per_content_weight']:.4f}") if e in d else "—"
    P(f"| {e} | {f(lmb)} | {f(lm4)} |")
P("")
P("1-draw against 4-draw levels (same rows, same first draw): val1000 epoch 100 1 draw %s, 4 draws %s; train1000 %s / %s.\n" % (
    (f"{va['100']['right']['loss']:.4f}" if '100' in va else '—'), (f"{va4['100']['right']['loss']:.4f}" if '100' in va4 else '—'),
    (f"{tr['100']['right']['loss']:.4f}" if '100' in tr else '—'), (f"{tr4['100']['right']['loss']:.4f}" if '100' in tr4 else '—')))

# ── T5: ablations ──
P("### T5 — D2: context ablation, content CE ratio (ablated ÷ right context), paired bootstrap 95% CI over rows\n")
P("| run | rows | epoch | BASE rolled | TARGET rolled | both rolled |")
P("|---|---|---|---|---|---|")
for fn in sorted(glob.glob(str(EV / "d1" / "*.ablate.json"))):
    d = load(fn)
    for e, r in sorted(d["points"].items(), key=lambda kv: int(kv[0])):
        if "ablation_ratios" not in r:
            continue
        a = r["ablation_ratios"]
        f = lambda k: f"{a[k]['content_wce_ratio']:.3f} [{a[k]['ci95'][0]:.3f}, {a[k]['ci95'][1]:.3f}]"
        P(f"| {d['run']} | {os.path.basename(fn).split('.')[2]} ({d['design']['row_set']}) | {e} | {f('base')} | {f('target')} | {f('all')} |")
P("")

# ── T6: pointer accuracy ──
P("### T6 — D3: teacher-forced pointer accuracy on val1000 (masked gold-pointer positions, EMA)\n")
P("| run | epoch | n gold-pointer positions | joint argmax = gold | argmax within pointer block = gold | gold rank ≤ 3 | ≤ 16 | chance (1/K) | argmax is some pointer | content top-1 |")
P("|---|---|---|---|---|---|---|---|---|---|")
rows = []
for fn in sorted(glob.glob(str(EV / "d1" / "*.json"))):
    d = load(fn)
    if d["design"]["row_set"] != "heldout" or "val1000" not in os.path.basename(fn) or d["design"]["weights"] != "ema":
        continue
    for e, r in d["points"].items():
        if "ptr" in r:
            rows.append((d["run"], int(e), r["ptr"], r.get("content_top1", {})))
seen_ = set()
for run, e, p, c in sorted(rows, key=lambda r: (r[0], r[1])):
    if (run, e) in seen_:
        continue
    seen_.add((run, e))
    P(f"| {run} | {e} | {p['n']:,} | {p['top1_joint_frac']:.3f} | {p['top1_slot_frac']:.3f} | {p['rank_le3_frac']:.3f} | {p['rank_le16_frac']:.3f} | {p['chance_top1']:.4f} | {p['pred_is_pointer_frac']:.3f} | {c.get('top1_frac', float('nan')):.3f} |")
P("")

# ── T7: raw vs EMA ──
raw = pt("none.s1.val1000.raw.json"); ema = pt("none.s1.val1000.ablate.json")
if raw:
    P("### T7 — raw against EMA weights (none s1, val1000)\n")
    P("| epoch | EMA loss | raw loss | EMA content CE/w | raw content CE/w |")
    P("|---|---|---|---|---|")
    for e in raw:
        if e in ema:
            P(f"| {e} | {ema[e]['right']['loss']:.4f} | {raw[e]['right']['loss']:.4f} | {ema[e]['right']['content_loss_per_content_weight']:.4f} | {raw[e]['right']['content_loss_per_content_weight']:.4f} |")
    P("")

# ── T8: pass@k ──
P("### T8 — verified pass@k on the complement (881 targets), epoch 100, as the scorer wrote them\n")
P("| campaign | arm | seed | pass@1 | pass@32 | pass@128 | paired gain @32 vs none | CI95 of the two-seed mean gain | qualifies |")
P("|---|---|---|---|---|---|---|---|---|")
for camp, fn, tag in [("s43f_v1", "score", "s43f"), ("s43h_v1", "score-headline", "s43h")]:
    p = f"{D}/{camp}/{fn}/measurements.json"
    if not os.path.exists(p):
        continue
    kv = {r["key"]: r.get("measured") for r in load(p)}
    p1, p128 = kv.get(f"eval.{tag}_pass1", {}), kv.get(f"eval.{tag}_pass128", {})
    arms = sorted({k.split(".")[2] for k in kv if k.startswith("eval.pass32_v5e_complement.")})
    for arm in arms:
        for s in ("seed1", "seed2"):
            fmt = lambda v: f"{v:.4f}" if isinstance(v, (int, float)) and not isinstance(v, bool) else ("—" if v is None else str(v))
            ci = kv.get(f"eval.{tag}_paired_gain_ci95.{arm}")
            P(f"| {camp} | {arm} | {s} | {fmt(p1.get(f'{arm}.{s}'))} | {fmt(kv.get(f'eval.pass32_v5e_complement.{arm}.{s}'))} | {fmt(p128.get(f'{arm}.{s}'))} | {fmt(kv.get(f'eval.{tag}_paired_gain.{arm}.{s}'))} | {('[%.4f, %.4f]' % tuple(ci)) if ci else '—'} | {fmt(kv.get(f'eval.{tag}_qualifies.{arm}'))} |")
P("")

# ── T9: D5 ──
P("### T9 — D5: the none_deep epoch-16 pointer-emission reads\n")
P("| read | seed 1 n_pred / n_gold / ratio | seed 2 | checkpoint sha (seed 1 / seed 2) |")
P("|---|---|---|---|")
def ptrrow(label, f1, f2):
    a, b = (load(f1) if os.path.exists(f1) else None), (load(f2) if os.path.exists(f2) else None)
    g = lambda d: f"{d['n_pred_pointer']} / {d['n_gold_pointer']} / {d['ratio']:.6f}" if d else "—"
    P(f"| {label} | {g(a)} | {g(b)} | {(a or {}).get('ckpt_pt_sha256_16', '')} / {(b or {}).get('ckpt_pt_sha256_16', '')} |")
ptrrow("stored, `s43h_v1/ptr/` (GPU, 2026-10-17)", f"{D}/s43h_v1/ptr/none_deep.seed1.json", f"{D}/s43h_v1/ptr/none_deep.seed2.json")
ptrrow("re-read, GPU, `d5/`", str(EV / "d5/none_deep.seed1.ptr.json"), str(EV / "d5/none_deep.seed2.ptr.json"))
ptrrow("re-read, CPU, `d5/`", str(EV / "d5/none_deep.seed1.ptr.cpu.json"), str(EV / "d5/none_deep.seed2.ptr.cpu.json"))
for n in (48, 500, 999):
    f1, f2 = (f"/tmp/ptr_1.json", f"/tmp/ptr_2.json") if n == 48 else (str(EV / f"d5/none_deep.seed1.ptr.limit{n}.json"), str(EV / f"d5/none_deep.seed2.ptr.limit{n}.json"))
    ptrrow(f"first {n} rows (`--limit {n}`), GPU" + (" (48: CPU, scratch)" if n == 48 else ""), f1, f2)
cmp_ = load(EV / "d5_nonedeep_ckpt_compare.json")["compare"]
P(f"\nThe two archived checkpoints: {cmp_['common_tensors']} tensors, {cmp_['bitwise_equal_tensors']} bitwise equal, max |Δ| {cmp_['max_abs_diff']:.3f} (`d5_nonedeep_ckpt_compare.json`).\n")

(EV / "tables.md").write_text("\n".join(out) + "\n", "utf-8")
print("\n".join(out))
