# yu2025graph2token — Graph2text or Graph2token: A Perspective of Large Language Models for Graph Learning

Shuo Yu, Yingbo Wang, Ruolin Li, Guchun Liu, Yanming Shen (Dalian University of Technology),
Shaoxiong Ji (Technical University of Darmstadt), Bowen Li, Fengling Han, Xiuzhen Zhang, Feng Xia
(RMIT University)
2025 · arXiv:2501.01124 · fetched 2026-08-17 · `pdf/2501.01124.pdf`

## Substantiates

- **The taxonomy that gives the review its top-level split, and it is exactly SCMD's fork.** Every
  method for putting a graph into a language model is either **Graph2text** — render the structure
  as readable text the model tokenizes normally — or **Graph2token** — produce tokens or embeddings
  directly. SCMD's shipped signature encoding is Graph2text (the `DiscrTree` key path rendered as a
  compact string, then run through `ms16k`); candidate C6 is Graph2token. Naming the fork is what
  turns the review's menu from a list into a structure.
- **It is organised around the *transformation*, not the model**, which is the right axis for a
  project that trains its own model and cannot borrow anyone's. The four challenges it identifies
  during the transformation are the review's own cost columns in different words.
- **It is the only entry in this tier that is explicitly a practitioner's guideline for choosing
  between the two paradigms**, which is the question `doc/signature-tokenization.md` will have to
  answer and currently does not pose.

## Verified quotes

The taxonomy, abstract:

> "texts for LLMs to understand and analyze. Thus, we propose a novel taxonomy of LLM4graph methods in the view of the transformation. Specifically, existing methods can be divided into two paradigms: Graph2text and Graph2token, which transform graphs into texts or tokens as the input of LLMs, respectively." — abstract

The four challenges and the guideline, abstract:

> "four challenges during the transformation to systematically present existing methods in a problem-oriented perspective. For practical concerns, we provide a guideline for researchers on selecting appropriate models" — abstract

The definition of each paradigm, §1:

> "into two paradigms: Graph2text and Graph2token. Specifically, Graph2text transforms graph structures into readable text, allowing LLMs to understand and even directly apply to downstream" — §1

> "Concurrently, Graph2token transforms graphs into tokens or their embedding as the input" — §1

Why the transformation is the right axis, §1:

> "lies in how to transform graphs into texts. Thus, this review proposes a novel taxonomy of existing LLM4graph methodologies from the perspective of the transformation from graph to texts." — §1

## Caveats

- **Scale and setting: a 2025 survey of LLM-for-graph methods, 40 pages, all assuming a large
  pretrained language model.** Nothing here concerns training a small model from scratch, and the
  "guideline for selecting appropriate models" is a guideline for picking an LLM, which SCMD does
  not do.
- **A survey with no primary measurement**, and — at the time of archiving — carrying a placeholder
  DOI in its own citation block, so treat it as a preprint rather than a settled reference.
- **Its domain is attributed graphs — citation networks, molecules, knowledge graphs.** No formal
  mathematics, no term graphs, and the "text" it renders is natural-language description of
  adjacency, not source code of a statement. SCMD's Graph2text arm is unusual within this taxonomy
  precisely because the "text" is itself the object's canonical written form.
- **The four challenges are named at a level of generality that does not price anything.** Use the
  taxonomy; take the costs from the primaries and from SCMD's own fixtures.
