---
name: tdd
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
---

# Test-Driven Development

Work red → green in vertical slices: one failing test, the least code that passes it, repeat. Each slice uses what the last one taught you.

- **The repo's testing standards rule.** Read its testing section (`CODING_STANDARDS.md`, `CONTRIBUTING.md` or the docs they point to) before the first test. It decides which behaviour deserves a test and at what level.
- **Choose the seam yourself**: the highest existing public interface where the behaviour is observable. Ask the user only when the work adds or changes a public interface that the spec leaves open.
- **See it red for the right reason.** The failure is the missing behaviour, not an import or a fixture. When the code already exists, revert or break the line and watch the test fail.
- **Expected values come from an independent source**: a literal, a worked example, the spec. A value recomputed the way the code computes it can never disagree with it.
- **Mock only external boundaries**, and give the mock behaviour the real dependency has: a recorded response, its docs or its types.

Refactoring belongs to the review stage, after green.
