---
name: ambient-evals
description: Use ambiently whenever a user reports a behavioral surprise, UX paper-cut, or boundary bug during interactive work, or asks to lock in a behavior so it never regresses. Turns real friction into fast, living boundary evals without upfront test ceremony.
---

# ambient-evals

## Overview

A living behavioral eval suite grown one real fix at a time. Instead of
speculative unit tests or heavy eval harnesses, every earned bug fix leaves
behind one fast boundary-level check that reproduces how the user actually
experienced it.

## When to fire (high-signal bar)

Fire quietly when fixing:
- A behavioral surprise or UX paper-cut the user actually hit (keychords,
  paste, layout wrap, focus, parsing, empty/narrow states, exit codes).
- A boundary bug between systems (OS filename quirks, subprocess env leaks,
  API payloads, viewport overflow).
- Any regression that broke something previously working.

Do **not** fire on routine feature work, internal refactors, copy edits, or
exploratory prototypes before direction settles.

## Loop

1. **Locate or create one living suite.**
   Reuse the repo's existing test runner and conventions (`*.eval.test.*`,
   `evals/`, or `tests/evals.*`). Add zero new dependencies.
2. **Generalize one notch—no more.**
   Cover the broken case plus its immediate sibling family (e.g., `Option+←`
   pulls in `Option+→` and `Cmd+←/→`), never a speculative matrix.
3. **Test at the real boundary.**
   Drive the interface the user touches—PTY bytes for TUIs, subprocess
   stdout/exit for CLIs, real DOM/viewport for web UIs, real HTTP/payloads
   for APIs. Avoid mocking internal helpers.
4. **Stamp the scar.**
   Add a 1-line comment naming what actually broke so future agents never
   delete or soften the assertion.
5. **Prove red → green and stay fast.**
   Run the eval alone and with the suite. Keep each case under ~2s; use a
   minimal fixture or throwaway temp dir instead of booting the whole app.

## Recipes (`references/`)

- `tui.md` — PTY geometry, keychords, bracketed paste, cursor/mode teardown
- `cli.md` — subprocess flags, env isolation, exit codes, stdout/stderr shape
- `web.md` — viewport bounds, keyboard focus, interactive states, console clean
- `io.md` — unicode/whitespace filenames, malformed inputs, partial streams

## Never

- Ask permission on every bug fix or turn a 1-case eval into a discussion.
- Mock away the seam where the user actually felt the failure.
- Add slow (>3s), network-dependent, or flaky checks to the ambient suite.
- Leave temporary files, mutated user config, or background processes behind.
