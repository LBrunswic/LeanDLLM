"""Generate the fixed-K capacity re-score queues from `tests/fixtures/kcap_prereg.json`.

The pre-registration is the input and the queues are its output, so a queue cannot draw a point the
reading rule did not declare. Two files, both node1 card 0 (GAP-M7-008: every point of every model
on one card):

  plan/queue/<date>-node1-kcap.toml         GPU draws, in priority order (file order is the order)
  plan/queue/<date>-node1-kcap-verify.toml  CPU verification, each job guarded on its own draw's summary

Only models whose `points` is a list are queued; DEFERRED entries are skipped by construction.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PREREG = REPO / "tests/fixtures/kcap_prereg.json"
PY = "/home/maxbrain/miniconda3/envs/scmd/bin/python"
NAMES = "/data/scmd/data/ceiling_v1/pop/heldout600.jsonl"
OUT = "/data/scmd/data/kcap_v1"
#: [e] wall per point on node1: SCMD pilot ~1.5 h (S38b/S37 terminal measured 1.43-1.56 h), main ~2.5 h,
#: AR ~12 h (0.89 candidates/s measured on the pinned-200 p256 run). Timeouts are ~2x.
TIMEOUT = {"scmd": 11880, "main": 21600, "ar": 86400}


def out_dir(run: str, point: str) -> str:
    return f"{OUT}/{run}/{point}"


def point_flags(point: str) -> list[str]:
    if point == "gold_only":
        return ["--ablation", "gold_only"]
    assert point.startswith("fixed_k_"), point
    return ["--fixed-k", point.removeprefix("fixed_k_")]


def jobs(prereg: dict, measured_at: str) -> tuple[list[dict], list[dict]]:
    proto = prereg["protocol"]
    draws, verifies = [], []
    # Within a priority group, interleave BY POINT (k8 for every model, then gold_only for every
    # model, ...), so the two primary tests of the reading rule complete for all models first.
    queued = [m for m in prereg["models"] if isinstance(m.get("points"), list)]
    order = []
    for pr in sorted({m["priority"] for m in queued}):
        group = [m for m in queued if m["priority"] == pr]
        for i in range(max(len(m["points"]) for m in group)):
            order += [(m, m["points"][i]) for m in group if i < len(m["points"])]
    for m, p in order:
        tier = "main" if "main" in m["run"] else m["arm"]
        chunk = proto["chunk"]["main" if tier == "main" else "pilot"]
        variant = proto["variant_ar"].split()[0] if m["arm"] == "ar" else proto["variant_scmd"].split()[0]
        d = out_dir(m["run"], p)
        draws.append({
            "id": f"kcap-{m['run']}-{p}",
            "title": f"fixed-K re-score: {m['run']} @ {m['step']} x {p}, heldout600, {variant}, 64 draws",
            "needs_gpu": True, "timeout_s": TIMEOUT[tier], "on_fail": "continue",
            "argv": [PY, "tools/measure/sampler_screen.py", "--run", m["run"], "--config", m["config"],
                     "--arm", m["arm"], "--variants", variant, "--at-step", str(m["step"]),
                     "--names-from", NAMES, "--n", "600", "--draws", str(proto["draws"]),
                     "--chunk", str(chunk), "--per-draw-seed", "--resume", *point_flags(p),
                     "--device", "cuda", "--measured-at", measured_at, "--out-dir", d]})
        verifies.append({
            "id": f"verify-{m['run']}-{p}",
            "title": f"verify {m['run']} x {p} — node1, 8 workers",
            "guard": f"file_exists:{d}/screen-{m['arm']}-summary.json",
            "needs_gpu": False, "timeout_s": 14400 if m["arm"] == "scmd" else 21600, "on_fail": "continue",
            "argv": [PY, "tools/measure/verify_pool.py", "--candidates", f"{d}/screen-{m['arm']}-{variant}.jsonl",
                     "--out", f"{d}/verdicts.jsonl", "--workers", "8"]})
    return draws, verifies


def render(name: str, created: str, note: str, js: list[dict]) -> str:
    q = lambda s: json.dumps(s, ensure_ascii=False)
    out = [f'schema = 1', f'name = {q(name)}', f'created_at = {q(created)}', 'until = "2026-09-24T00:00:00.000Z"',
           'host_id = "node1"', 'cuda_visible_devices = "0"', "", f'note = """\n{note}\n"""', ""]
    for j in js:
        out += ["[[job]]", f"id = {q(j['id'])}", f"title = {q(j['title'])}"]
        if "guard" in j:
            out.append(f"guard = {q(j['guard'])}")
        out += [f"needs_gpu = {str(j['needs_gpu']).lower()}", f"timeout_s = {j['timeout_s']}",
                f"on_fail = {q(j['on_fail'])}", "argv = [" + ", ".join(q(a) for a in j["argv"]) + "]", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-09-14")
    ap.add_argument("--created-at", default="2026-09-14T10:20:00.000Z")
    ap.add_argument("--measured-at", default="2026-09-14T10:20:00Z")
    a = ap.parse_args()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    draws, verifies = jobs(prereg, a.measured_at)
    qd = REPO / "plan/queue"
    (qd / f"{a.date}-node1-kcap.toml").write_text(render(
        f"{a.date}-node1-kcap", a.created_at,
        "FIXED-K CAPACITY RE-SCORE — the draws. Generated by tools/kcap_make_queues.py from\n"
        "tests/fixtures/kcap_prereg.json, which was committed before this file. Every point of every model on\n"
        "node1 card 0 (GAP-M7-008). File order is priority order, interleaved by point: all four S37/S17\n"
        "pilot models at k8, then gold_only, k32, k4, k16; then AR k8/k32; then main-150M; then AR k4/k16.\n"
        "needs_gpu = true: sampler_screen takes no lease of its own.", draws), encoding="utf-8")
    (qd / f"{a.date}-node1-kcap-verify.toml").write_text(render(
        f"{a.date}-node1-kcap-verify", a.created_at,
        "FIXED-K CAPACITY RE-SCORE — Lean verification, CPU only. Each job is guarded on its own draw's\n"
        "summary, which sampler_screen writes once at the end, so verification runs while the card draws\n"
        "the next point. 8 workers: 16 OOM node1 and are 2x slower (S15).", verifies), encoding="utf-8")
    print(f"{len(draws)} draws, {len(verifies)} verifications")


if __name__ == "__main__":
    main()
