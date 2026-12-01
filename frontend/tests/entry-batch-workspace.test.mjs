import assert from "node:assert/strict";
import { test } from "node:test";

import {
  ENTRY_BATCH_SECTIONS,
  decideEntryBatchOpening,
  entriesUrl,
  entryBatchFrameState,
  entryBatchKey,
  entryBatchLookupParams,
  entriesCountLabel,
  entryBatchUrl,
  groupBatchesByMonth,
  isRealDay,
  nextBatchNumberHint,
  newEntryBatchUrl,
  parseBatchNumber,
} from "../lib/finance/entry-batch-workspace.ts";

test("the empty screen has the frame and, on a phone, only the list", () => {
  const state = entryBatchFrameState("/finance/entries");
  assert.deepEqual([state.hasFrame, state.batchId, state.isNew, state.showListOnPhone, state.showPageOnPhone], [true, null, false, true, false]);
});

test("a new batch and an open batch show the page on a phone", () => {
  const created = entryBatchFrameState("/finance/entries/new");
  assert.deepEqual([created.hasFrame, created.isNew, created.batchId, created.showListOnPhone, created.showPageOnPhone], [true, true, null, false, true]);
  const open = entryBatchFrameState("/finance/entries/b1");
  assert.deepEqual([open.hasFrame, open.isNew, open.batchId, open.showListOnPhone, open.showPageOnPhone], [true, false, "b1", false, true]);
});

test("other finance routes are not the manual entry workspace", () => {
  for (const path of ["/finance", "/finance/statement", "/finance/accounts-payable", "/finance/entries/b1/extra", "/billing/entries", null]) {
    assert.equal(entryBatchFrameState(path).hasFrame, false, String(path));
  }
});

test("the urls and the two sections", () => {
  assert.equal(entriesUrl(), "/finance/entries");
  assert.equal(newEntryBatchUrl({ date: "2026-10-06", number: 150 }), "/finance/entries/new?date=2026-10-06&number=150");
  assert.equal(entryBatchUrl("b1"), "/finance/entries/b1");
  assert.deepEqual(ENTRY_BATCH_SECTIONS.map((section) => section.id), ["lote", "lancamentos"]);
});

test("a batch number is a whole number from 1 to the largest the API keeps", () => {
  assert.equal(parseBatchNumber("150"), 150);
  assert.equal(parseBatchNumber(" 7 "), 7);
  assert.equal(parseBatchNumber("2147483647"), 2147483647);
  for (const text of ["", "  ", "0", "-3", "1,5", "12a", "abc", "2147483648", "99999999999", null]) {
    assert.equal(parseBatchNumber(text), null, String(text));
  }
});

test("a day is real only when it exists in the calendar", () => {
  assert.equal(isRealDay("2026-10-06"), true);
  assert.equal(isRealDay("2028-02-29"), true);
  for (const text of ["", null, "2026-02-30", "2026-13-01", "06/10/2026", "2026-1-6"]) {
    assert.equal(isRealDay(text), false, String(text));
  }
});

test("the new batch screen reads the day and the number back from the url", () => {
  const read = (query) => entryBatchKey(new URLSearchParams(query));
  assert.deepEqual(read("date=2026-10-06&number=150"), { date: "2026-10-06", number: 150 });
  assert.equal(read("date=2026-10-06"), null);
  assert.equal(read("number=150"), null);
  assert.equal(read("date=2026-02-30&number=1"), null);
  assert.equal(read("date=2026-10-06&number=0"), null);
});

test("nothing opens until the day and the number are both valid", () => {
  assert.deepEqual(decideEntryBatchOpening("", "150", null), { kind: "waiting" });
  assert.deepEqual(decideEntryBatchOpening("2026-10-06", "", null), { kind: "waiting" });
  assert.deepEqual(decideEntryBatchOpening("2026-10-06", "abc", null), { kind: "waiting" });
  assert.deepEqual(decideEntryBatchOpening("2026-02-30", "150", { id: "b1", batch_date: "2026-10-06" }), { kind: "waiting" });
});

test("a number that does not exist opens the form of a new batch with that day and number", () => {
  assert.deepEqual(decideEntryBatchOpening("2026-10-06", "150", null), { kind: "new", key: { date: "2026-10-06", number: 150 } });
});

test("a number that exists on the typed day opens that batch", () => {
  assert.deepEqual(decideEntryBatchOpening("2026-10-06", "150", { id: "b1", batch_date: "2026-10-06" }), { kind: "open", batchId: "b1" });
});

test("the batch of a typed number is looked up inside the month of the typed day, because each month numbers from 1", () => {
  assert.deepEqual(entryBatchLookupParams({ date: "2026-12-01", number: 1 }), { number: 1, month: "2026-12-01", limit: 1 });
  // Any day of the month does: the API takes the month from it.
  assert.deepEqual(entryBatchLookupParams({ date: "2026-11-30", number: 1 }), { number: 1, month: "2026-11-30", limit: 1 });
});

test("a number that exists on another day says which day, and opens no form for the typed one", () => {
  assert.deepEqual(decideEntryBatchOpening("2026-10-07", " 150 ", { id: "b1", batch_date: "2026-10-06" }), {
    kind: "other-date",
    batchId: "b1",
    batchDate: "2026-10-06",
    number: 150,
  });
});

test("the batches of the list are split into months in the order the API gave, each month in one piece", () => {
  const rows = [
    { id: "a", batch_date: "2026-12-03" },
    { id: "b", batch_date: "2026-12-01" },
    { id: "c", batch_date: "2026-11-30" },
    { id: "d", batch_date: "2025-12-02" },
  ];
  assert.deepEqual(
    groupBatchesByMonth(rows).map((group) => [group.month, group.label, group.batches.map((batch) => batch.id)]),
    [
      ["2026-12", "dezembro de 2026", ["a", "b"]],
      ["2026-11", "novembro de 2026", ["c"]],
      ["2025-12", "dezembro de 2025", ["d"]],
    ]
  );
  assert.deepEqual(groupBatchesByMonth([]), []);
});

test("the size of a batch is said in words", () => {
  assert.equal(entriesCountLabel(0), "Sem lan\u00e7amentos");
  assert.equal(entriesCountLabel(1), "1 lan\u00e7amento");
  assert.equal(entriesCountLabel(12), "12 lan\u00e7amentos");
});

test("the hint names the month of the typed day and the next free number", () => {
  assert.equal(nextBatchNumberHint("2026-12-03", 7), "Pr\u00f3ximo n\u00famero livre em dezembro de 2026: 7");
  assert.equal(nextBatchNumberHint("2026-01-31", 1), "Pr\u00f3ximo n\u00famero livre em janeiro de 2026: 1");
});
