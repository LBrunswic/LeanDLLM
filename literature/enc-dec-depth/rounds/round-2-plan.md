# Round 2 — plan (2026-10-05)

| # | derived from | strategy | query or seed | what would change our view |
|---|---|---|---|---|
| 1 | `xue2021byt5`: "tiny vocabularies benefit from depth" (cited as Wies 2021). SCMD's V is 2,560 | named-work follow-up | Wies et al. 2021, *A vocabulary bottleneck in self-attention* (2105.03928) | If depth over width is favoured whenever V < d_model, the low-V argument pushes depth into **every** stack that reads tokens, the encoder included. That would weaken "starve the encoder". |
| 2 | Contradiction: ByT5 (heavy encoder) vs FiDO and T5Gemma (decoder bounds the hard part) | contradiction resolution | OpenBA (2309.10706): its shallow-encoder/deep-decoder choice is "motivated by empirical studies", which may include a split ablation for generation | A from-scratch split ablation for generative tasks, in either direction |
| 3 | Same contradiction; a deep-encoder/shallow-decoder production model | adversarial | AlexaTM 20B (2208.01448): its stated reason and any ablation | Evidence that encoder-heavy also wins on composed output |
| 4 | `lib:kasai2021deepshallow`: iterative decoders need depth | replication / extension | DisCo (2001.05136), Kasai's other iterative non-autoregressive model: any decoder-layer analysis | A second iterative-decoder data point |
| 5 | Gap: matched-FLOP encoder-decoder vs decoder-only, by task | named-work follow-up | Wang et al. 2022 (2204.05832) | Whether the encoder-decoder advantage is task-dependent at matched compute |
| 6 | Saturation check | citation snowballing | `KB chain`, min-votes 2. It returned 14 generic classics; only T5 (already `lib:raffel2020t5`) bears on the question | — (see the saturation section of the round-2 summary) |
