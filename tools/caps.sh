# Resource caps for this workstation. `source tools/caps.sh` before a long local job.
#
# WHY THIS FILE EXISTS RATHER THAN A NOTE SOMEWHERE
# ────────────────────────────────────────────────
# The sampler campaign runs many short GPU jobs while the maintainer is using the same machine, and
# "cap it to 6 threads" has to survive being typed once. Every knob below is a per-process
# environment variable, so nothing here needs root and nothing persists past the shell.
#
# CPU: 6 threads. `taskset` is the only HARD cap and the variables below are advisory per library —
# torch's intra-op pool, OpenMP, MKL and OpenBLAS each read their own. MEASURED after sourcing this:
# `torch.get_num_threads()` is 6 (it reads `OMP_NUM_THREADS` at import) but
# `torch.get_num_interop_threads()` is still 24, because the inter-op pool has NO environment
# variable — only `torch.set_num_interop_threads()`, which must be called before the first parallel
# region and therefore cannot be set from a shell. `taskset -c 0-5` is what actually bounds it, and
# that is why the wrapper below exists rather than the exports alone being called the cap.
export OMP_NUM_THREADS=6
export MKL_NUM_THREADS=6
export OPENBLAS_NUM_THREADS=6
export NUMEXPR_NUM_THREADS=6
export VECLIB_MAXIMUM_THREADS=6
export TOKENIZERS_PARALLELISM=false
export SCMD_NUM_THREADS=6
#
# GPU: 35%. There is no single knob, so this is TWO caps and they bound different resources —
# quoting one as "35% of the GPU" would be wrong in both directions.
#
#   * MEMORY — `SCMD_GPU_MEM_FRACTION` reaches `torch.cuda.set_per_process_memory_fraction`, a hard
#     ceiling: an allocation past it raises rather than swapping or evicting. This is the cap that
#     actually protects a co-resident job.
#   * COMPUTE — `CUDA_MPS_ACTIVE_THREAD_PERCENTAGE` bounds SM occupancy, and it is honoured ONLY
#     under an MPS daemon. `nvidia-smi -q` reports `Compute Mode: Default` on both hosts, so as
#     things stand this variable is inert and the compute share is whatever the scheduler gives.
#     It is exported anyway so that starting MPS is the only remaining step, not a re-derivation.
#
# The honest summary: memory is capped at 35%, compute is capped only under MPS, and the practical
# lever for "leave the machine usable" is the memory ceiling plus one job at a time (which the
# `$data_root/locks/gpu0.lock` flock already enforces for `needs_gpu` queue jobs).
export SCMD_GPU_MEM_FRACTION=0.35
export CUDA_MPS_ACTIVE_THREAD_PERCENTAGE=35
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

# `taskset -c 0-5` is the hard CPU cap; use `scmd_capped <cmd>` to get it without retyping.
scmd_capped() { taskset -c 0-5 "$@"; }
