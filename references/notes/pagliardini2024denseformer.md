# pagliardini2024denseformer — DenseFormer: Enhancing Information Flow in Transformers via Depth Weighted Averaging

Matteo Pagliardini, Amirkeivan Mohtashami, Francois Fleuret, Martin Jaggi
arXiv:2402.02622 · v1 2024-02-04, v2 2024-03-21 · fetched 2026-08-07 · `pdf/2402.02622.pdf`
*No venue is stated on the arXiv abstract page; `xie2025mhc` §2.2 cites it as Pagliardini et al., 2024.*

## Substantiates

- **whitepaper §5.2 — the cheapest member of the macro-design family, and the one whose cost profile
  actually fits a single GPU.** DenseFormer adds a Depth-Weighted-Average after each block: layer
  `i` reads a learned weighted average of *all* `i + 1` previous block outputs plus the embedded
  input. No widened residual stream, no `n` streams, no mixing matrices.
- **C2 and §2.3 — data efficiency.** The one claim in this lane made directly about the
  repeated/limited-data regime SCMD lives in.
- **§5.2 depth** — a depth-substitution result to read against `levine2020depthwidth`,
  `liu2024mobilellm`, `lee2026loopmdm` and `carballo2026recursivemdm`, all already in the library.

## Verified quotes

> "a simple modification to the standard architecture that improves the perplexity of the model
> without increasing its size" — Abstract

> "DenseFormers are also more data efficient, obtaining much better performance when trained on the
> same amount of data than a standard model with a similar number of parameters." — §1

**This is the sentence that makes the whole Tier G.6 lane relevant to SCMD rather than aspirational.**
`prabhudesai2025diffusion` and `muennighoff2023scaling` are in the library because C2 asserts SCMD's
binding constraint is data, not parameters; an architecture change that improves performance *at
fixed data and fixed parameters* is the only kind that helps in that regime. HC and mHC make the
same structural bet and neither measures it in a data-constrained setting.

### The depth substitution, with the trade-off stated in the same breath

> "a 48 block DenseFormer performs similarly as a much deeper 72 block Transformer" — Fig. 3 caption

The caption continues that a 48-block `4×5`-DenseFormer matches the 72-block Transformer's
perplexity "while being 1.4× faster at inference". The `k×p` notation is dilation `k` and DWA period
`p` — the sparsified variants, which exist because full DWA at depth `d` is `O(d²)` connections.

## The cost argument, which is the opposite of HC's

> "these values are stored even when using the standard Transformer architecture. During training,
> the outputs of the blocks are kept in memory to allow backpropagation" — §3.1

> "Therefore, the total memory overhead of DenseFormer is negligible." — §3.1

**Compare this with `xie2025mhc` §3.2 and the contrast is the lane's most useful practical fact.**
HC widens the residual stream `n`-fold, so it *creates* activations that did not exist and pays
~`n×` memory traffic per layer; DeepSeek measured that as the binding cost at 27B and spent an
infrastructure programme getting it down to 6.7%. DWA *re-reads* activations the backward pass was
already retaining. The paper states the parameter count exactly:

> "At depth i the DWA module has i + 1 weights. Therefore, for a DenseFormer of depth d, the total
> number of additional parameters is" [`d(d+3)/2`. ] "For typical model depths (less than 100
> blocks), this represents at most an order of" [10³] "parameters, which is negligible when compared
> to the full size of the models." — §3.1

For SCMD that difference is decisive on paper. **DWA is defined within one stack**, and SCMD has two
— `pilot-40M` is 4 encoder + 6 decoder and `main-150M` is 6 + 8 — so applied per stack the cost is
`4·7/2 + 6·9/2 = 41` and `6·9/2 + 8·11/2 = 71` **scalars** **[d]**, with no new activation memory,
against HC `n = 4`'s fourfold residual stream. (Whether a *cross*-stack DWA is even meaningful is
the same unanswered geometry question `xiao2025muddformer`'s note raises; nothing in this lane
addresses an encoder-decoder.) **It is also why DenseFormer is
the weaker result** — it buys less, and at these depths (`d ≤ 14`) there is much less cross-layer
distance for a depth-weighted average to exploit than in the 48–72-block models it was measured on.

## Scale, and what does not transfer

**Validated at:** decoder-only autoregressive language models on OpenWebText2 and PG-19, at depths
up to 72 blocks, across several model sizes and sequence lengths; robustness across random seeds is
reported (§2, Fig. 5).

**Not measured here:** any encoder-decoder, any masked or diffusion objective, any model as shallow
as SCMD's 10–14 layers, and any model as small as 47M. The depth range is the specific worry: every
headline in the paper is a *deep* model result, and the mechanism's stated purpose is to raise "the
threshold where a gain can be observed from increasing depth" (§2), which is a claim about models
that are already deep enough to have a diminishing-returns problem. SCMD is on the other side of
that threshold — `liu2024mobilellm` says its 14 layers are already ~1 point below the depth optimum
at its parameter count.
