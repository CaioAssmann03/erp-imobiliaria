import assert from "node:assert/strict";
import { test } from "node:test";

import { completionKey, firstMatch } from "../lib/filters/search-combobox.ts";

const options = [
  { value: "c1", label: "0001 · Residencial Jardim das Acácias" },
  { value: "c2", label: "0002 · Edifício Vista Mar" },
  { value: "c6", label: "0006 · Residencial Bosque Verde" },
  { value: "p1", label: "Maria Souza · 123.456.789-00" },
];

test("the text picks the first option it describes, without accents or capitals", () => {
  assert.equal(firstMatch(options, "res")?.value, "c1");
  assert.equal(firstMatch(options, "ACACIAS")?.value, "c1");
  assert.equal(firstMatch(options, "  vista ")?.value, "c2");
  assert.equal(firstMatch(options, "edificio vista")?.value, "c2");
});

test("numbers pick by the digits of the code or of the document", () => {
  assert.equal(firstMatch(options, "0006")?.value, "c6");
  assert.equal(firstMatch(options, "2")?.value, "c2");
  assert.equal(firstMatch(options, "123456")?.value, "p1");
});

test("a text no option describes picks nothing", () => {
  assert.equal(firstMatch(options, "zzz"), undefined);
  assert.equal(firstMatch([], "res"), undefined);
});

const key = (name, extra = {}) => ({ key: name, shiftKey: false, ctrlKey: false, altKey: false, metaKey: false, isComposing: false, ...extra });

test("Tab and Enter complete the typed text, and only them", () => {
  assert.equal(completionKey(key("Tab")), "tab");
  assert.equal(completionKey(key("Enter")), "enter");
  for (const other of ["a", "0", " ", "ArrowDown", "Escape", "Backspace"]) assert.equal(completionKey(key(other)), null, other);
});

test("Shift+Tab goes back, and an Enter with a modifier or inside an accent or IME composition is not ours", () => {
  assert.equal(completionKey(key("Tab", { shiftKey: true })), null);
  for (const modifier of ["shiftKey", "ctrlKey", "altKey", "metaKey", "isComposing"]) assert.equal(completionKey(key("Enter", { [modifier]: true })), null, modifier);
});
