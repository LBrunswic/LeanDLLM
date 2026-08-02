# zhang2026reflective — Multi-Turn Reflective Masking Elicits Reasoning in Mask Diffusion Models

Yanming Zhang, Yihan Bian, Jingyuan Qi, Lifu Huang, Tianyi Zhou
arXiv:2606.16700 · fetched 2026-08-01 · `pdf/2606.16700.pdf`

## Substantiates
- **whitepaper claim C3.** The independent statement of C3's own mechanism: that an MDM can edit
  locally where an AR model must regenerate a suffix. C3 argues this from first principles and cites
  no paper for the mechanism itself; this is one.
- **§6 — the repair loop as multi-turn.** SCMD's loop is `r = 4` rounds of re-mask-and-re-denoise.
  This paper studies exactly that shape — iterative revision over multiple turns with the earlier
  output retained as context — and reports what makes it work.

## Verified quotes
The mechanism claim, which is C3's claim stated by someone else:

> "the masking mechanism in Mask Diffusion Models (MDMs) naturally supports explicit local edits on
> previous outputs, allowing selective refinement without discarding previous answers and generating
> another from scratch"

> "Reflective Masking (RM), which elicits such an intrinsic reasoning capability in MDMs via
> lightweight post-training"

> "History Reference, a parameter-free mechanism that leverages intermediate denoising states during
> revision"

Reported to outperform standard masking baselines across text generation, Sudoku and image editing.
Note the Sudoku result sits in the same task family `ye2025beyond` uses to argue **C1**.

## Caveats
- **"via lightweight post-training" is the same caveat as `yu2026revise`.** Two independent 2026
  papers reach the conclusion that multi-turn revision in MDMs needs a training stage aimed at
  revision, not just an inference-time procedure. C3 claims the absence of a second *model*, which
  survives; the absence of a second *training stage* does not, on this evidence. Consider whether
  §6's repair loop needs a post-training step in the budget.
- **History Reference is the interesting free part.** It is parameter-free and uses intermediate
  denoising states — SCMD's repair loop currently discards everything except the surviving proof
  text and the error message. If revision quality depends on retaining denoising state across
  rounds, `RepairLoop(rounds=4)`'s interface has to carry it, and that is a design decision better
  made at S10 than discovered at S15.
- **No formal-mathematics evaluation.** Text, Sudoku and image editing. The transfer to Lean is
  assumed, not shown.
