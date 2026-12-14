import { describe, expect, it } from "vitest";
import { STRINGS } from "../src/localize";

// Words spelled the same in both languages.
const SAME_IN_FRENCH = new Set(["entry"]);

describe("localize", () => {
  it("has every English string in French", () => {
    expect(Object.keys(STRINGS.fr).sort()).toEqual(Object.keys(STRINGS.en).sort());
  });

  it("translates every French string", () => {
    const untranslated = Object.entries(STRINGS.en)
      .filter(([key, text]) => STRINGS.fr[key as keyof typeof STRINGS.fr] === text)
      .map(([key]) => key)
      .filter((key) => !SAME_IN_FRENCH.has(key));
    expect(untranslated).toEqual([]);
  });

  it("keeps the same placeholders", () => {
    for (const [key, text] of Object.entries(STRINGS.en)) {
      const french = STRINGS.fr[key as keyof typeof STRINGS.fr];
      expect([...french.matchAll(/\{\w+\}/g)].map(String), key).toEqual(
        [...text.matchAll(/\{\w+\}/g)].map(String),
      );
    }
  });
});
