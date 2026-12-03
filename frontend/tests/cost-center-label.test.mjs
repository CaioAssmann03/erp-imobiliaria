import assert from "node:assert/strict";
import { test } from "node:test";

import { costCenterInline, costCenterLabel } from "../lib/format/format.ts";

test("a sub-conta shows its code, with zeros, before its name", () => {
  assert.equal(costCenterLabel(0, "Normal"), "0000 · Normal");
  assert.equal(costCenterLabel(12, "Fundo de reserva"), "0012 · Fundo de reserva");
  assert.equal(costCenterLabel(undefined, "Normal"), "0000 · Normal");
});

test("inside a line that already separates its parts with a dot the code has no dot of its own", () => {
  assert.equal(costCenterInline(0, "Normal"), "0000 Normal");
  assert.equal(["Condomínio Sol", costCenterInline(12, "Fundo de reserva"), "Nº 7"].join(" · "), "Condomínio Sol · 0012 Fundo de reserva · Nº 7");
});
