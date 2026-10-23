"""TOML config loading: `include` resolution, dotted overrides, and the resolved hash.

WHY NOT HYDRA / OMEGACONF
─────────────────────────
`tomllib` is stdlib on 3.11+, so this costs nothing on either host. node1's training interpreter is
`/usr/bin/python3` with `--system-site-packages`, and every package we add there is a version-skew
axis and a thing that can shadow the measured torch build. A config system is not worth one.

WHAT "RESOLVED" MEANS AND WHY IT IS WHAT GETS HASHED
────────────────────────────────────────────────────
A tier file (`configs/pilot-40M.toml`) declares `include = "base.toml"` and overrides a handful of
keys; the CLI may override more. The *resolved* mapping — after includes and overrides — is the
thing that determines the run, so it is what `config_hash` covers. Two different files that resolve
identically are the same run; one file read with different overrides is not. Hashing the file bytes
instead would get both cases wrong.

The resolved mapping is HASHED, not stored: its `config_hash` is the run's (the store's run row and
the run's `start` event carry it, the run id its first 8 characters), so it DETECTS drift, and
reproducing the run reads the config at the run's `git_sha` with the same overrides. What a
checkpoint's `meta.json` carries inline is narrower — the training loop's own
`TrainConfig.resolved()` and that mapping's hash, which is not this one.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any, Mapping, MutableMapping, Sequence

from scmd.common import ids
from scmd.common.schemas import CONFIG_SCHEMA, require_schema

#: Reserved key. A tier file names its parent; the parent is resolved relative to the child's dir.
INCLUDE_KEY = "include"
#: Depth cap. A cycle would otherwise recurse until the stack dies with an unhelpful traceback.
MAX_INCLUDE_DEPTH = 8


class ConfigError(ValueError):
    """A config file is malformed, cyclic, or overrides a key that does not exist."""


def _deep_merge(base: Mapping[str, Any], over: Mapping[str, Any]) -> dict[str, Any]:
    """Recursive merge; `over` wins. Tables merge, scalars and arrays replace.

    Arrays REPLACE rather than concatenate. Element-wise merging of e.g. `tiers_allowed` would make
    an override that removes an entry impossible to express, and silently-growing lists are a
    classic config surprise.
    """
    out: dict[str, Any] = dict(base)
    for k, v in over.items():
        if isinstance(v, Mapping) and isinstance(out.get(k), Mapping):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_toml(path: str | Path, *, _depth: int = 0, _seen: tuple[Path, ...] = ()) -> dict[str, Any]:
    """Load a TOML file, resolving `include` chains parent-first.

    Order is parent-then-child so the child overrides, which is the only intuitive direction.
    """
    p = Path(path).resolve()
    if _depth > MAX_INCLUDE_DEPTH:
        raise ConfigError(f"include chain deeper than {MAX_INCLUDE_DEPTH} at {p}")
    if p in _seen:
        chain = " -> ".join(str(s) for s in (*_seen, p))
        raise ConfigError(f"cyclic include: {chain}")
    if not p.is_file():
        raise ConfigError(f"config not found: {p}")

    with p.open("rb") as fh:
        raw = tomllib.load(fh)

    parent_name = raw.pop(INCLUDE_KEY, None)
    if parent_name is None:
        return raw
    if not isinstance(parent_name, str):
        raise ConfigError(f"{p}: {INCLUDE_KEY} must be a string, got {parent_name!r}")
    parent = load_toml(p.parent / parent_name, _depth=_depth + 1, _seen=(*_seen, p))
    return _deep_merge(parent, raw)


def _coerce(text: str) -> Any:
    """Parse an override value with TOML's own scalar rules.

    Reusing the TOML parser rather than hand-rolling `int()`/`bool()` guessing means
    `--set optim.lr=3e-4` and `--set diffusion.p_tac=0.5` behave exactly as they would in the file,
    and `--set x=true` is a boolean rather than the string `"true"`.
    """
    try:
        return tomllib.loads(f"v = {text}")["v"]
    except tomllib.TOMLDecodeError:
        return text  # bare word: treat as a string, as TOML would with quotes


def apply_overrides(cfg: MutableMapping[str, Any], overrides: Sequence[str],
                    *, strict: bool = True) -> dict[str, Any]:
    """Apply `a.b.c=value` overrides.

    `strict=True` (the default) REFUSES to create a key that does not already exist. This is the
    important behaviour: a typo like `--set optim.lr_peak=3e-4` against a config whose key is
    `optim.peak_lr` would otherwise be accepted, change nothing, and produce a run that silently
    used the default learning rate while its report claimed otherwise.
    """
    out: dict[str, Any] = dict(cfg)
    for item in overrides:
        if "=" not in item:
            raise ConfigError(f"override {item!r} is not of the form key.path=value")
        dotted, _, text = item.partition("=")
        keys = [k for k in dotted.strip().split(".") if k]
        if not keys:
            raise ConfigError(f"override {item!r} has an empty key path")
        node: Any = out
        for k in keys[:-1]:
            if not isinstance(node, MutableMapping) or k not in node:
                if strict:
                    raise ConfigError(
                        f"override {dotted!r}: no such table {k!r}. Refusing to create it — a "
                        "typo'd override that silently does nothing is worse than an error."
                    )
                node = node.setdefault(k, {})  # type: ignore[union-attr]
            else:
                node = node[k]
        if not isinstance(node, MutableMapping):
            raise ConfigError(f"override {dotted!r}: {'.'.join(keys[:-1])} is not a table")
        if strict and keys[-1] not in node:
            raise ConfigError(
                f"override {dotted!r}: no such key {keys[-1]!r} "
                f"(available: {sorted(node)}). Refusing to create it."
            )
        node[keys[-1]] = _coerce(text.strip())
    return out


def resolve(path: str | Path, overrides: Sequence[str] = (), *,
            strict: bool = True) -> dict[str, Any]:
    """The full pipeline: includes, then overrides, then schema check. What a run actually uses."""
    cfg = apply_overrides(load_toml(path), overrides, strict=strict)
    require_schema("config", cfg.get("schema_version"), where=str(path))
    return cfg


def hash_of(resolved: Mapping[str, Any]) -> str:
    """`config_hash` of a resolved mapping — stable under key reordering by construction."""
    return ids.config_hash(resolved)


def describe(resolved: Mapping[str, Any]) -> str:
    """Human-readable dump for a report or a `--dry-run`. Canonical order, so diffs are readable."""
    lines: list[str] = []

    def walk(node: Mapping[str, Any], prefix: str) -> None:
        for k in sorted(node):
            v = node[k]
            if isinstance(v, Mapping):
                walk(v, f"{prefix}{k}.")
            else:
                lines.append(f"{prefix}{k} = {v!r}")

    walk(resolved, "")
    return "\n".join(lines)


__all__ = [
    "CONFIG_SCHEMA", "ConfigError", "apply_overrides", "describe", "hash_of", "load_toml", "resolve",
]
