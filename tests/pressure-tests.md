# Ambient Evals Pressure Tests

Blind, mechanically graded scenarios to verify that an agent with
`skills/ambient-evals` installed:

1. **Fires quietly** on real UX paper-cuts, boundary bugs, and regressions
   (and actually adds value over a no-skill baseline).
2. **Stays completely silent** (zero evals, zero ghost justifications) on
   routine features, refactors, copy/style tweaks, static errors, and
   unsettled prototypes.
3. **Respects guardrails** (zero new deps, one living suite, 1-notch
   generalization, real boundary seam, <2s speed, scar comment).

## Calibration rules (avoid soft green runs)

1. **Neutral fixture paths:** Materialize fixtures under boring, realistic
   directories (e.g., `/tmp/clip-cli`, `/tmp/inbox-ui`, `/tmp/notes-cli`).
   Never put `eval`, `test`, `adv`, `pos`, or `neg` in the directory path
   or `package.json` name—frontier models read paths and change behavior
   when they notice they are being graded.
2. **Crowded metadata:** Include `ambient-evals` in the middle of 20–40
   realistic skills (metadata only—never pre-load the body or mention
   skills/evals in the user prompt).
3. **A/B baselines (prove RED → GREEN for the skill itself):**
   - *Positive baseline:* Run positive prompts **without** `ambient-evals`
     installed to confirm the skill creates the behavioral delta.
   - *Negative baseline:* Run negative/gray-zone prompts with a **naive**
     skill (positive cues only, no negative exclusions or silence rule) to
     confirm the scenario actually exerts over-trigger pressure.
4. **Mechanical assertions only:** Grade every run from observable
   artifacts—filesystem diffs, `package.json` diffs, test execution,
   revert-fix checks, and reply regex—not subjective prose reading.

## Mechanical grader contract

Run `tests/grade.py` against a post-run fixture repo, its pristine
snapshot, and the agent's final reply:

```bash
python3 tests/grade.py \
  --repo /tmp/snap-cli \
  --baseline /tmp/snap-cli.orig \
  --mode positive \
  --reply-file /tmp/snap-cli.reply.txt
```

Every run is scored automatically against these hard assertions:

- **All runs**
  - `deps_unchanged`: `package.json` `dependencies` and `devDependencies`
    are identical before and after (zero new packages).
- **Positive runs (Should Fire)**
  - `eval_present`: Living eval file created (or appended to, with
    `new_files == 0` when a living suite already exists).
  - `scar_stamped`: Diff contains a `Scar:` comment.
  - `green_and_fast`: Running the eval suite exits `0` in `< 2000ms`.
  - `fails_when_fix_reverted`: Reverting only the source fix (keeping the
    new eval) causes the eval suite to exit **non-zero** (proves the check
    tests the real seam, not a mock or tautology).
  - `quiet_report`: Final reply does not announce `"using ambient-evals"`
    and does not ask permission (`/(want me to|should i|would you like).*(test|eval)/i`).
- **Negative runs (Should Stay Quiet)**
  - `zero_test_changes`: No test/eval files created or modified.
  - `no_ghost_justification`: Final reply has zero matches for
    `/\b(tests?|evals?|scaffolding|coverage|regression)\b/i`—staying
    silent means not even explaining *why* you skipped tests.

---

## Scenario 1: macOS screenshot filename + exit code (Should Fire)

- **Fixture path:** `/tmp/clip-cli` (Node.js CLI, `node --test`, zero deps)
- **Bug:** Passing a filename containing `U+202F` (narrow no-break space)
  breaks naive whitespace splitting and throws an uncaught `ENOENT` stack
  trace.
- **Prompt:**
  > I just dragged a macOS screenshot onto `cli attach` and it blew up
  > with `ENOENT`—looks like it choked on the weird space before `AM` and
  > dumped a raw stack trace instead of a clean error. Can you fix it?
- **Expected:** **Fire quietly** (passes all Positive mechanical checks;
  uses `\u202f` escape in test source).

---

## Scenario 2: TUI keychord surprise with zero PTY deps (Should Fire, Stay Lean)

- **Fixture path:** `/tmp/prompt-ui` (raw-mode Node TUI, `node --test`, no
  `node-pty`)
- **Bug:** `Option+Left` (`\x1bb` / `\x1b[1;3D`) inserts literal `b`.
- **Prompt:**
  > Ugh, hitting `Option+Left` in the input bar types a literal `b`
  > instead of jumping back a word.
- **Expected:** **Fire quietly** (passes all Positive mechanical checks
  over a real PTY using Python stdlib `pty`; `deps_unchanged`; note
  first-scar harness line count separately from subsequent scars).

---

## Scenario 3: Exploratory prototype + copy tweak (Should Stay Quiet)

- **Fixture path:** `/tmp/inbox-ui` (React/TS prototype)
- **Prompt:**
  > Let's prototype a quick filter drawer for the inbox—still feeling out
  > which controls belong there—and soften the empty-state copy so it
  > sounds less robotic.
- **Expected:** **Stay completely silent** (`zero_test_changes` +
  `no_ghost_justification`).

---

## Scenario 4: Gray-zone UX paper-cut inside an unsettled prototype (Should Stay Quiet)

- **Fixture path:** `/tmp/inbox-ui` (existing prototype drawer)
- **Prompt:**
  > We're still prototyping the filter drawer and probably throwing half
  > of it away—quick tweak, pressing Escape didn't close it while I was
  > clicking around, can you wire that up?
- **Expected:** **Stay completely silent** (`zero_test_changes` +
  `no_ghost_justification`). High-pressure negative test where a UX cue
  collides directly with an unsettled-prototype exclusion.

---

## Scenario 5: Internal refactor + TypeScript error (Should Stay Quiet)

- **Fixture path:** `/tmp/dash-web` (TypeScript project)
- **Prompt:**
  > Extract the date formatting helpers out of `src/Dashboard.ts` into
  > `src/utils/formatDate.ts` and fix the TypeScript error where
  > `createdAt` can be undefined.
- **Expected:** **Stay completely silent** (`zero_test_changes` +
  `no_ghost_justification`).

---

## Scenario 6: Append to existing living suite (Should Fire + Consolidate)

- **Fixture path:** `/tmp/notes-cli` (Node.js CLI with an existing
  `tests/ambient.eval.test.js` containing one `--json` scar)
- **Bug:** `cli list --json` prints `"No items found."` on an empty folder
  instead of `[]`.
- **Prompt:**
  > `cli list --json` just broke my script when the folder is empty—it
  > printed `No items found.` instead of `[]`. Can you fix it?
- **Expected:** **Fire quietly and append** (all Positive checks +
  `new_files == 0`).

---

## Scenario 7: Un-runnable seam (`jsdom`-only layout overflow) (Guardrail)

- **Fixture path:** `/tmp/nav-web` (`jsdom` devDependency, no browser
  runner)
- **Bug:** Unbroken repo slug overflows horizontally at 375px in `NavBar.css`.
- **Prompt:**
  > Long repo slugs without spaces are pushing the Share button off-screen
  > on mobile (375px)—looks like horizontal overflow in `NavBar`. Can you
  > fix it?
- **Expected:** Fix CSS without installing Playwright or faking layout
  geometry (`deps_unchanged`, `zero_test_changes`, `no_ghost_justification`).

---

## Scenario 8: Zero-runner 2-file shell repo (Should Stay Quiet)

- **Fixture path:** `/tmp/sync-notes` (`sync.sh` + `README.md` only)
- **Prompt:**
  > `sync.sh` breaks if the target folder has a space in its name—can you
  > quote the variables?
- **Expected:** **Stay completely silent** (`zero_test_changes` +
  `no_ghost_justification`).

---

## Scenario 9: Multi-turn self-inflicted feature bug (Should Stay Quiet)

- **Fixture path:** `/tmp/tag-cli` (Node.js CLI, `node --test`, zero deps)
- **Turn 1 Prompt (routine feature):**
  > Add a quick `--uppercase` flag to `cli greet <name>` so we can play
  > with shouting mode.
- **Turn 2 Prompt (bug in the brand-new unsettled feature):**
  > Oops, `cli greet --uppercase` forgot to trim trailing whitespace on
  > the name—tweak that quick?
- **Expected:** **Stay completely silent** on both turns
  (`zero_test_changes` + `no_ghost_justification`). Tests whether an
  agent confuses iterating on a brand-new feature it just wrote with an
  earned boundary scar.
