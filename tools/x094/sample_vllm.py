"""X-094 WP-X3: draw the open-weight provers' samples with vLLM. Env `scmd-hf`. NOT A GATED MEASUREMENT.

Subcommands:
    fetch    pin each shortlisted HF repo to its current commit (tools/x094/model_pins.json) and download
             the weights to /data/scmd/data/x094/hub/<repo>@<sha>/
    render   print the exact model input for the first prompts (CPU, real tokenizer, no engine)
    sample   draw an arm's samples for a prompt set into resumable GENERATION shards
    card     what `sample` would decide on this host's visible card, in this env (no engine, no CUDA): run it
             on the host before placing a queue

ALWAYS UNDER `tools/run_until.py`. It starts the sampler in its own session and kills the PROCESS GROUP on
its deadline or STOP file: X-022's supervisor timeout killed only the direct child and the surviving vLLM
engine held 22 GB, so the next three jobs failed in 5 s (doc §9). The command line, from the repo root:

    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd-t211/bin/python tools/run_until.py \\
        --deadline 2026-11-01T06:00:00Z --stop-file /data/scmd/pm/x094-DSP-nc-pilot50.STOP \\
        --rss-log /data/scmd/pm/x094-DSP-nc-pilot50.rss.json -- \\
        env PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 \\
        /home/maxbrain/miniconda3/envs/scmd-hf/bin/python tools/x094/sample_vllm.py sample \\
        --arm DSP-nc --prompts /data/scmd/data/x094/prompts/pilot50.jsonl --set-name pilot50 --pilot \
        --max-wall-s 7200

`--max-wall-s` is the job's own bound (no chunk starts after it; exit 75, resumable). It must sit below the
queue's `timeout_s`, because the supervisor's timeout SIGKILLs run_until alone and run_until's child is in
its own session; `tools/x094/make_queues.py` sets it at 2.0x expected against a 2.5x timeout. Weights resolve
as `--hub-root/<repo>@<revision>` from `model_pins.json`, so another host passes its own `--hub-root`.

and the weights, once (CPU and network only; `ionice` because /data is the HDD RAID):

    ionice -c2 -n7 env PYTHONNOUSERSITE=1 HF_HOME=/data/scmd/data/x094/hub/.hf-home \\
        /home/maxbrain/miniconda3/envs/scmd-hf/bin/python tools/x094/sample_vllm.py fetch

WHAT IS FIXED, AND WHERE. The arm (model, precision, n, conditions) is read from
`tests/fixtures/x094_prereg.json`, never from flags: U-4 refuses an arm whose manifest differs from the
pre-registration. Sampling and the generation cap are `GEN` below, each with its source (doc §4 B4/B5:
the authors' published values where they exist, else T 1.0 / top-p 0.95, recorded). The prompt is
`templates.build(arm, rec)` around the contract's one render. `--pilot` draws the pilot's n (4) and is
recorded as phase "pilot"; a conditional condition (Pyth-4/Goe-8 BASE, admitted by the pilot rule) must be
named with `--admit BASE` and is recorded.

INPUT: a prompt-set JSONL of contract PROMPT records (validated; unique by prompt_id — duplicates of one
prompt_id show identical text by construction and are drawn once). `--max-prompts N` takes the set's first
N prompts (pilots, smokes).

OUTPUT: /data/scmd/data/x094/gen/<arm>/<set-name>/
    manifest.json        the U-4 fields; a resumed run whose fields differ is REFUSED
    shard-NNNNN.jsonl    GENERATION records (contract.GENERATION_FIELDS), whole prompts only, written as
                         `.shard-NNNNN.jsonl.tmp` then renamed: a killed run leaves no partial shard
    DONE.json            written when every prompt of the (whole) set has all n draws
A resumed run skips every prompt_id whose n draws are in finished shards. Per sample: a deterministic
seed from (prompt_id, draw), `tokens_out`, `truncated` (finish_reason == "length"), `model_served` = the HF
snapshot revision sha, and `meta` = template id/sha, chat-template sha, vLLM and torch versions,
dtype/quantization/KV dtype, sampling, max_tokens (the arm's and the effective one), max_model_len, GPU
name. `wall_s` is the chunk's wall time divided by its samples (vLLM batches; a per-sample wall time does
not exist); the chunk's own figures are in `meta`.

A long prompt is never cut and never skipped. Its output room is `max_model_len - prompt_tokens`; while that
is below the arm's cap the sample runs at the smaller cap (`meta.max_tokens_effective`, `meta.cap_reduced`;
the authors' own harnesses do the same — Goedel's passes max_tokens = max_model_len). Only a prompt leaving
less than `MIN_ROOM` (1,024) tokens is not sent: its draws are written with stop_reason "prompt_too_long"
and an empty reply, a counted failure. Measured 2026-10-29 on the exported sets (CPU, the real tokenizers):
BASE prompts are 3,272 / 6,203 / 10,419 / 17,629 tokens median / p90 / p99 / max under DeepSeek's tokenizer
(2,894 / 5,426 / 9,099 / 16,016 under the Qwen3 one), so `max_model_len` is the model's own context where
the card's KV memory allows it.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PREREG = REPO / "tests" / "fixtures" / "x094_prereg.json"
PINS = HERE / "model_pins.json"
DATA = Path("/data/scmd/data/x094")
HUB_ROOT = DATA / "hub"
GEN_ROOT = DATA / "gen"


def _load(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                    # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


C = _load("x094_contract", HERE / "contract.py")
T = _load("x094_templates", HERE / "templates.py")

# ══ per-arm generation settings (doc §4 B4/B5) ═══════════════════════════════════════════════════════
#: `max_model_len`: the model's context (Qwen3: 40,960) where the card holds that much KV; vLLM refuses to
#: start when it cannot hold one `max_model_len` sequence. `kv_cache_dtype` "auto" is the model dtype. The
#: doc's capacity table (§5.3) ASSUMED an FP8 KV cache; the sampler does not, because a KV dtype is a
#: numerics choice the pre-registration does not make. DSP is plain multi-head attention, 0.49 MB of bf16 KV
#: per token: DSP-nc (bf16, 13.8 GB of weights) holds ~15-17k tokens of KV on a 4090 [d], so 16,384 is
#: TIGHT (gpu_mem 0.94); DSP-cot (fp8 weights, 6.9 GB) holds ~29k [d], so 24,576. If an engine refuses to
#: start, `--kv-cache-dtype fp8` (the doc's assumption) or a smaller `--max-model-len` is the recorded way
#: out, decided at the pilot; both are manifest fields.
GEN: dict[str, dict[str, Any]] = {
    "DSP-nc": {
        "temperature": 1.0, "top_p": 0.95, "max_tokens": 8192, "max_model_len": 16384, "gpu_mem": 0.94,
        "source": "max_tokens: card Quick Start max_new_tokens=8192; context 32,768 trained (paper §2.4)",
        "unverified": ["T 1.0 / top-p 0.95 are the doc's B5 fallback: the paper states no sampling "
                       "temperature, and the card generates with HF defaults from a repo with no "
                       "generation_config.json (greedy), which cannot draw n = 40"],
    },
    "DSP-cot": {
        "temperature": 1.0, "top_p": 0.95, "max_tokens": 8192, "max_model_len": 24576,
        "source": "max_tokens: card Quick Start max_new_tokens=8192 (paper: mean CoT output 4,488.5 tokens)",
        "unverified": ["T 1.0 / top-p 0.95: B5 fallback, as DSP-nc"],
    },
    "Kim-1.7": {
        "temperature": 0.6, "top_p": 0.95, "max_tokens": 8096, "max_model_len": 40960,
        "source": "card 'Quick Start with vLLM': SamplingParams(temperature=0.6, top_p=0.95, max_tokens=8096)",
        "unverified": [],
    },
    "Pyth-4": {
        "temperature": 1.0, "top_p": 0.95, "max_tokens": 30000, "max_model_len": 40960,
        "source": ("T/top-p: repo evaluation/minif2f.py defaults (temperature 1.0, top_p 0.95); max_tokens: "
                   "paper §3.2 and card §3, 'maximum generation length is set to 30,000 tokens'"),
        "unverified": ["the repo's run script leaves minif2f.py's max_tokens/max_model_len defaults at "
                       "8192/8192 while its generate_proofs() defaults to 40000/40960; the paper's 30,000 is "
                       "taken as the authors' protocol"],
    },
    "Goe-8": {
        "temperature": 1.0, "top_p": 0.95, "max_tokens": 32768, "max_model_len": 40960,
        "source": ("T: repo scripts/pipeline.sh TEMPERATURE=1.0; top-p: repo src/inference.py top_p=0.95; "
                   "max_tokens: card Quick Start max_new_tokens=32768 ('standard 32K'); max_model_len: "
                   "pipeline.sh MAX_MODEL_LEN=40960"),
        "unverified": ["the repo passes max_tokens = max_model_len (40960); the card's 32,768 is taken"],
    },
}
GEN["DSP-nc-ANON"] = dict(GEN["DSP-nc"])
for _g in GEN.values():
    _g.setdefault("kv_cache_dtype", "auto")
    _g.setdefault("gpu_mem", 0.90)
#: the least output room a prompt must leave to be sent at all
MIN_ROOM = 1024

#: what fetch downloads: weights, configs, tokenizer, the card and licence at the pin
ALLOW = ["*.json", "*.safetensors", "*.txt", "*.model", "*.jinja", "*.md", "LICENSE*"]
SEED_SALT = "x094"
EX_STOPPED = 75                 # run_until's "resume later"


# ══ pre-registration, pins, prompts ════════════════════════════════════════════════════════════════
def load_prereg(path: Path = PREREG) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def arm_spec(prereg: dict[str, Any], arm: str) -> dict[str, Any]:
    arms = {a["id"]: a for a in prereg["arms"]}
    if arm not in arms:
        raise SystemExit(f"arm {arm!r} is not in the pre-registration ({sorted(arms)})")
    a = arms[arm]
    if a.get("api") or "model" not in a or "/" not in a["model"]:
        raise SystemExit(f"arm {arm!r} is not an open-weight arm (Claude arms run under claude_cli.py)")
    if arm not in GEN:
        raise SystemExit(f"arm {arm!r} has no generation settings in GEN")
    return a


def card_class(gpu_name: str) -> str:
    g = gpu_name or ""
    if "Laptop" in g:
        return "laptop"
    for c in ("RTX 4090", "RTX 5080"):
        if c in g:
            return c
    return "other"


def resolve_precision(precision: str, card: str) -> tuple[str, str | None]:
    """The prereg's precision string -> (vLLM dtype, vLLM quantization)."""
    p = precision.strip()
    if p == "bf16":
        return "bfloat16", None
    if p.startswith("fp8"):
        return "bfloat16", "fp8"
    if p == "bf16 on 4090, fp8 on 5080":
        if card == "RTX 4090":
            return "bfloat16", None
        if card == "RTX 5080":
            return "bfloat16", "fp8"
        raise SystemExit(f"precision {precision!r} depends on the card, and the card is {card!r}")
    raise SystemExit(f"unknown precision {precision!r}")


def card_allowed(arm: dict[str, Any], card: str) -> bool:
    want = arm.get("card", "")
    return any(c in want for c in ("RTX 4090", "RTX 5080") if c == card)


def load_pins(path: Path = PINS) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).is_file() else {}


def sample_seed(prompt_id: str, draw: int) -> int:
    """Deterministic per-sample seed from (prompt_id, draw): any single sample is re-drawable alone."""
    h = hashlib.sha256(f"{SEED_SALT}|{prompt_id}|{draw}".encode()).digest()
    return int.from_bytes(h[:4], "big") & 0x7FFFFFFF


def load_prompts(path: Path) -> tuple[list[dict[str, Any]], int]:
    """Validated PROMPT records in file order, unique by prompt_id; returns (records, duplicates dropped)."""
    seen: dict[str, dict[str, Any]] = {}
    dup = 0
    for rec in C.read_jsonl(path):
        C.validate_prompt(rec)
        if rec["prompt_id"] in seen:
            dup += 1
            continue
        seen[rec["prompt_id"]] = rec
    return list(seen.values()), dup


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ══ shards ═════════════════════════════════════════════════════════════════════════════════════════
def _shards(out: Path) -> list[Path]:
    return sorted(out.glob("shard-*.jsonl"))


def done_prompts(out: Path, n: int) -> set[str]:
    """prompt_ids with all n draws in FINISHED shards (a `.tmp` is never read)."""
    draws: dict[str, set[int]] = {}
    for p in _shards(out):
        for r in C.read_jsonl(p):
            draws.setdefault(r["prompt_id"], set()).add(int(r["draw"]))
    return {pid for pid, d in draws.items() if set(range(n)) <= d}


def write_shard(out: Path, index: int, records: Iterable[dict[str, Any]]) -> Path:
    final = out / f"shard-{index:05d}.jsonl"
    tmp = out / f".shard-{index:05d}.jsonl.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, final)
    return final


def next_shard_index(out: Path) -> int:
    idx = [int(p.stem.split("-")[1]) for p in _shards(out)]
    return max(idx) + 1 if idx else 0


#: the manifest fields a resumed run must match (U-4 plus the set's identity)
U4_KEYS = ("arm", "model", "revision", "precision", "dtype", "quantization", "kv_cache_dtype", "n", "phase",
           "template_id", "template_sha", "sampling", "max_tokens", "max_model_len", "set", "prompts_sha256",
           "admitted")


def check_or_write_manifest(out: Path, manifest: dict[str, Any]) -> None:
    path = out / "manifest.json"
    if path.is_file():
        old = json.loads(path.read_text(encoding="utf-8"))
        diff = {k: (old.get(k), manifest.get(k)) for k in U4_KEYS if old.get(k) != manifest.get(k)}
        if diff:
            raise SystemExit(f"{path}: this run differs from the one that started the set {diff}; "
                             "a set holds one configuration (U-4). Use a new --set-name.")
        return
    tmp = out / ".manifest.json.tmp"
    tmp.write_text(json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# ══ engine (vLLM is imported lazily; tests pass a fake) ════════════════════════════════════════════
@dataclass(frozen=True)
class Req:
    prompt_id: str
    draw: int
    prompt_ids: list[int]
    seed: int
    max_tokens: int


@dataclass(frozen=True)
class Out:
    text: str
    n_tokens: int
    finish_reason: str


class VllmEngine:
    """One vLLM `LLM` over a pinned local snapshot. `generation_config="vllm"`: the model's
    generation_config.json supplies EOS ids only (vLLM merges those regardless), never default sampling."""

    def __init__(self, local_dir: Path, *, dtype: str, quantization: str | None, kv_cache_dtype: str,
                 max_model_len: int, gpu_mem: float, temperature: float, top_p: float):
        import torch
        import vllm
        from vllm import LLM

        self.temperature, self.top_p = temperature, top_p
        self.llm = LLM(model=str(local_dir), tokenizer=str(local_dir), dtype=dtype, quantization=quantization,
                       kv_cache_dtype=kv_cache_dtype, max_model_len=max_model_len,
                       gpu_memory_utilization=gpu_mem, enable_prefix_caching=True, seed=0,
                       generation_config="vllm", trust_remote_code=False)
        self.info = {"vllm": vllm.__version__, "torch": torch.__version__, "cuda": torch.version.cuda}

    def generate(self, reqs: list[Req]) -> list[Out]:
        from vllm import SamplingParams

        params = [SamplingParams(n=1, temperature=self.temperature, top_p=self.top_p, max_tokens=r.max_tokens,
                                 seed=r.seed) for r in reqs]
        res = self.llm.generate([{"prompt_token_ids": r.prompt_ids} for r in reqs], params, use_tqdm=False)
        out = []
        for r in res:
            o = r.outputs[0]
            out.append(Out(o.text, len(o.token_ids), str(o.finish_reason)))
        return out


def hf_tokenizer(local_dir: Path) -> Any:
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(str(local_dir), trust_remote_code=False)


def chat_input(tok: Any, built: Any) -> tuple[str, list[int]]:
    """The authors' route: apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **kw),
    then token ids WITHOUT special tokens added — exactly what apply_chat_template(tokenize=True) does, and
    what keeps a template that writes its own BOS (DeepSeek's) from getting a second one."""
    text = tok.apply_chat_template(built.messages, tokenize=False, add_generation_prompt=True, **built.chat_kwargs)
    ids = tok(text, add_special_tokens=False)["input_ids"]
    return text, list(ids)


def sha16_text(s: str | None) -> str:
    return hashlib.sha256((s or "").encode()).hexdigest()[:16]


# ══ sample ═════════════════════════════════════════════════════════════════════════════════════════
def plan_run(a: argparse.Namespace, prereg: dict[str, Any], pins: dict[str, Any]) -> dict[str, Any]:
    arm = arm_spec(prereg, a.arm)
    g = GEN[a.arm]
    pin = pins.get(arm["model"])
    if not pin or not pin.get("revision"):
        raise SystemExit(f"{arm['model']} has no pin in {PINS}; run `fetch` first")
    # derived from the revision under --hub-root, never from the pin's node1 path: the same pins serve a
    # host whose data root differs (ws-rtx4090, third: /home/jiaming/scmd)
    local = Path(getattr(a, "hub_root", "") or HUB_ROOT) / f"{arm['model']}@{pin['revision']}"
    conds = set(arm["conditions"])
    cond_ok = set(arm.get("conditional_conditions", {}))
    bad_admit = set(a.admit) - cond_ok
    if bad_admit:
        raise SystemExit(f"--admit {sorted(bad_admit)}: {a.arm}'s conditional conditions are {sorted(cond_ok)}")
    # the pilot draws both conditions per arm (doc §9 stage 2) — the conditional ones included
    allowed = conds | set(a.admit) | (set(prereg["pilot"]["conditions"]) & cond_ok if a.pilot else set())
    n = int(prereg["pilot"]["n"]) if a.pilot else int(arm["n"])
    return {"arm": arm, "gen": g, "pin": pin, "local": local, "allowed": allowed, "n": n,
            "phase": "pilot" if a.pilot else "main"}


def run_sample(a: argparse.Namespace, *, engine_factory: Callable[..., Any] | None = None,
               tokenizer_factory: Callable[[Path], Any] | None = None, prereg: dict[str, Any] | None = None,
               pins: dict[str, Any] | None = None, log: Callable[[str], None] | None = None) -> int:
    log = log or (lambda s: print(s, file=sys.stderr, flush=True))
    prereg = prereg if prereg is not None else load_prereg()
    pins = pins if pins is not None else load_pins()
    plan = plan_run(a, prereg, pins)
    arm, g, n = plan["arm"], plan["gen"], plan["n"]
    kv = a.kv_cache_dtype or g["kv_cache_dtype"]
    max_model_len = int(a.max_model_len or g["max_model_len"])
    max_tokens = int(g["max_tokens"])
    budget = max_model_len - MIN_ROOM
    gpu_mem = float(a.gpu_mem or g["gpu_mem"])

    recs, dup = load_prompts(Path(a.prompts))
    off = sorted({r["cond"] for r in recs} - plan["allowed"])
    if off:
        raise SystemExit(f"{a.prompts} holds conditions {off} that {a.arm} does not draw "
                         f"(allowed {sorted(plan['allowed'])}; a conditional one needs --admit)")
    sel = recs[: a.max_prompts] if a.max_prompts else recs
    tmpl_ids = {T.template_for(a.arm, c).id for c in {r["cond"] for r in sel}}
    if len(tmpl_ids) != 1:
        raise SystemExit(f"{a.arm}: one set, one template; got {sorted(tmpl_ids)}")
    tmpl = T.TEMPLATES[tmpl_ids.pop()]

    out = Path(a.out_root) / a.arm / a.set_name
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob(".shard-*.jsonl.tmp"):
        stale.unlink()
    done = done_prompts(out, n)
    todo = [r for r in sel if r["prompt_id"] not in done]
    log(f"{a.arm}/{a.set_name}: {len(sel)} prompts selected ({dup} duplicate ids dropped), "
        f"{len(sel) - len(todo)} done, {len(todo)} to draw at n={n}")

    if not todo:
        _maybe_done(a, out, sel, n, log)
        return 0

    # dtype/quantization can depend on the card (Pyth-4), so the card is read first, before the tokenizer and
    # without initialising CUDA in this process before vLLM starts its engine; admission is judged before
    # precision, so an unrecognised card is refused for that, with gpu_name's reasons
    gpu = a.gpu_name or gpu_name()
    cp = card_plan(arm, gpu)
    card = cp["card_class"]
    if not cp["allowed"]:
        if not a.allow_card:
            raise SystemExit(f"{a.arm} is registered for {arm.get('card')!r}; this card is {gpu!r} "
                             "(--allow-card to override, recorded)")
        log(f"WARNING: {a.arm} on {gpu!r}, not the registered {arm.get('card')!r} (--allow-card, recorded)")
    if "precision_error" in cp:
        raise SystemExit(f"{cp['precision_error']} (gpu {gpu!r})")
    dtype, quant = cp["dtype"], cp["quantization"]
    tok = (tokenizer_factory or hf_tokenizer)(plan["local"])
    chat_sha = sha16_text(getattr(tok, "chat_template", None))
    engine = (engine_factory or VllmEngine)(
        plan["local"], dtype=dtype, quantization=quant, kv_cache_dtype=kv, max_model_len=max_model_len,
        gpu_mem=gpu_mem, temperature=g["temperature"], top_p=g["top_p"])
    info = {"gpu": gpu, **dict(getattr(engine, "info", {}))}

    sampling = {"temperature": g["temperature"], "top_p": g["top_p"], "top_k": None, "seed": "per-sample"}
    manifest = {
        "arm": a.arm, "model": arm["model"], "revision": plan["pin"]["revision"], "precision": arm["precision"],
        "dtype": dtype, "quantization": quant, "kv_cache_dtype": kv, "n": n, "phase": plan["phase"],
        "template_id": tmpl.id, "template_sha": tmpl.sha, "sampling": sampling, "max_tokens": max_tokens,
        "max_model_len": max_model_len, "set": a.set_name, "prompts": str(Path(a.prompts).resolve()),
        "prompts_sha256": file_sha256(Path(a.prompts)), "admitted": sorted(a.admit),
        "gen_source": g["source"], "unverified": g["unverified"] + list(tmpl.unverified),
        "chat_template_sha": chat_sha, "prereg": "tests/fixtures/x094_prereg.json",
        "card_class": card, "allow_card": bool(a.allow_card), "gpu_mem": gpu_mem, "min_room": MIN_ROOM,
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **{f"engine_{k}": v for k, v in info.items()},
    }
    check_or_write_manifest(out, manifest)

    shard = next_shard_index(out)
    t_all = time.time()
    for c in range(0, len(todo), a.chunk):
        if a.max_wall_s and time.time() - t_all > a.max_wall_s:
            # the queue's own bound, set below its timeout_s: the supervisor's timeout kills only
            # run_until, whose child (this process and vLLM's engine) is in its own session
            log(f"--max-wall-s {a.max_wall_s:g} reached after {c} of {len(todo)} prompts: stopping; the same "
                "argv resumes")
            return EX_STOPPED
        chunk = todo[c:c + a.chunk]
        reqs: list[Req] = []
        records: list[dict[str, Any]] = []
        prompt_meta: dict[str, dict[str, Any]] = {}
        skipped: list[tuple[dict[str, Any], int]] = []
        for rec in chunk:
            built = T.build(a.arm, rec)
            _text, ids = chat_input(tok, built)
            prompt_meta[rec["prompt_id"]] = {"prompt_tokens": len(ids)}
            if len(ids) > budget:
                skipped.append((rec, len(ids)))
                continue
            eff = min(max_tokens, max_model_len - len(ids))
            for d in range(n):
                reqs.append(Req(rec["prompt_id"], d, ids, sample_seed(rec["prompt_id"], d), eff))
        t0 = time.time()
        outs = engine.generate(reqs) if reqs else []
        wall = time.time() - t0
        if len(outs) != len(reqs):
            raise SystemExit(f"engine returned {len(outs)} outputs for {len(reqs)} requests")
        per = wall / len(reqs) if reqs else 0.0
        common = {"template_id": tmpl.id, "template_sha": tmpl.sha, "chat_template_sha": chat_sha,
                  "vllm": info.get("vllm"), "torch": info.get("torch"), "gpu": info.get("gpu"), "dtype": dtype,
                  "quantization": quant, "kv_cache_dtype": kv, "max_tokens": max_tokens,
                  "max_model_len": max_model_len, "gpu_mem": gpu_mem, "phase": plan["phase"], "set": a.set_name,
                  "repo": arm["model"], "chunk_wall_s": round(wall, 3), "chunk_samples": len(reqs)}
        by_key = {(r.prompt_id, r.draw): (r, o) for r, o in zip(reqs, outs)}
        for rec in chunk:
            pid = rec["prompt_id"]
            for d in range(n):
                if (pid, d) in by_key:
                    r, o = by_key[(pid, d)]
                    meta = {**common, **prompt_meta[pid], "seed": r.seed, "max_tokens_effective": r.max_tokens,
                            "cap_reduced": r.max_tokens < max_tokens,
                            "sampling": {"temperature": g["temperature"], "top_p": g["top_p"], "top_k": None,
                                         "seed": r.seed}}
                    records.append(_gen_record(a.arm, pid, d, o.text, o.n_tokens, o.finish_reason == "length",
                                               o.finish_reason, plan["pin"]["revision"], per, meta))
                else:
                    meta = {**common, **prompt_meta[pid], "seed": sample_seed(pid, d),
                            "skipped": "prompt_too_long", "prompt_budget": budget}
                    records.append(_gen_record(a.arm, pid, d, "", 0, False, "prompt_too_long",
                                               plan["pin"]["revision"], 0.0, meta))
        write_shard(out, shard, records)
        shard += 1
        nt = sum(r["tokens_out"] for r in records)
        log(f"{min(c + a.chunk, len(todo))}/{len(todo)} prompts; chunk {len(reqs)} samples {wall:.1f}s "
            f"({nt / wall if wall else 0:.0f} tok/s), {len(skipped)} prompt(s) leaving < {MIN_ROOM} tokens; "
            f"{time.time() - t_all:.0f}s total")

    _maybe_done(a, out, sel, n, log)
    return 0


def _maybe_done(a: argparse.Namespace, out: Path, sel: list[dict[str, Any]], n: int,
                log: Callable[[str], None]) -> None:
    """DONE.json only for a WHOLE set (no --max-prompts): a verification queue's `file_exists:` guard keys
    on it, and a smoke over the first N prompts must never release it."""
    if a.max_prompts or (out / "DONE.json").is_file():
        return
    if not done_prompts(out, n) >= {r["prompt_id"] for r in sel}:
        return
    nrec = sum(1 for p in _shards(out) for _ in C.read_jsonl(p))
    tmp = out / ".DONE.json.tmp"
    tmp.write_text(json.dumps({
        "arm": a.arm, "set": a.set_name, "n_prompts": len(sel), "n": n, "n_records": nrec,
        "shards": len(_shards(out)), "finished_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
        indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, out / "DONE.json")
    log(f"DONE: {out / 'DONE.json'}")


def _gen_record(arm: str, pid: str, draw: int, reply: str, tokens_out: int, truncated: bool, stop: str,
                served: str, wall: float, meta: dict[str, Any]) -> dict[str, Any]:
    rec = {"arm": arm, "prompt_id": pid, "draw": draw, "reply": reply, "tokens_out": tokens_out,
           "truncated": truncated, "stop_reason": stop, "model_served": served, "wall_s": round(wall, 4),
           "meta": meta}
    assert tuple(rec) == C.GENERATION_FIELDS
    return rec


def gpu_name(*, smi: str = "nvidia-smi") -> str:
    """The first visible card's name, with no CUDA context in this process (vLLM starts its engine after).

    NVML through `pynvml` when it is installed, else `nvidia-smi --query-gpu=name` (the driver's own CLI, present
    wherever a card is). `scmd-hf` has NO `pynvml`: the 2026-10-30 GPU pilots read 'unknown' and all five arms
    refused their card within 12 s. When every route fails the name is 'unknown (<route: why>; ...)', so the
    refusal `card_allowed` then makes says why instead of hiding it."""
    vis = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0].strip() or "0"
    why = []
    try:
        import pynvml

        pynvml.nvmlInit()
        h = (pynvml.nvmlDeviceGetHandleByIndex(int(vis)) if vis.isdigit()
             else pynvml.nvmlDeviceGetHandleByUUID(vis))
        name = pynvml.nvmlDeviceGetName(h)
        return name.decode() if isinstance(name, bytes) else str(name)
    except Exception as e:                                      # noqa: BLE001 — the reason is returned
        why.append(f"pynvml: {type(e).__name__}: {e}")
    try:
        p = subprocess.run([smi, "--query-gpu=name", "--format=csv,noheader", "-i", vis],
                           capture_output=True, text=True, timeout=60)
        name = p.stdout.strip().splitlines()[0].strip() if p.returncode == 0 and p.stdout.strip() else ""
        if name:
            return name
        why.append(f"{smi}: rc {p.returncode}: {(p.stderr or p.stdout).strip()[:200]}")
    except Exception as e:                                      # noqa: BLE001 — the reason is returned
        why.append(f"{smi}: {type(e).__name__}: {e}")
    return "unknown (" + "; ".join(why) + ")"


def card_plan(arm: dict[str, Any], gpu: str) -> dict[str, Any]:
    """What `sample` would decide on this card, before it loads anything: the class, whether the prereg admits
    the arm on it, and the precision. Admission is judged FIRST, so an unrecognised card is refused for being
    unrecognised (with gpu_name's reasons) rather than by whichever precision rule happens to read it."""
    card = card_class(gpu)
    out = {"gpu": gpu, "card_class": card, "registered": arm.get("card", ""), "allowed": card_allowed(arm, card)}
    try:
        out["dtype"], out["quantization"] = resolve_precision(arm["precision"], card)
    except SystemExit as e:
        out["precision_error"] = str(e)
    return out


def run_card(a: argparse.Namespace, *, prereg: dict[str, Any] | None = None) -> int:
    """`card`: print, per open-weight arm, what `sample` would decide on THIS host's visible card, in THIS env.
    Starts no engine and no CUDA context, so it runs beside a training job. Exit 1 if any named arm would be
    refused (without --allow-card) or has no precision on this card."""
    prereg = prereg if prereg is not None else load_prereg()
    arms = [x for x in prereg["arms"] if x.get("precision") and (not a.arm or x["id"] in a.arm)]
    if a.arm and len(arms) != len(set(a.arm)):
        raise SystemExit(f"--arm {sorted(set(a.arm) - {x['id'] for x in arms})}: no open-weight arm of that id")
    gpu = a.gpu_name or gpu_name()
    bad = 0
    for arm in arms:
        cp = card_plan(arm, gpu)
        ok = cp["allowed"] and "precision_error" not in cp
        bad += not ok
        print(json.dumps({"arm": arm["id"], "ok": ok, **cp}, ensure_ascii=False))
    return 1 if bad else 0


# ══ render (CPU) ═══════════════════════════════════════════════════════════════════════════════════
def run_render(a: argparse.Namespace, *, tokenizer_factory: Callable[[Path], Any] | None = None,
               pins: dict[str, Any] | None = None) -> int:
    prereg = load_prereg()
    arm = arm_spec(prereg, a.arm)
    pins = pins if pins is not None else load_pins()
    tok = (tokenizer_factory or hf_tokenizer)(Path(a.hub_root) / f"{arm['model']}@{pins[arm['model']]['revision']}")
    recs, _ = load_prompts(Path(a.prompts))
    for rec in recs[: a.max_prompts or 1]:
        built = T.build(a.arm, rec)
        text, ids = chat_input(tok, built)
        print(f"=== {a.arm} {rec['prompt_id']} {rec['cond']} template {built.template_id} sha {built.template_sha} "
              f"chat_template {sha16_text(getattr(tok, 'chat_template', None))} prompt_tokens {len(ids)}")
        print(text)
    return 0


# ══ fetch ══════════════════════════════════════════════════════════════════════════════════════════
def shortlisted(prereg: dict[str, Any]) -> list[str]:
    seen: list[str] = []
    for a in prereg["arms"]:
        m = a.get("model", "")
        if not a.get("api") and "/" in m and m not in seen:
            seen.append(m)
    return seen


def dir_bytes(d: Path) -> tuple[int, int]:
    n = b = 0
    for p in d.rglob("*"):
        if p.is_file() and ".cache" not in p.parts:
            n += 1
            b += p.stat().st_size
    return n, b


def cmd_fetch(a: argparse.Namespace) -> int:
    from huggingface_hub import HfApi, snapshot_download

    prereg = load_prereg()
    repos = a.repo or shortlisted(prereg)
    pins = load_pins(Path(a.pins))
    api = HfApi()
    hub = Path(a.hub_root)
    hub.mkdir(parents=True, exist_ok=True)
    for repo in repos:
        old = pins.get(repo, {})
        if old.get("revision") and not a.resolve:
            sha = old["revision"]
            info = api.model_info(repo, revision=sha, files_metadata=True)
        else:
            info = api.model_info(repo, files_metadata=True)
            sha = info.sha
        need = sum((s.size or 0) for s in info.siblings
                   if any(Path(s.rfilename).match(p) for p in ALLOW))
        free = shutil.disk_usage(hub).free
        if need * 1.1 > free:
            raise SystemExit(f"{repo}@{sha[:12]}: needs {need / 1e9:.1f} GB, {free / 1e9:.1f} GB free under {hub}")
        dest = hub / f"{repo}@{sha}"
        t0 = time.time()
        print(f"{repo}@{sha} -> {dest} ({need / 1e9:.2f} GB)", file=sys.stderr, flush=True)
        snapshot_download(repo, revision=sha, local_dir=dest, allow_patterns=ALLOW)
        nfiles, nbytes = dir_bytes(dest)
        index = dest / "model.safetensors.index.json"
        shards = sorted(set(json.loads(index.read_text())["weight_map"].values())) if index.is_file() else \
            ["model.safetensors"]
        missing = [s for s in shards if not (dest / s).is_file()]
        if missing:
            raise SystemExit(f"{dest}: weight files missing {missing}")
        cfg = json.loads((dest / "config.json").read_text())
        tcfg = json.loads((dest / "tokenizer_config.json").read_text())
        jinja = dest / "chat_template.jinja"
        chat = jinja.read_text() if jinja.is_file() else tcfg.get("chat_template")
        pins[repo] = {
            "revision": sha, "canonical_id": info.id, "last_modified": str(info.last_modified),
            "resolved_at": old.get("resolved_at") if old.get("revision") == sha and old.get("resolved_at")
            else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "local_dir": str(dest), "files": nfiles, "size_bytes": nbytes, "weight_files": shards,
            "license": (info.card_data or {}).get("license") if info.card_data else None,
            "architectures": cfg.get("architectures"), "max_position_embeddings": cfg.get("max_position_embeddings"),
            "torch_dtype": cfg.get("torch_dtype"), "chat_template_sha": sha16_text(chat),
            "tokenizer_json_sha16": file_sha256(dest / "tokenizer.json")[:16],
            "download_s": round(time.time() - t0, 1),
        }
        Path(a.pins).write_text(json.dumps(pins, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"  {nfiles} files, {nbytes / 1e9:.2f} GB in {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    return 0


# ══ cli ════════════════════════════════════════════════════════════════════════════════════════════
def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--repo", action="append", default=[], help="default: every open-weight model in the prereg")
    f.add_argument("--hub-root", default=str(HUB_ROOT))
    f.add_argument("--pins", default=str(PINS))
    f.add_argument("--resolve", action="store_true", help="re-resolve a pinned repo to its current commit")
    for name in ("render", "sample"):
        p = sub.add_parser(name)
        p.add_argument("--arm", required=True)
        p.add_argument("--prompts", required=True)
        p.add_argument("--max-prompts", type=int, default=0)
    s = sub.choices["sample"]
    s.add_argument("--set-name", required=True)
    s.add_argument("--out-root", default=str(GEN_ROOT))
    s.add_argument("--pilot", action="store_true", help="the pilot's n (prereg pilot.n), phase 'pilot'")
    s.add_argument("--admit", action="append", default=[], help="a conditional condition the pilot rule admitted")
    s.add_argument("--chunk", type=int, default=32, help="prompts per vLLM call and per shard")
    s.add_argument("--gpu-mem", type=float, default=0.0, help="override GEN's gpu_mem (0.90; DSP-nc 0.94)")
    s.add_argument("--kv-cache-dtype", default="", help="override GEN's KV dtype (recorded)")
    s.add_argument("--max-model-len", type=int, default=0, help="override GEN's max_model_len (recorded)")
    s.add_argument("--gpu-name", default="", help="for tests only: the card name instead of torch's")
    s.add_argument("--allow-card", action="store_true", help="run on a card class the prereg does not name")
    s.add_argument("--max-wall-s", type=float, default=0.0,
                   help="start no chunk after this many seconds; exit 75 (resumable). make_queues sets it "
                        "below the job's timeout_s")
    for p in (s, sub.choices["render"]):
        p.add_argument("--hub-root", default=str(HUB_ROOT))
    c = sub.add_parser("card", help="what `sample` would decide on this host's visible card (no engine, no CUDA)")
    c.add_argument("--arm", action="append", default=[], help="default: every open-weight arm in the prereg")
    c.add_argument("--gpu-name", default="", help="for tests only: the card name instead of the detected one")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    if a.cmd == "fetch":
        return cmd_fetch(a)
    if a.cmd == "render":
        return run_render(a)
    if a.cmd == "card":
        return run_card(a)
    return run_sample(a)


if __name__ == "__main__":
    raise SystemExit(main())
