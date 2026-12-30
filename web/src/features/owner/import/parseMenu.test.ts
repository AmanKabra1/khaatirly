import { expect, test } from "vitest";
import { parseMenuText } from "./parseMenu";

test("reads headings, dotted leaders and Indian price styles", () => {
  const drafts = parseMenuText(`
    STARTERS
    Paneer Tikka .......... ₹240
    Chicken 65 - Rs. 280/-
    Egg Roll 90.50
    Drinks:
    Masala Chai 30
    7 Up 40
    ---
  `);

  expect(drafts.map((d) => [d.category, d.name, d.price, d.diet])).toEqual([
    ["STARTERS", "Paneer Tikka", "240", "veg"],
    ["STARTERS", "Chicken 65", "280", "nonveg"],
    ["STARTERS", "Egg Roll", "90.50", "egg"],
    ["Drinks", "Masala Chai", "30", "veg"],
    ["Drinks", "7 Up", "40", "veg"],
  ]);
});

test("returns nothing for text without prices", () => {
  expect(parseMenuText("Welcome to our cafe")).toEqual([]);
});
