---
name: design-review
description: Use before writing a new source file, a feature, or a change to files the project calls never a small fix, in a project that has the guardrails (_guardrails/ and docs/rules/design-review.md).
---

# A design before the code

1. Read `docs/rules/design-review.md` and the other rules named in `_guardrails/project.py` in full.
2. Does the change give other numbers than before? Measure on real, recorded data first, in every place that uses them.
3. Write `<date>-<name>-design.md` in the folder `DESIGNS` of `_guardrails/project.py`: what was asked for in the user's words, how it is built, the tests that come first, what is left out, and
   `## Design review` with a row for each question in `QUESTIONS` of `_guardrails/project.py`. Where "SOLID and patterns" is among them, go through the tables in `docs/rules/structure.md`: name a pattern only with the problem it solves here. Name every new or grown file by its path from the root.
4. Have it checked by someone who did not write it: the user, a colleague, or a fresh agent that is given the design, the rules and the code, and not your reasoning. Ask it for a verdict and for what is
   missing. Work its findings in, then fill in "Checked by" with who, when and what they found. Never fill it in for a check that did not take place.
5. Tell the user what is left out. Then write the first failing test.
