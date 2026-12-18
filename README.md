# ambient-evals

A lightweight, general-purpose agent skill for growing living behavioral eval suites ambiently—one real bug fix at a time.

Instead of upfront test ceremony or brittle mock-heavy unit tests, `ambient-evals` turns real UX paper-cuts and boundary bugs discovered during interactive work into fast, permanent, black-box evals.

## With an agent

```bash
npx skills add mini-pylon/ambient-evals
```

## Layout

```text
skills/
└── ambient-evals/
    ├── SKILL.md
    └── references/
        ├── tui.md
        ├── cli.md
        ├── web.md
        └── io.md
tests/
├── grade.py
└── pressure-tests.md
```

## Contents

- [SKILL.md](skills/ambient-evals/SKILL.md) — trigger bar, guardrails, and core loop
- [references/tui.md](skills/ambient-evals/references/tui.md) — PTY geometry, keychords, bracketed paste, teardown
- [references/cli.md](skills/ambient-evals/references/cli.md) — subprocess argv, env isolation, exit codes, stdout/stderr
- [references/web.md](skills/ambient-evals/references/web.md) — viewport bounds, keyboard focus, interactive states, console hygiene
- [references/io.md](skills/ambient-evals/references/io.md) — Unicode/whitespace filenames, BOM/CRLF, malformed payloads, chunked streams
- [tests/pressure-tests.md](tests/pressure-tests.md) — clean-room A/B scenarios and calibration rules
- [tests/grade.py](tests/grade.py) — zero-dep mechanical grader (diffs, deps, runtime, revert-fix red check, ghost-justification check)

## License

[MIT](LICENSE)
