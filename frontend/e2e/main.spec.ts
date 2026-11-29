import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import {
  LEVEL_WORD,
  MIC_LABEL_IDLE,
  S_EXAMPLES,
  S_NO_KEY,
  openMain,
  runSample,
  samples,
  screenshot,
  waitForConfig,
} from "./helpers";

test.describe("keyless main screen", () => {
  test("AC-33 AC-34 AC-72 loads without a key and reports voice off", async ({ page, request }) => {
    const config = await request.get("/api/config");
    expect(config.status()).toBe(200);
    expect(await config.json()).toEqual({ voice_enabled: false });

    await openMain(page);
    await expect(page.locator("html")).toHaveAttribute("lang", "ta");
    await expect(page.getByRole("button", { name: new RegExp(MIC_LABEL_IDLE) })).toBeVisible();
  });

  test("AC-35 the mic shows the no-key message and never starts recording", async ({ page }) => {
    await page.addInitScript(() => {
      const w = window as unknown as { __micCalls: number };
      w.__micCalls = 0;
      const devices = navigator.mediaDevices;
      if (devices) {
        devices.getUserMedia = () => {
          w.__micCalls += 1;
          return Promise.reject(new DOMException("blocked", "NotAllowedError"));
        };
      }
    });
    await openMain(page);
    await waitForConfig(page);
    await expect(page.locator("#mic-status")).toContainText(S_NO_KEY);

    // The button is aria-disabled when keyless, so Playwright would wait forever without force.
    await page.locator("button.mic").click({ force: true });
    await expect(page.locator("[role=timer]")).toHaveCount(0);
    const calls = await page.evaluate(() => (window as unknown as { __micCalls: number }).__micCalls);
    expect(calls).toBe(0);
  });

  test("AC-36 AC-37 keyless text gets a verdict; voice endpoints answer without a 5xx", async ({
    request,
  }) => {
    const check = await request.post("/api/check", { multipart: { text: samples[0].text } });
    expect(check.status()).toBe(200);
    const body = await check.json();
    expect(body.verdict.level).toBe("danger");
    expect(body.audio_base64).toBeNull();

    const audio = await request.post("/api/check", {
      multipart: {
        audio: { name: "voice.webm", mimeType: "audio/webm", buffer: Buffer.alloc(2048) },
      },
    });
    expect(audio.status()).toBe(200);
    expect((await audio.json()).notice).toBe("no_key");

    const speak = await request.post("/api/speak", { data: { text: "எச்சரிக்கை" } });
    expect(speak.status()).toBe(200);
    expect(await speak.json()).toEqual({ audio_base64: null, notice: "no_key" });

    const invalid = await request.post("/api/check", { multipart: { text: "   " } });
    expect(invalid.status()).toBe(400);
  });

  test("AC-74 the idle screen has no horizontal scroll", async ({ page }) => {
    await openMain(page);
    await waitForConfig(page);
    await expectNoHorizontalScroll(page);
  });

  test("?demo=off hides the examples", async ({ page }) => {
    await openMain(page, "?demo=off");
    await expect(page.getByRole("button", { name: S_EXAMPLES })).toHaveCount(0);
    await openMain(page);
    await expect(page.getByRole("button", { name: S_EXAMPLES })).toBeVisible();
  });
});

test.describe("verdict", () => {
  test("AC-38 AC-74 the digital-arrest sample shows a Danger verdict that fits the screen", async ({
    page,
  }, testInfo) => {
    await openMain(page);
    await waitForConfig(page);
    await screenshot(page, testInfo, "idle");

    await runSample(page, "digital-arrest");
    const card = page.locator("article.verdict");
    await expect(card).toHaveClass(/verdict--danger/);
    await expect(card.locator("h2")).toHaveText(LEVEL_WORD.danger);
    await expect(card.locator("header svg")).toBeVisible();
    expect(await card.locator(".chip").count()).toBeGreaterThan(0);
    await expect(card.locator("a[href='tel:1930']")).toBeVisible();
    // With no family number saved, the family button asks to set one up.
    await expect(card.locator(".actions button")).toBeVisible();

    await expectNoHorizontalScroll(page);
    await expectNothingClipped(page);
    await screenshot(page, testInfo, "verdict-danger");
  });

  test("AC-69 AC-70 text is at least 20 px and touch targets at least 56 px", async ({ page }) => {
    await openMain(page);
    await waitForConfig(page);
    await expectSizes(page);
    await runSample(page, "digital-arrest");
    await expectSizes(page);
  });

  test("AC-71 axe finds no serious or critical violations on any level", async ({ page }) => {
    await openMain(page);
    await waitForConfig(page);
    await expectNoAxeViolations(page);

    for (const sample of samples) {
      await openMain(page);
      await runSample(page, sample.id);
      await expectNoAxeViolations(page);
    }
  });

  test("AC-73 keyboard focus is visible on every control", async ({ page }) => {
    await openMain(page);
    await waitForConfig(page);
    await runSample(page, "digital-arrest");
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    const seen = new Set<string>();
    for (let step = 0; step < 14; step += 1) {
      await page.keyboard.press("Tab");
      const info = await page.evaluate(() => {
        const el = document.activeElement as HTMLElement | null;
        if (!el || el === document.body) return null;
        const style = getComputedStyle(el);
        return {
          id: `${el.tagName}:${el.className}:${el.textContent?.slice(0, 20)}`,
          outlined: style.outlineStyle !== "none" && parseFloat(style.outlineWidth) >= 2,
        };
      });
      if (!info) continue;
      expect(info.outlined, `no visible focus outline on ${info.id}`).toBe(true);
      seen.add(info.id);
    }
    expect(seen.size).toBeGreaterThanOrEqual(5);
  });

  test("no verdict is green and nothing says the message is safe", async ({ page }) => {
    for (const sample of samples) {
      await openMain(page);
      await runSample(page, sample.id);
      const cls = await page.locator("article.verdict").getAttribute("class");
      expect(cls).toMatch(/verdict--(danger|suspicious|not_sure)/);

      const text = (await page.locator("body").innerText()).toLowerCase();
      expect(text).not.toMatch(/\bsafe\b/);

      const greens = await findGreenColors(page);
      expect(greens, `green colours found after ${sample.id}`).toEqual([]);
    }
  });
});

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => ({
    doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    body: document.body.scrollWidth - document.documentElement.clientWidth,
  }));
  expect(overflow.doc).toBeLessThanOrEqual(0);
  expect(overflow.body).toBeLessThanOrEqual(0);
}

/** No visible control extends past the left or right edge of the viewport. */
async function expectNothingClipped(page: Page): Promise<void> {
  const clipped = await page.evaluate(() => {
    const width = document.documentElement.clientWidth;
    return [...document.querySelectorAll<HTMLElement>("button, a[href], textarea")]
      .map((el) => ({ name: el.textContent?.trim().slice(0, 30), rect: el.getBoundingClientRect() }))
      .filter(({ rect }) => rect.width > 0 && (rect.left < -0.5 || rect.right > width + 0.5))
      .map(({ name }) => name);
  });
  expect(clipped).toEqual([]);
}

async function expectSizes(page: Page): Promise<void> {
  const report = await page.evaluate(() => {
    const small: string[] = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const text = node.textContent?.trim();
      const el = node.parentElement;
      if (!text || !el) continue;
      const box = el.getBoundingClientRect();
      if (box.width === 0 || box.height === 0) continue;
      const size = parseFloat(getComputedStyle(el).fontSize);
      if (size < 20) small.push(`${size}px "${text.slice(0, 30)}"`);
    }

    const targets: string[] = [];
    const selector = "button, a[href], textarea, input, select, summary, [role=button]";
    for (const el of document.querySelectorAll<HTMLElement>(selector)) {
      const box = el.getBoundingClientRect();
      if (box.width === 0 || box.height === 0) continue;
      const min = el.classList.contains("mic") ? 72 : 56;
      if (box.width < min - 0.5 || box.height < min - 0.5) {
        const label = el.textContent?.trim().slice(0, 30);
        targets.push(`${Math.round(box.width)}x${Math.round(box.height)} (min ${min}) ${el.className} "${label}"`);
      }
    }
    return { small, targets };
  });
  expect(report.small, "text under 20 px").toEqual([]);
  expect(report.targets, "touch targets too small").toEqual([]);
}

async function expectNoAxeViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const serious = results.violations.filter(
    (violation) => violation.impact === "serious" || violation.impact === "critical",
  );
  expect(
    serious.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`),
  ).toEqual([]);
  // Contrast is what AC-71 asks for, so no impact level is accepted for it.
  expect(results.violations.filter((v) => v.id === "color-contrast")).toEqual([]);
}

/** Resolves every computed colour through a canvas, so any colour syntax is read as RGB. */
async function findGreenColors(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const ctx = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    if (!ctx) throw new Error("no canvas context");
    const toRgba = (value: string): [number, number, number, number] => {
      ctx.clearRect(0, 0, 1, 1);
      ctx.fillStyle = "#000";
      ctx.fillStyle = value;
      ctx.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
      return [r, g, b, a];
    };
    const isGreen = ([r, g, b, a]: [number, number, number, number]) => {
      if (a < 40) return false;
      const max = Math.max(r, g, b);
      const min = Math.min(r, g, b);
      if (max - min < 30 || max !== g) return false;
      const hue = 60 * (2 + (b - r) / (max - min));
      return hue > 80 && hue < 170;
    };
    const found = new Set<string>();
    for (const el of document.querySelectorAll<HTMLElement>("body, body *")) {
      const style = getComputedStyle(el);
      for (const prop of ["color", "backgroundColor", "borderTopColor", "outlineColor"] as const) {
        if (isGreen(toRgba(style[prop]))) found.add(`${el.tagName}.${el.className} ${prop}=${style[prop]}`);
      }
    }
    return [...found];
  });
}
