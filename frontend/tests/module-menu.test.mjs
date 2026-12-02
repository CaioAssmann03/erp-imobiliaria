import assert from "node:assert/strict";
import { test } from "node:test";

import { activeModule, APP_MODULES, isItemActive, MENU_ITEMS, menuColumns } from "../lib/navigation/module-menu.ts";

const moduleOf = (key) => APP_MODULES.find((appModule) => appModule.key === key);
const itemsOf = (key) => moduleOf(key).groups.flatMap((group) => group.items);
const labelsOf = (key) => itemsOf(key).map((item) => item.label);

test("the active module follows the URL", () => {
  assert.equal(activeModule("/dashboard"), "home");
  assert.equal(activeModule("/"), null);
  assert.equal(activeModule("/condominiums/abc"), "condominiums");
  assert.equal(activeModule("/finance/accounts-payable"), "finance");
  assert.equal(activeModule("/billing/entries"), "finance");
  assert.equal(activeModule("/condominiums/persons/new"), "condominiums");
  assert.equal(activeModule("/persons"), null);
  // Reports live in the Condomínios menu, so that module stays selected on them.
  assert.equal(activeModule("/reports"), "condominiums");
  assert.equal(activeModule("/reports/delinquency"), "condominiums");
  assert.equal(activeModule("/login"), null);
  assert.equal(activeModule(null), null);
});

test("the Conta corrente screens keep their URLs and the longest prefix decides the module", () => {
  const hrefs = [
    "/finance/statement",
    "/finance/statement/k1",
    "/finance/entries/new",
    "/finance/company-account",
    "/finance/cost-center-catalog/new",
    "/condominiums/events",
    "/condominiums/events/new",
  ];
  for (const href of hrefs) assert.equal(activeModule(href), "current-account", href);
  // The rest of /finance and of /condominiums stays where it was.
  assert.equal(activeModule("/finance"), "finance");
  assert.equal(activeModule("/finance/accounts-payable/new"), "finance");
  assert.equal(activeModule("/condominiums/cost-centers"), "condominiums");
  // A prefix is a whole segment: a name that merely starts the same way is not under it.
  assert.equal(activeModule("/finance-report"), null);
  assert.equal(activeModule("/condominiums/events-old"), "condominiums");
});

test("Cobrança is not a module any more: its screens are in the Financeiro menu", () => {
  assert.deepEqual(
    APP_MODULES.map((appModule) => appModule.key),
    ["home", "condominiums", "finance", "current-account"]
  );
  for (const href of ["/billing/entries", "/billing/runs", "/billing/documents", "/billing/extra", "/billing/plans"]) {
    assert.ok(itemsOf("finance").some((item) => item.href === href), href);
  }
});

test("the Financeiro menu has the four sections of the reference, two in each column", () => {
  const finance = moduleOf("finance");
  assert.deepEqual(
    finance.groups.map((group) => group.title),
    ["Contas a receber", "Cobrança", "Contas a pagar", "Mais opções"]
  );
  assert.deepEqual(
    menuColumns(finance.groups).map((column) => column.map((group) => group.title)),
    [
      ["Contas a receber", "Cobrança"],
      ["Contas a pagar", "Mais opções"],
    ]
  );
  const labels = (title) => finance.groups.find((group) => group.title === title).items.map((item) => item.label);
  assert.deepEqual(labels("Contas a receber").slice(0, 3), ["Inclusão de valores", "Cálculo da emissão", "Emissão de boletos"]);
  assert.deepEqual(labels("Cobrança"), ["Inadimplência", "Acordos"]);
  assert.deepEqual(labels("Contas a pagar"), ["Contas a pagar", "Guias fiscais"]);
  assert.deepEqual(labels("Mais opções"), ["Sub-contas", "Planos de cobrança", "Garantia de boletos", "Recibo"]);
});

test("the Conta corrente menu is the extrato, the manual entries, the company account, the sub-conta catalog and the events", () => {
  assert.deepEqual(
    itemsOf("current-account").map((item) => [item.label, item.href]),
    [
      ["Extrato", "/finance/statement"],
      ["Lançamento manual", "/finance/entries"],
      ["Conta da imobiliária", "/finance/company-account"],
      ["Catálogo de sub-contas", "/finance/cost-center-catalog"],
      ["Eventos", "/condominiums/events"],
    ]
  );
  // None of them is left in another menu (the events used to be in Condomínios).
  for (const key of ["condominiums", "finance"]) {
    for (const label of ["Extrato", "Lançamento manual", "Conta da imobiliária", "Catálogo de sub-contas", "Eventos"]) {
      assert.equal(labelsOf(key).includes(label), false, `${label} in ${key}`);
    }
  }
});

test("an item without a screen has no link, and every linked item is absolute", () => {
  const soon = MENU_ITEMS.filter((item) => !item.href).map((item) => item.label);
  assert.deepEqual(soon, ["Áreas", "Cálculo da emissão", "Acordos", "Guias fiscais", "Garantia de boletos", "Recibo"]);
  for (const item of MENU_ITEMS) if (item.href) assert.ok(item.href.startsWith("/"));
});

test("every description fits the single line of a two-column menu", () => {
  for (const item of MENU_ITEMS) assert.ok(item.description.length <= 42, `${item.label}: ${item.description}`);
});

test("the most specific item is the active one, even when it is in another module", () => {
  const group = itemsOf("condominiums").slice(0, 5);
  const [condominiums, units] = group;
  assert.equal(isItemActive(condominiums, group, "/condominiums/units"), false);
  assert.equal(isItemActive(units, group, "/condominiums/units/new"), true);
  assert.equal(isItemActive(condominiums, group, "/condominiums/123"), true);
  assert.equal(isItemActive(condominiums, group, "/persons"), false);
  // Eventos is in Conta corrente: on its screens the generic Condomínios item must not light up, but it does on the condominium's own.
  assert.equal(isItemActive(condominiums, MENU_ITEMS, "/condominiums/events/new"), false);
  assert.equal(isItemActive(condominiums, MENU_ITEMS, "/condominiums/123"), true);
});

test("a module with groups has no direct link, one without groups has", () => {
  for (const appModule of APP_MODULES) {
    assert.equal(appModule.groups.length === 0, appModule.href !== undefined);
  }
});

test("the sub-contas are in Condomínios (Cadastros), and the unit's screens keep their own item active", () => {
  const group = moduleOf("condominiums").groups[0].items;
  const costCenters = group.find((item) => item.label === "Sub-contas");
  assert.equal(costCenters?.href, "/condominiums/cost-centers");
  assert.equal(isItemActive(costCenters, group, "/condominiums/cost-centers/k1"), true);
  assert.equal(isItemActive(group[0], group, "/condominiums/cost-centers"), false);
});

test("the menu columns split the sections top to bottom, the first column takes the upper half", () => {
  const groups = (count) => Array.from({ length: count }, (_, index) => ({ title: `g${index}`, items: [] }));
  const titles = (count) => menuColumns(groups(count)).map((column) => column.map((group) => group.title));
  assert.deepEqual(menuColumns([]), []);
  assert.deepEqual(titles(1), [["g0"]]);
  assert.deepEqual(titles(2), [["g0"], ["g1"]]);
  assert.deepEqual(titles(3), [["g0", "g1"], ["g2"]]);
  assert.deepEqual(titles(4), [["g0", "g1"], ["g2", "g3"]]);
});
