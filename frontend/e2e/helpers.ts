import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, type Page, type TestInfo } from "@playwright/test";
import samples from "../src/samples.json" with { type: "json" };
import {
  FAMILY_NUMBER_ERROR,
  FAMILY_SAVE,
  LEVEL_WORD,
  MIC_LABEL_IDLE,
  S_CHECK,
  S_EXAMPLES,
  S_NO_KEY,
} from "../src/texts";

export {
  FAMILY_NUMBER_ERROR,
  FAMILY_SAVE,
  LEVEL_WORD,
  MIC_LABEL_IDLE,
  S_CHECK,
  S_EXAMPLES,
  S_NO_KEY,
  samples,
};

export const SCREENSHOT_DIR = fileURLToPath(new URL("../../.ui-review/m1/", import.meta.url));

/** Opens the screen with the consent notice already dismissed. */
export async function openMain(page: Page, query = ""): Promise<void> {
  await page.addInitScript(() => {
    window.localStorage.setItem("cyberThambi.consent", "1");
  });
  await page.goto(`/${query}`);
  await expect(page.locator("#check-text")).toBeVisible();
}

/** Waits until the voice config has loaded, so the mic dock is in its final state. */
export async function waitForConfig(page: Page): Promise<void> {
  await expect(page.locator("#mic-status span:not(.dock__timer)")).not.toBeEmpty();
}

export async function runSample(page: Page, id: string): Promise<void> {
  const sample = samples.find((item) => item.id === id);
  if (!sample) throw new Error(`Unknown sample ${id}`);
  await page.getByRole("button", { name: S_EXAMPLES }).click();
  await page.getByRole("button", { name: sample.label }).click();
  await expect(page.locator("article.verdict")).toBeVisible();
}

export async function screenshot(page: Page, testInfo: TestInfo, name: string): Promise<string> {
  mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const path = `${SCREENSHOT_DIR}${name}-${testInfo.project.name}.png`;
  await page.screenshot({ path, fullPage: true });
  return path;
}
