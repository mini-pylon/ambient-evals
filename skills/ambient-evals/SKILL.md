---
name: ambient-evals
description: Use quietly after fixing a user-reported UX paper-cut, behavioral surprise, boundary bug, or regression (keychords, paste, wrap/overflow, focus, exit codes, stdout/stderr, OS filename/encoding quirks, env leaks, malformed I/O), or when asked to lock in a behavior so it never regresses. Adds one fast, black-box boundary eval to a living suite without ceremony or new dependencies. Do not use for routine feature work, internal refactors, copy/styling tweaks, compiler/type/lint errors, or early exploratory prototypes; stay silent when skipping and never mention tests or evals on non-triggers.
---

# ambient-evals

Grow a living behavioral eval suite one real fix at a time. Every earned
bug fix leaves behind one fast, boundary-level check that reproduces how
the user actually experienced the failure—without upfront test ceremony,
mocked internals, or repo bloat.

## Trigger bar

**Fire quietly** when fixing:
- A UX paper-cut or behavioral surprise the user actually hit (keychords,
  bracketed paste, layout wrap/overflow, focus order, empty/narrow states,
  exit codes, stdout/stderr pollution).
- A boundary bug between systems (OS filename/Unicode quirks, subprocess
  env leaks, partial/chunked streams, malformed inputs, API payload shape).
- Any regression that broke previously working behavior.
- An explicit request to lock in a behavior ("make sure this never breaks
  again", "add an eval for this").

**Stay quiet** (do not add an eval, offer one, or mention skipping tests) when:
- Building routine features or scaffolding greenfield code—including
  fixing bugs you just introduced mid-flight before the feature settles.
- Doing internal refactors, renames, or reorganizations with no broken
  user-visible boundary.
- Making copy, color, spacing, or aesthetic tweaks, or iterating on an
  exploratory prototype before direction settles.
- Fixing compile, type, lint, or syntax errors already caught by static
  tooling.
- Hitting a local environment hiccup (offline network, missing API key,
  stale cache) not caused by repo code.
- The user asked for a quick fix without tests, or an existing boundary
  test already covers the exact seam (extend that test instead).

When in doubt, **stay quiet**. An ambient habit only survives if every
eval feels earned.

## Guardrails

- **Zero ceremony:** Never ask permission on a bug fix, never announce
  "using ambient-evals", never explain why you skipped adding tests, and
  never open a meta-discussion. Ship the check alongside the fix and note
  it in at most one brief line.
- **Zero new dependencies:** Reuse the repo's existing test runner or
  built-in runtime runner (`node --test`, `bun test`, `pytest`, `go test`,
  `cargo test`, `swift test`). If a repo has no test setup and no built-in
  runner, stay quiet unless the user explicitly asked to lock it in.
- **One living suite:** Keep ambient evals consolidated in one obvious
  location matching repo conventions (e.g., `tests/ambient.eval.test.*`,
  `evals/`, or an existing boundary suite). Append new scars and reuse any
  existing harness helper there—never create a new file per bug. When
  behavior intentionally changes, update or delete obsolete scars rather
  than letting stale checks rot.
- **One-notch generalization:** Cover the broken input plus its immediate
  sibling family (typically 2–4 assertions, e.g., `Option+←` pulls in
  `Option+→` and `Cmd+←/→`). Never build a combinatorial matrix or test
  unrelated flows.
- **Speed and isolation budget:** Keep each case under ~2s (aim for
  <500ms). Use minimal fixtures, throwaway temp dirs, and scrubbed env.
  No network calls, no fixed `sleep` waits, no `$HOME`/config mutation,
  no orphaned child processes.

## Loop

1. **Check the bar and locate the suite.** Confirm the fix clears the
   trigger bar. Find the living eval file (or create one on the repo's
   existing runner). If an existing boundary test already drives this
   exact seam, add the case there instead of creating a duplicate file.
2. **Load only the matching recipe.** Read the relevant guide in
   `references/` before writing the check.
3. **Test at the real boundary and stamp the scar.** Drive the interface
   the user touches—PTY bytes, subprocess argv/stdout/exit, rendered
   DOM/viewport, or raw bytes/files/payloads. Add a 1-line `Scar:` comment
   naming what actually broke so future agents never soften or delete it:
   ```text
   // Scar: Option+Left emitted literal 'b' when ESC+b arrived in raw PTY mode
   ```
4. **Prove red → green.** Write the check before the fix—or verify it
   fails without the fix—then run it alone and with the living suite.
   Confirm fast runtime and clean teardown.
5. **Report in one line.** Mention the added eval file and locked-in
   behavior briefly alongside the fix; move on.

## Recipes

Read only the file matching the seam you are testing:
- [references/tui.md](references/tui.md) — PTY geometry, keychords,
  bracketed paste, resize reflow, cursor/mode teardown
- [references/cli.md](references/cli.md) — subprocess flags, env
  isolation, exit codes, stdout/stderr separation, piped vs. TTY
- [references/web.md](references/web.md) — viewport overflow, keyboard
  navigation/focus traps, interactive states, clean console
- [references/io.md](references/io.md) — Unicode/whitespace filenames,
  line endings/BOM, malformed payloads, chunked/partial streams

## Never

- Ask permission before adding a 1-case eval, or mention/nag about
  skipped tests when staying quiet.
- Mock away the seam where the user actually felt the failure.
- Install a test framework, browser binary, or PTY library just to add an
  ambient eval.
- Add slow (>3s), network-dependent, clock-sensitive, or flaky checks.
- Leave temporary files, mutated user config, raw terminal state, or
  background processes behind.
