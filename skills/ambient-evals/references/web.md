# Web Boundary Recipe

Drive the real rendered DOM and viewport through the harness the repo
already uses—never mock away layout, focus, or event ordering, and never
install a browser engine just to add one ambient eval.

## Drive the real seam

- **Use what is already installed:**
  - If the repo has Playwright, Vitest browser mode, Cypress, or
    Puppeteer, drive a real viewport for layout/overflow, focus, and
    interaction bugs.
  - If the repo only has jsdom/happy-dom, use it for DOM event-order,
    ARIA, and keyboard-focus bugs—skip layout geometry assertions that
    jsdom cannot compute honestly (don't fake `getBoundingClientRect`).
  - If the repo has no web test runner at all, stay quiet unless the user
    explicitly asked to lock the behavior in.
- **Stay under 2s per case:** Reuse one running dev/preview server and
  browser instance across the suite, and load the minimal route or fixture
  state directly instead of walking through multi-page setup.
- **Keep it offline:** Stub external API/asset routes at the browser
  network boundary if needed so tests never hit live third-party hosts.

## One-notch sibling families

| What broke | One-notch siblings to include |
| --- | --- |
| Mobile horizontal overflow on long title | Failing viewport (e.g. `375x667`) with unbroken long token/URL, plus normal content (`scrollWidth <= clientWidth`) |
| `Escape` fails to close modal or loses focus | `Escape` closes and restores focus to trigger, `Tab` cycles inside modal, backdrop click closes |
| `Enter` submits form during multiline/IME edit | `Enter` submits when valid, `Shift+Enter` inserts newline, `Enter` while composing does not submit |
| Empty list or single item breaks layout | 0 items, 1 item, overflowing list—no overlap and no console errors |
| Sticky header/toast blocks clicking a button | Target element's rect sits within viewport and `elementFromPoint` hits the control (not an overlay) |

## Anti-flake & teardown rules

- **Watch console and uncaught errors:** Attach `pageerror` and
  `console` (`type === "error"`) listeners before navigation and assert
  zero unexpected errors at the end of the case.
- **Wait on UI state, never fixed timers:** Use locator/state assertions
  (`toBeVisible`, `toBeFocused`, `waitForFunction`) instead of
  `waitForTimeout`.
- **Freeze motion and viewport:** Set explicit viewport dimensions and
  `reducedMotion: "reduce"` so geometry checks don't race CSS transitions.
- **Prefer structural geometry over pixel snapshots:** Check
  `scrollWidth <= clientWidth`, bounding-box non-overlap, and focus target
  rather than brittle full-page screenshots that break on font rendering.

## Pattern

```ts
import { test, expect } from "@playwright/test";

test("mobile nav does not overflow on unbroken project names", async ({ page }) => {
  // Scar: long repo slug without spaces pushed the action button off-screen at 375px
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 375, height: 667 });

  for (const name of ["superlongunbrokenprojectslugwithoutanyspaces2026", "short"]) {
    await page.goto(`/fixture/nav?name=${encodeURIComponent(name)}`);
    const action = page.getByRole("button", { name: "Share" });
    await expect(action).toBeVisible();

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    const box = await action.boundingBox();
    expect(overflow).toBe(false);
    expect(box && box.x + box.width <= 375).toBe(true);
  }

  expect(errors).toEqual([]);
});
```
