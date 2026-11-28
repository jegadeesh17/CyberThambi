import { describe, expect, it } from "vitest";
import { normalizeIndianMobile } from "./phone";

describe("normalizeIndianMobile", () => {
  it("AC-19 stores +91 followed by ten digits whether or not the prefix or spaces are typed", () => {
    expect(normalizeIndianMobile("9876543210")).toBe("+919876543210");
    expect(normalizeIndianMobile("+91 98765 43210")).toBe("+919876543210");
    expect(normalizeIndianMobile(" +919876543210 ")).toBe("+919876543210");
    expect(normalizeIndianMobile("6000000000")).toBe("+916000000000");
  });

  it.each([
    ["too short", "98765"],
    ["too long", "98765432101"],
    ["first digit 5", "5876543210"],
    ["first digit 0", "0876543210"],
    ["other country prefix", "+44 9876543210"],
    ["letters", "98765abcde"],
    ["empty", ""],
  ])("AC-20 rejects %s", (_label, input) => {
    expect(normalizeIndianMobile(input)).toBeNull();
  });
});
