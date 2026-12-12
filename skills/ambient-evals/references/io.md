# I/O Boundary Recipe

Feed real bytes, real temp files on disk, or real HTTP request/response
payloads through the actual parser, file handler, or route—never pass
pre-parsed objects or mocked `fs` that skip encoding, path, or framing
seams.

## Drive the real seam

- **Encode tricky characters explicitly:** Always construct invisible or
  non-ASCII bytes with escapes (`\u202f`, `\uFEFF`, `\r\n`,
  `Buffer.from([0xff, 0xfe])`)—never paste raw invisible characters into
  test source where editors, linters, or git normalize them away.
- **Real temp files, clean teardown:** Materialize real files inside
  `mkdtemp` and remove the temp dir in `finally`. Never write fixtures
  into the repo working tree or fixed `/tmp/<name>` paths.
- **In-process HTTP or ephemeral ports:** Prefer invoking the app's
  request handler directly (`app.fetch(new Request(...))`,
  `httptest.NewRecorder()`, `TestClient`) or bind `127.0.0.1:0` and close
  in `finally`. Never hardcode ports or make external network calls.

## One-notch sibling families

| What broke | One-notch siblings to include |
| --- | --- |
| macOS screenshot `U+202F` space breaks path handling | `U+202F` narrow no-break space, regular space, quotes/parens, leading dash (`-file.png`), non-ASCII |
| CRLF or UTF-8 BOM breaks parser | `\r\n`, `\uFEFF` BOM prefix, missing final newline, 0-byte empty file |
| Multi-byte UTF-8 or delimiter split across chunks | 1-byte/mid-codepoint split (e.g. 4-byte emoji cut across chunks), `\r` / `\n` split, EOF without trailing `\n` |
| Malformed payload triggers 500 or uncaught throw | Empty body, truncated JSON, `null` vs. omitted key, wrong `Content-Type` |
| Failed write leaves truncated target file | Mid-write error preserves previous contents and removes any `.tmp` sibling |

## Anti-flake & teardown rules

- **Mind OS filesystem semantics:** macOS APFS is typically
  case-insensitive and preserves Unicode differently from Linux ext4;
  assert the exact path/content contract without relying on case-sensitive
  filename collisions.
- **Bound adversarial inputs:** Reproduce size or nesting edge cases with
  the smallest payload that triggers the bug—keep runtime well under 1s.
- **Verify raw wire/file state:** Re-read the written file bytes or raw
  HTTP status, headers, and body rather than trusting an in-memory return
  value alone.

## Pattern

```js
import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadAttachment } from "../src/attachments.js";

test("loads filenames containing macOS narrow no-break space and sibling quirks", () => {
  // Scar: dragging a macOS screenshot failed because of U+202F before "AM"
  const dir = mkdtempSync(join(tmpdir(), "eval-io-"));
  try {
    const names = [
      "Screenshot 2026-12-11 at 9.41.00\u202fAM.png",
      "regular space (1).png",
      "-leading-dash.png",
      "caf\u00e9 \u2728.png",
    ];
    for (const name of names) {
      const fullPath = join(dir, name);
      writeFileSync(fullPath, Buffer.from([0x89, 0x50, 0x4e, 0x47]));
      const result = loadAttachment(fullPath);
      assert.equal(result.name, name);
      assert.equal(result.bytes.length, 4);
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
```
