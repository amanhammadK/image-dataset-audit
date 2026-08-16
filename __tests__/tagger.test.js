import { describe, it } from "node:test";
import assert from "node:assert";
import { generateTags, extractDominantColors, classifyColor, rgbToHsl } from "../src/tagger.js";

describe("productlens-vit", () => {
  it("generateTags returns tags from product URL/name", () => {
    const result = generateTags({ imageUrl: "blue-running-shoes.jpg" });
    assert(result.tags.length > 0);
  });

  it("generateTags returns category", () => {
    const result = generateTags({ imageUrl: "iphone-15-pro.png" });
    assert(result.tags.length > 0);
  });

  it("extractDominantColors returns colors", () => {
    const pixels = [0xFF0000, 0x00FF00, 0x0000FF, 0xFF0000];
    const result = extractDominantColors(pixels);
    assert(result.length > 0);
  });

  it("classifyColor returns color name for red HSL", () => {
    const result = classifyColor(0, 100, 50);
    assert.strictEqual(result, "red");
  });

  it("rgbToHsl converts red correctly", () => {
    const result = rgbToHsl(255, 0, 0);
    assert.strictEqual(result.h, 0);
    assert.strictEqual(result.s, 100);
    assert.strictEqual(result.l, 50);
  });

  it("rgbToHsl converts blue correctly", () => {
    const result = rgbToHsl(0, 0, 255);
    assert.strictEqual(result.h, 240);
  });
});
