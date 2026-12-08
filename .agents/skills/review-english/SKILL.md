---
name: review-english
description: Review English prose for naturalness and fidelity to its source. Use as the reviewer for editorial checks and for separate requests to assess how English text appears to have been produced.
---

# Review English prose

## Editorial review

1. Read for the intended audience and genre. Check how ideas connect, whether the register holds, and whether repetitive transitions, boilerplate, or inflated language get in the reader's way. Consider the function of a phrase before asking for a change. Formal conventions and a consistent technical vocabulary may suit the job.
2. When a source is supplied, compare claims and supporting details. Check who did what, causation, timing, quantities, attribution, and qualifications. Verify any exact wording, references, code, and meaningful formatting. Check whether a judgment still concerns the same trait, action, or intention. Identify where a problem arose if it was already present in the source.
3. Return `Принято` or `Нужна правка` to the coordinator. Quote a short passage for each material issue, explain the problem, and give a specific direction for revision. Put fidelity and explicit requirements first.

## Blind origin assessment

Use this mode when asked to assess origin or to run a blind comparison. Judge each text on its own. Rate naturalness from 1 to 5. At 1, the writing needs substantial revision. At 3, it is readable with conspicuous rough spots. At 5, it reads naturally for the genre.

Offer a tentative origin guess. Use `human` for context-sensitive prose with a coherent voice. Use `generated` when independent cues converge, such as a formulaic argument, interchangeable claims, and unsupported amplification. Use `edited` when localized changes in voice or uneven editing best explain the writing. Use `uncertain` when the sample or evidence leaves equally plausible explanations. Account for formulaic genres, copy editing, translation, and text length.

Return `origin_guess`, `naturalness`, and brief `evidence` grounded in specific passages. Base editorial acceptance on naturalness and accuracy. Treat inferred origin as provisional.

## Sources

- [Authentext, editorial and detection guidance](https://github.com/edithatogo/authentext/blob/main/SKILL.md)
- [ARB, comparison of authored and rewritten texts](https://arxiv.org/abs/2607.29539)
- [Humanized but Still True?, audit of factual preservation](https://arxiv.org/abs/2611.00359)
