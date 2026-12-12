# TUI Boundary Recipe

Drive the terminal interface over a real PTY—never pipe plain stdin/stdout
or mock the key parser when the failure happened in raw terminal mode.

## Drive the real seam

- **PTY with zero new deps:** Reuse an existing PTY package if the repo
  already has one (`node-pty`, `creack/pty`, `portable-pty`). Otherwise
  use Python 3's stdlib (`pty.openpty`, `fcntl.ioctl` with `TIOCSWINSZ`,
  `select`) as a tiny in-test helper—available on macOS and Linux with
  zero package installs.
- **Explicit geometry:** Always set rows and columns via `TIOCSWINSZ` and
  matching `COLUMNS`/`LINES` env vars before spawning. Send `SIGWINCH`
  after updating `TIOCSWINSZ` when testing reflow or resize bugs.
- **Scrubbed terminal env:** Set `TERM=xterm-256color`, `HOME=<tmpDir>`,
  and `XDG_CONFIG_HOME=<tmpDir>`. Avoid inheriting user shell rc state,
  multiplexer vars (`TMUX`, `STY`), or ambient secrets.

## One-notch sibling families

| What broke | One-notch siblings to include |
| --- | --- |
| `Option+←` inserts literal `b` | `Option+←` (`\x1bb` / `\x1b[1;3D`), `Option+→` (`\x1bf` / `\x1b[1;3C`), line start/end (`Ctrl+A`/`Ctrl+E`) |
| Pasting multiline text auto-submits | Single-line paste, multiline paste (`\x1b[200~a\nb\x1b[201~`), empty paste |
| Narrow pane wraps badly / ghost caret | Narrow (`40x12`), standard (`80x24`), `SIGWINCH` narrow → wide → narrow |
| Escape sequence misread as bare `Esc` | Single write `\x1bb` vs. split write (`\x1b`, brief gap, `b`) |
| Exit leaves terminal mangled | Normal quit (`q` / `Ctrl+D`) and `Ctrl+C` both emit cursor show (`\x1b[?25h`), alt-screen exit (`\x1b[?1049l`), paste off (`\x1b[?2004l`) |

## Anti-flake & teardown rules

- **Poll for state, never `sleep` blindly:** Read the PTY master fd via
  `select` with a short deadline (≤1.5s) until a prompt or expected output
  token arrives.
- **Raw vs. stripped assertions:** Strip ANSI CSI/OSC sequences only when
  checking visible text. Assert against raw bytes when verifying cursor
  visibility, alt-screen teardown, or clear-line behavior.
- **Never leak a child or PTY fd:** Start the child in its own session
  (`start_new_session=True` / `setsid`). In `finally`, send `SIGTERM`,
  escalate to `SIGKILL` on the process group after ~200ms, reap the child,
  and close the master fd.

## Pattern

```python
import fcntl, os, pty, select, signal, struct, subprocess, tempfile, termios, time

def set_winsize(fd, rows, cols):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

def read_until(fd, needle, timeout=1.5):
    buf, deadline = b"", time.monotonic() + timeout
    while time.monotonic() < deadline:
        r, _, _ = select.select([fd], [], [], max(0.01, deadline - time.monotonic()))
        if not r:
            continue
        chunk = os.read(fd, 4096)
        if not chunk:
            break
        buf += chunk
        if needle in buf:
            return buf
    raise AssertionError(f"Timed out waiting for {needle!r}; got {buf!r}")

def test_bracketed_paste_does_not_submit():
    # Scar: pasting a multiline command over SSH auto-submitted after line 1
    master, slave = pty.openpty()
    set_winsize(slave, 24, 80)
    with tempfile.TemporaryDirectory() as tmp:
        env = {"PATH": os.environ["PATH"], "TERM": "xterm-256color", "HOME": tmp}
        proc = subprocess.Popen(
            ["./my-tui"], stdin=slave, stdout=slave, stderr=slave,
            env=env, cwd=tmp, start_new_session=True,
        )
        os.close(slave)
        try:
            read_until(master, b"> ")
            os.write(master, b"\x1b[200~line1\nline2\x1b[201~")
            out = read_until(master, b"line2")
            assert b"EXECUTED" not in out
            # One-notch sibling: single-line bracketed paste stays in buffer
            os.write(master, b"\x1b[200~ tail\x1b[201~")
            out2 = read_until(master, b"tail")
            assert b"EXECUTED" not in out2
        finally:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=0.5)
            except Exception:
                os.killpg(proc.pid, signal.SIGKILL)
            os.close(master)
```
