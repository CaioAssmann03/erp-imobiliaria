import assert from "node:assert/strict";
import { test } from "node:test";

import { entryActions } from "../lib/finance/entry-actions.ts";

test("a manual entry that stands can be edited, deleted and reversed", () => {
  assert.deepEqual(entryActions({ origin: "manual", is_reversed: false, reversal_of: null }), { edit: true, remove: true, reverse: true, reason: null });
});

test("an automatic entry can only be reversed, and the page says why", () => {
  for (const origin of ["automatic_payable", "automatic_billing"]) {
    const actions = entryActions({ origin, is_reversed: false, reversal_of: null });
    assert.deepEqual([actions.edit, actions.remove, actions.reverse], [false, false, true], origin);
    assert.match(actions.reason ?? "", /Automático/);
  }
});

test("an entry that was reversed changes no more", () => {
  const actions = entryActions({ origin: "manual", is_reversed: true, reversal_of: null });
  assert.deepEqual([actions.edit, actions.remove, actions.reverse], [false, false, false]);
  assert.match(actions.reason ?? "", /Estornado/);
});

test("a reversal changes no more and cannot be reversed", () => {
  const actions = entryActions({ origin: "manual", is_reversed: false, reversal_of: "e1" });
  assert.deepEqual([actions.edit, actions.remove, actions.reverse], [false, false, false]);
  assert.match(actions.reason ?? "", /Estorno/);
});

test("being reversed comes first when an entry is both", () => {
  assert.match(entryActions({ origin: "automatic_payable", is_reversed: true, reversal_of: null }).reason ?? "", /Estornado/);
});
