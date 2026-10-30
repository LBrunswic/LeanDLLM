"""X-094 WP-X3: the vLLM sampler (tools/x094/sample_vllm.py), driven by a FAKE engine and tokenizer.

Nothing here imports vLLM, touches a GPU or reads /data. What is held is what X-022 lost runs to:
- the arm is the pre-registration's (model, precision, n, conditions), never a flag;
- per-sample seeds are a function of (prompt_id, draw), so a resumed or re-drawn sample is the same draw;
- shards hold whole prompts and appear only by rename, so a killed run resumes exactly where it stopped;
- a resumed run under a different configuration is refused (U-4), and DONE.json is written for a whole set
  only, never for a `--max-prompts` smoke;
- every record is a contract GENERATION record carrying the snapshot revision and the template id/sha.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                    # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


S = _load("x094_sample_vllm", "tools/x094/sample_vllm.py")
C = sys.modules["x094_contract"]
PREREG = S.load_prereg()
REV = "a8d9e14432b2e8dd9df2a4d4e70f1ba9bc8d9b7b"


def _pins(tmp: Path) -> dict:
    return {m: {"revision": REV if "DeepSeek" in m else "f" * 40, "local_dir": str(tmp / "hub" / m)}
            for m in S.shortlisted(PREREG)}


def _rec(i: int, cond: str = "OPEN") -> dict:
    base = [] if cond == "OPEN" else [{"name": "Nat.add_zero", "render": "(n : ℕ) : n + 0 = n", "kind": "gold"}]
    r = {"pop": "v5e_test1000", "pin": "v5e", "cond": cond, "target": f"T.t{i}", "c": i, "module": "Mathlib.X",
         "family": "mathlib", "imports": ["Mathlib"], "preamble": "", "name": f"T.t{i}",
         "statement": f"(x₀ : ℕ) : x₀ + {i} = {i} + x₀", "base": base, "anon_map": {},
         "gold_proof": ":= Nat.add_comm _ _", "strata": {}}
    r["prompt_id"] = C.prompt_id(r)
    return r


def _write(path: Path, recs: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    return path


class FakeTok:
    chat_template = "{{ fake }}"

    def __init__(self):
        self.kwargs = []

    def apply_chat_template(self, messages, tokenize, add_generation_prompt, **kw):
        assert tokenize is False and add_generation_prompt is True
        self.kwargs.append(kw)
        return "".join(f"<{m['role']}>{m['content']}</{m['role']}>" for m in messages) + "<gen>"

    def __call__(self, text, add_special_tokens):
        assert add_special_tokens is False                     # the template writes its own specials
        return {"input_ids": list(range(len(text) // 8 + 1))}


class FakeEngine:
    instances: list["FakeEngine"] = []

    def __init__(self, local_dir, **kw):
        self.local_dir, self.kw, self.calls = local_dir, kw, []
        self.info = {"vllm": "0.11.0-fake", "torch": "2.8.0-fake", "cuda": "12.8"}
        FakeEngine.instances.append(self)

    def generate(self, reqs):
        self.calls.append(list(reqs))
        return [S.Out(f"```lean\ntheorem x : True := by\n  trivial -- {r.seed}\n```", 10 + r.draw,
                      "length" if r.draw == 3 else "stop") for r in reqs]


def _args(tmp: Path, prompts: Path, arm="DSP-nc", **kw):
    argv = ["sample", "--arm", arm, "--prompts", str(prompts), "--set-name", kw.pop("set_name", "s1"),
            "--out-root", str(tmp / "gen"), "--gpu-name", kw.pop("gpu", "NVIDIA GeForce RTX 4090"), "--chunk", "2"]
    for k, v in kw.items():
        flag = "--" + k.replace("_", "-")
        if v is True:
            argv.append(flag)
        elif isinstance(v, list):
            for x in v:
                argv += [flag, x]
        else:
            argv += [flag, str(v)]
    return S.parser().parse_args(argv)


def _run(tmp, prompts, **kw):
    FakeEngine.instances.clear()
    tok = FakeTok()
    rc = S.run_sample(_args(tmp, prompts, **kw), engine_factory=FakeEngine, tokenizer_factory=lambda d: tok,
                      prereg=PREREG, pins=_pins(tmp), log=lambda s: None)
    return rc, tok


def _records(out: Path) -> list[dict]:
    return [r for p in sorted(out.glob("shard-*.jsonl")) for r in C.read_jsonl(p)]


def test_a_pilot_writes_whole_prompt_shards_with_contract_records(tmp_path):
    prompts = _write(tmp_path / "p.jsonl", [_rec(i) for i in range(3)] + [_rec(0)])   # one duplicate id
    rc, _ = _run(tmp_path, prompts, pilot=True)
    assert rc == 0
    out = tmp_path / "gen" / "DSP-nc" / "s1"
    recs = _records(out)
    assert len(recs) == 3 * 4 and len(list(out.glob("shard-*.jsonl"))) == 2           # chunk 2 -> 2 shards
    for r in recs:
        assert tuple(r) == C.GENERATION_FIELDS
        assert r["model_served"] == REV and r["arm"] == "DSP-nc"
        assert r["meta"]["template_id"] == "dsp-v2-noncot/1" and r["meta"]["template_sha"] == S.T.DSP_NONCOT.sha
        assert r["meta"]["seed"] == S.sample_seed(r["prompt_id"], r["draw"])
        assert r["truncated"] == (r["draw"] == 3) and r["stop_reason"] == ("length" if r["draw"] == 3 else "stop")
        assert r["meta"]["dtype"] == "bfloat16" and r["meta"]["quantization"] is None
        assert r["meta"]["gpu"] == "NVIDIA GeForce RTX 4090" and r["meta"]["vllm"] == "0.11.0-fake"
        assert r["meta"]["max_tokens"] == 8192 and r["meta"]["max_model_len"] == 16384
        assert r["meta"]["max_tokens_effective"] == 8192 and not r["meta"]["cap_reduced"]
        assert r["meta"]["gpu_mem"] == 0.94                     # DSP-nc's tight KV fit (GEN)
    assert len({r["meta"]["seed"] for r in recs}) == len(recs)
    man = json.loads((out / "manifest.json").read_text())
    assert man["n"] == 4 and man["phase"] == "pilot" and man["revision"] == REV and man["precision"] == "bf16"
    assert (out / "DONE.json").is_file() and not list(out.glob(".*.tmp"))


def test_a_resumed_run_draws_only_what_is_missing_and_the_seeds_do_not_move(tmp_path):
    prompts = _write(tmp_path / "p.jsonl", [_rec(i) for i in range(5)])
    _run(tmp_path, prompts, max_prompts=2)
    out = tmp_path / "gen" / "DSP-nc" / "s1"
    assert not (out / "DONE.json").exists()                     # a smoke over N prompts never releases DONE
    first = {(r["prompt_id"], r["draw"]): r["meta"]["seed"] for r in _records(out)}
    (out / ".shard-00009.jsonl.tmp").write_text("{torn")        # a killed run's leftover
    rc, _ = _run(tmp_path, prompts)
    assert rc == 0
    eng = FakeEngine.instances[-1]
    drawn = {r.prompt_id for call in eng.calls for r in call}
    assert drawn == {_rec(i)["prompt_id"] for i in (2, 3, 4)}
    recs = _records(out)
    assert len(recs) == 5 * 40 and not list(out.glob(".*.tmp"))
    assert all(first[k] == s for k, s in ((( r["prompt_id"], r["draw"]), r["meta"]["seed"]) for r in recs)
               if k in first)
    assert (out / "DONE.json").is_file()
    rc, _ = _run(tmp_path, prompts)                              # complete: no engine is even built
    assert rc == 0 and not FakeEngine.instances


def test_a_resumed_run_under_another_configuration_is_refused(tmp_path):
    prompts = _write(tmp_path / "p.jsonl", [_rec(i) for i in range(3)])
    _run(tmp_path, prompts, max_prompts=1)
    with pytest.raises(SystemExit, match="U-4"):
        _run(tmp_path, prompts, kv_cache_dtype="fp8")
    with pytest.raises(SystemExit, match="U-4"):
        _run(tmp_path, prompts, pilot=True)


@pytest.mark.parametrize("arm,gpu,quant", [("Goe-8", "NVIDIA GeForce RTX 4090", "fp8"),
                                           ("DSP-cot", "NVIDIA GeForce RTX 4090", "fp8"),
                                           ("Pyth-4", "NVIDIA GeForce RTX 4090", None),
                                           ("Pyth-4", "NVIDIA GeForce RTX 5080", "fp8"),
                                           ("Kim-1.7", "NVIDIA GeForce RTX 5080", None)])
def test_precision_resolves_from_the_prereg_and_the_card(tmp_path, arm, gpu, quant):
    prompts = _write(tmp_path / "p.jsonl", [_rec(0)])
    rc, tok = _run(tmp_path, prompts, arm=arm, gpu=gpu, max_prompts=1)
    kw = FakeEngine.instances[-1].kw
    assert rc == 0 and kw["quantization"] == quant and kw["dtype"] == "bfloat16"
    assert kw["max_model_len"] == S.GEN[arm]["max_model_len"] and kw["temperature"] == S.GEN[arm]["temperature"]
    if arm == "Pyth-4":
        assert tok.kwargs == [{"enable_thinking": False}]


@pytest.mark.parametrize("arm,gpu", [("DSP-nc", "NVIDIA GeForce RTX 5080"), ("Goe-8", "NVIDIA GeForce RTX 5080"),
                                     ("Kim-1.7", "NVIDIA GeForce RTX 4090 Laptop GPU")])
def test_a_card_the_prereg_does_not_name_is_refused(tmp_path, arm, gpu):
    prompts = _write(tmp_path / "p.jsonl", [_rec(0)])
    with pytest.raises(SystemExit, match="registered for"):
        _run(tmp_path, prompts, arm=arm, gpu=gpu)


def _fake_smi(tmp: Path, body: str) -> str:
    p = tmp / "nvidia-smi"
    p.write_text("#!/bin/sh\n" + body + "\n")
    p.chmod(0o755)
    return str(p)


def test_without_pynvml_the_card_is_read_from_nvidia_smi_at_the_visible_index(tmp_path, monkeypatch):
    """2026-10-30: scmd-hf has no pynvml, so every GPU pilot read 'unknown' and refused its card in 12 s."""
    monkeypatch.setitem(sys.modules, "pynvml", None)              # `import pynvml` raises, as in scmd-hf
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "1")
    smi = _fake_smi(tmp_path, 'echo "$@" > "$(dirname "$0")/argv"; echo "NVIDIA GeForce RTX 5080"')
    assert S.gpu_name(smi=smi) == "NVIDIA GeForce RTX 5080"
    assert (tmp_path / "argv").read_text().split() == ["--query-gpu=name", "--format=csv,noheader", "-i", "1"]


def test_an_unreadable_card_is_refused_with_its_reasons_before_any_precision_rule(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "pynvml", None)
    name = S.gpu_name(smi=_fake_smi(tmp_path, 'echo "No devices were found" >&2; exit 6'))
    assert name.startswith("unknown (pynvml: ") and "rc 6: No devices were found" in name
    prompts = _write(tmp_path / "p.jsonl", [_rec(0)])
    for arm in ("Pyth-4", "DSP-nc"):                          # Pyth-4's precision depends on the card
        with pytest.raises(SystemExit, match=r"registered for .*No devices were found"):
            _run(tmp_path, prompts, arm=arm, gpu=name)


def test_the_card_subcommand_says_what_sample_would_decide(tmp_path, capsys):
    a = S.parser().parse_args(["card", "--gpu-name", "NVIDIA GeForce RTX 5080"])
    assert S.run_card(a, prereg=PREREG) == 1                     # DSP-nc / Goe-8 / DSP-cot are 4090-only
    rows = {r["arm"]: r for r in map(json.loads, capsys.readouterr().out.splitlines())}
    assert set(rows) == {x["id"] for x in PREREG["arms"] if x.get("precision")}
    assert rows["Pyth-4"]["ok"] and rows["Pyth-4"]["quantization"] == "fp8" and not rows["DSP-nc"]["ok"]
    a = S.parser().parse_args(["card", "--gpu-name", "NVIDIA GeForce RTX 4090", "--arm", "Goe-8"])
    assert S.run_card(a, prereg=PREREG) == 0
    with pytest.raises(SystemExit, match="no open-weight arm"):
        S.run_card(S.parser().parse_args(["card", "--arm", "Hk"]), prereg=PREREG)


def test_conditions_are_the_prereg_s_and_a_conditional_one_must_be_admitted(tmp_path):
    base = _write(tmp_path / "b.jsonl", [_rec(0, "BASE")])
    with pytest.raises(SystemExit, match="--admit"):
        _run(tmp_path, base, arm="Goe-8")
    assert _run(tmp_path, base, arm="Goe-8", admit=["BASE"], set_name="adm")[0] == 0
    man = json.loads((tmp_path / "gen" / "Goe-8" / "adm" / "manifest.json").read_text())
    assert man["admitted"] == ["BASE"]
    assert _run(tmp_path, base, arm="Pyth-4", pilot=True, set_name="pil")[0] == 0    # the pilot draws both
    with pytest.raises(SystemExit):
        _run(tmp_path, base, arm="DSP-nc-ANON")                                      # ANON arm: ANON only
    with pytest.raises(SystemExit, match="Claude arms"):
        _run(tmp_path, base, arm="Hk")


def test_a_long_prompt_runs_at_a_reduced_cap_and_only_one_leaving_no_room_is_a_counted_failure(tmp_path):
    long = _rec(1)
    long["statement"] = "(x₀ : ℕ) : " + " + ".join(["x₀"] * 400) + " = x₀"
    long["prompt_id"] = C.prompt_id(long)
    prompts = _write(tmp_path / "p.jsonl", [_rec(0), long])
    rc, _ = _run(tmp_path, prompts, max_model_len=S.MIN_ROOM + 100)    # room for a 100-token prompt only
    assert rc == 0
    recs = _records(tmp_path / "gen" / "DSP-nc" / "s1")
    over = [r for r in recs if r["prompt_id"] == long["prompt_id"]]
    assert len(over) == 40 and all(r["stop_reason"] == "prompt_too_long" and r["reply"] == "" for r in over)
    sent = {r.prompt_id for call in FakeEngine.instances[-1].calls for r in call}
    assert long["prompt_id"] not in sent
    ok = [r for r in recs if r["prompt_id"] != long["prompt_id"]]
    assert ok and all(r["meta"]["max_tokens_effective"] == S.MIN_ROOM + 100 - r["meta"]["prompt_tokens"]
                      and r["meta"]["cap_reduced"] for r in ok)


def test_gen_settings_cover_every_open_weight_arm_and_kimina_matches_the_prereg():
    open_arms = {a["id"] for a in PREREG["arms"] if "/" in a.get("model", "") and not a.get("api")}
    assert open_arms == set(S.GEN)
    kim = next(a for a in PREREG["arms"] if a["id"] == "Kim-1.7")
    assert {k: S.GEN["Kim-1.7"][k] for k in ("temperature", "top_p")} == kim["sampling"]
    assert S.GEN["Kim-1.7"]["max_tokens"] == 8096                       # the card's figure, not 8192
    for arm, g in S.GEN.items():
        assert g["max_model_len"] > g["max_tokens"] and g["source"], arm
        if arm not in ("Kim-1.7", "Pyth-4", "Goe-8"):                   # no published sampling -> B5 fallback
            assert (g["temperature"], g["top_p"]) == (1.0, 0.95) and g["unverified"], arm


def test_seeds_are_a_pure_function_of_prompt_and_draw():
    assert S.sample_seed("abc", 0) == S.sample_seed("abc", 0) != S.sample_seed("abc", 1)
    assert 0 <= S.sample_seed("abc", 5) < 2 ** 31


def test_nothing_here_imported_vllm():
    assert "vllm" not in sys.modules


def test_the_self_bound_stops_before_a_new_chunk_and_the_same_argv_resumes(tmp_path):
    prompts = _write(tmp_path / "p.jsonl", [_rec(i) for i in range(3)])
    rc, _ = _run(tmp_path, prompts, max_wall_s="0.000001")
    out = tmp_path / "gen" / "DSP-nc" / "s1"
    assert rc == 75 and not (out / "DONE.json").exists()
    assert len(_records(out)) <= 2 * 40                       # at most the chunk that started at t = 0
    assert _run(tmp_path, prompts)[0] == 0 and len(_records(out)) == 3 * 40
