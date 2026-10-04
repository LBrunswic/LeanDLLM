# Evidence for `doc/v5e-view-build-2026-10-04.md`

The files at this level are the **4A release**'s (`b0e240dc…`); `b5/` holds the **Phase B build 5**
release's (`0b031c70…`), which the `[S43e]` figures pin (its own README below).

There are two development views of the v5e-mathlibonly 4A release, both at the `symbols` stage:
- `standin`: the cst2k stand-in, which carries the term family. This is the view the `[S43e]`
  figures are measured on.
- `cst2k`: cst2k's base. It has no term-family entry yet (O1), and it writes the fit text of the
  merges.

The shards stay on node1 under `/data/scmd/scratch/v5e/view/` (`v5e-ml-4a-dev`, `v5e-ml-4a-cst2k`),
and so do the fit text (`fit/`) and the term family's streams (`o1/`). Every file here is small and
quoted by the note. `SHA256SUMS` covers every file.

| file | what | made by |
|---|---|---|
| `standin.manifest.json`, `cst2k.manifest.json` | each shard's manifest: view_id, tokenizer, features and fallbacks, the Article 7 accounting, universe counts. The per-file hashes are left to the shards | `cli2 build` |
| `standin.build.log`, `cst2k.build.log` | the builds' logs | the same |
| `standin.splits.json`, `cst2k.splits.json` | each split assignment's statistics and its audit | `cli2 splits` |
| `standin.audit.json` | the `[S43e]` keys of the stand-in view | `cli2 audit --rows 20000` |
| `standin.probes.json` | the tell probes, per draw | `cli2 probes --rows 20000 --h-rows 5000` |
| `cst2k.fit_text.json` | the fit text's sidecar: comment check, sha256, counts, population | `cli2 fit-text` |
| `term_family.census.json` | the term family's symbol census, for cst2k's O1 | `cli2 term-symbols` |
| `*.time` | `/usr/bin/time -v` of each step | — |

Reproduce on node1, from the commit the note names:

```
S="systemd-run --user --scope -q -p MemoryMax=16G nice -n 10 ionice -c2 -n7 env PYTHONNOUSERSITE=1"
R=/data/scmd/scratch/v5e/ml/release
V=/data/scmd/scratch/v5e/view/v5e-ml-4a-dev;   C=config/views/v5e-mathlibonly-4a.toml
VC=/data/scmd/scratch/v5e/view/v5e-ml-4a-cst2k; CC=config/views/v5e-mathlibonly-4a-cst2k.toml
$S python -m scmd.data.view.cli2 build  --spec $C --database $R --out $V
$S python -m scmd.data.view.cli2 splits --spec $C --view $V
$S python -m scmd.data.view.cli2 cores  --view $V                      # writes config/views/cores/
$S python -m scmd.data.view.cli2 audit  --spec $C --view $V --database $R --rows 20000
$S python -m scmd.data.view.cli2 probes --spec $C --view $V --rows 20000 --h-rows 5000
$S python -m scmd.data.view.cli2 term-symbols --view $V --out /data/scmd/scratch/v5e/view/o1/term_streams.jsonl
$S python -m scmd.data.view.cli2 build  --spec $CC --database $R --out $VC
$S python -m scmd.data.view.cli2 splits --spec $CC --view $VC
$S python -m scmd.data.view.cli2 fit-text --spec $CC --view $VC --out /data/scmd/scratch/v5e/view/fit/fit_text.txt
```

## `b5/`: the Phase B release, build 5 (`0b031c70…`)

The same two views of build 5: `v5e-ml-b5` (the stand-in) and `v5e-ml-b5-cst2k` (cst2k's base), under
`/data/scmd/scratch/v5e/view/`. The cst2k view takes the stand-in view's split (`cli2 splits --reuse`).
The D7 lists the audit and probes read are built from the stand-in view's train split, and committed
as `config/views/cores/`.

| file | what | made by |
|---|---|---|
| `head`, `measure_phaseb.sh` | the commit and working tree the pipeline ran at, and the pipeline | — |
| `pipeline.log` | each step's exit status and time | the same |
| `standin.manifest.json`, `cst2k.manifest.json` | each shard's manifest (view_id, tokenizer, features, no fallback, the Article 7 accounting, universe counts) | `cli2 build` |
| `build.log`, `build-cst2k.log` | the builds' logs | the same |
| `standin.splits.json`, `cst2k.splits.json` | the split's statistics and audit; the cst2k one says which view it was assigned on | `cli2 splits`, `cli2 splits --reuse` |
| `standin.audit.json` | the `[S43e]` keys | `cli2 audit --rows 20000` |
| `standin.probes.json` | the tell probes, per draw | `cli2 probes --rows 20000 --h-rows 5000` |
| `cst2k.fit_text.json` | the fit text's record: comment check, sha256, counts, population | `cli2 fit-text` |
| `term_family.census.json` | the term family's symbol census, for cst2k's O1 | `cli2 term-symbols` |
| `*.time` | `/usr/bin/time -v` of each step | — |

Reproduce on node1, from the commit in `head`:

```
doc/v5e-view-build-2026-10-04/b5/measure_phaseb.sh b5 /data/scmd/scratch/v5e/ml/release-b5 \
    config/views/v5e-mathlibonly-b5.toml config/views/v5e-mathlibonly-b5-cst2k.toml
```

The script runs, one job at a time: `build`, `splits`, `cores --out <scratch>`, `audit`, the cst2k
`build`, `splits --reuse`, `fit-text`, `probes`, `term-symbols`. The fit text is
`/data/scmd/scratch/v5e/view/fit-b5/fit_text.txt`, with its record `fit_text.json` beside it.
