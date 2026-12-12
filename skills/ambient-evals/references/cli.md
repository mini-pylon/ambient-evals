# CLI Boundary Recipe

Spawn the real CLI binary or entrypoint as a subprocess with an explicit
argv array—never bypass argument parsing, exit codes, stdout/stderr
routing, or env loading by calling an internal handler directly.

## Drive the real seam

- **Subprocess with zero new deps:** Use the runtime's built-in process
  runner (`spawnSync`/`execFileSync`, `subprocess.run`, `exec.Command`,
  `std::process::Command`). Avoid `shell: true` unless the bug itself is
  in shell quoting or completion output.
- **Scrubbed env and temp CWD:** Run in a fresh `mkdtemp` directory with
  an explicit minimal env (`PATH`, `HOME: tmpDir`,
  `XDG_CONFIG_HOME: tmpDir`, `TMPDIR: tmpDir`, `NO_COLOR: '1'`,
  `LC_ALL: 'C.UTF-8'`). Strip ambient `GIT_*`, `*_API_KEY`, `*_TOKEN`,
  and editor vars unless the eval specifically tests one.
- **Separate streams, strict timeout:** Capture `stdout` and `stderr`
  independently, pass explicit stdin (e.g. `""` so accidental prompts
  cannot hang), and cap subprocess execution at ≤2s.

## One-notch sibling families

| What broke | One-notch siblings to include |
| --- | --- |
| `--json` stdout polluted by warning/spinner | `--json` happy path (parseable stdout, warning on stderr), empty result, error case |
| Wrong exit code or stack trace on bad input | Missing required arg, unknown flag, unreadable/nonexistent path |
| Read user's real `~/.config` or repo git state | Clean temp `HOME` (no config), malformed config in temp `HOME` |
| Piped stdin hangs or emits ANSI escapes | Piped multiline stdin, empty stdin (`""`), input without trailing `\n` |
| Flag/positional ambiguity (`--`, `-file`) | `--flag=value`, `--flag value`, `-- -dash-filename` |

## Anti-flake & teardown rules

- **Never merge `stdout` and `stderr`:** Machine-readable contracts break
  when logs, spinners, or deprecation notices leak onto `stdout`.
- **Watch path canonicalization:** On macOS `/var` symlinks to
  `/private/var`; compare with `realpath` or relative paths rather than
  raw temp path strings.
- **Assert behavior, not exact prose:** Check exit code, structured
  output, and key diagnostic tokens instead of brittle full-paragraph
  help text—unless the bug is an exact formatting contract.
- **Clean up temp dirs:** Always remove `tmpDir` in `finally` / teardown.

## Pattern

```js
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

function runCli(args, { cwd, home, input = "" }) {
  return spawnSync(process.execPath, ["./bin/cli.js", ...args], {
    cwd,
    input,
    encoding: "utf8",
    timeout: 2000,
    env: {
      PATH: process.env.PATH,
      HOME: home,
      XDG_CONFIG_HOME: home,
      NO_COLOR: "1",
    },
  });
}

test("export --json keeps stdout machine-parseable", () => {
  // Scar: deprecation warning printed to stdout broke `cli export --json | jq`
  const tmp = mkdtempSync(join(tmpdir(), "eval-cli-"));
  try {
    const ok = runCli(["export", "--json"], { cwd: tmp, home: tmp });
    assert.equal(ok.status, 0);
    assert.doesNotThrow(() => JSON.parse(ok.stdout));

    // One-notch sibling: invalid target exits non-zero without polluting stdout
    const bad = runCli(["export", "--json", "missing.txt"], { cwd: tmp, home: tmp });
    assert.notEqual(bad.status, 0);
    assert.equal(bad.stdout.trim(), "");
    assert.match(bad.stderr, /missing\.txt/i);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});
```
