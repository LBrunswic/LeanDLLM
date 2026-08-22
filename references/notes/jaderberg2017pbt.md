# jaderberg2017pbt — Population Based Training of Neural Networks

Max Jaderberg and Valentin Dalibard and Simon Osindero and Wojciech M. Czarnecki and Jeff Donahue and Ali Razavi and Oriol Vinyals and Tim Green and Iain Dunning and Karen Simonyan and Chrisantha Fernando and Koray Kavukcuoglu
DeepMind technical report · arXiv:1711.09846 · fetched 2026-08-09 · `pdf/1711.09846.pdf`

## Substantiates
- **Schedule-as-search, which is the one axis SCMD has decided rather than searched.** The cosine
  is a *decided object*: `bergsma2025d2z` ranks its rung as dominated, and
  `A-provenance.tex` grades the schedule row CONTRADICTED. PBT is what searching over the schedule
  itself would look like.

## Verified quotes

> "Importantly, PBT discovers a schedule of hyperparameter settings rather than following the
> generally sub-optimal strategy of trying to find a single fixed set to use for the whole
> course of training." — Abstract

> "In this work we present Population Based Training (PBT), a simple asynchronous optimisation
> algorithm which effectively utilises a fixed computational budget to jointly optimise a
> population of models and their hyperparameters to maximise performance." — Abstract

## Caveats

**Not affordable here and the note says so.** PBT trains a *population* concurrently; SCMD has one
GPU and arms run in sequence. It is held for the framing — that a single fixed set of
hyperparameters for the whole run is "generally sub-optimal" — not as a method to adopt.
