import { z } from "zod";

import type { CurrentAccountEntry } from "../api/generated/models";
import type { EntryBatchKey } from "../finance/entry-batch-workspace.ts";
import { moneyFromApi } from "../format/masks";
import { dateField, decimalField, enumField, intField, optionalText, requiredText } from "./fields";

const MAX_MONEY = 9_999_999_999.99; // numeric(12, 2)

export const BATCH_ORIGINS = [
  { value: "bank", label: "Banco" },
  { value: "cash", label: "Caixa" },
  { value: "extra_cash", label: "Caixa extra" },
] as const;

export const ENTRY_KINDS = [
  { value: "credit", label: "Crédito" },
  { value: "debit", label: "Débito" },
] as const;

const requiredDate = (label: string) =>
  dateField(label).refine((value) => value !== undefined, `Informe ${label.toLowerCase()}`);

/** O que um lançamento do lote pede: o dia e a competência são os do lote (o servidor os põe) e a descrição é opcional (vazia, vale o nome do modelo). */
export const entryLineSchema = z.object({
  condominium: z.string().min(1, "Selecione o condomínio"),
  entry_template: z.string().min(1, "Selecione o modelo de lançamento"),
  catalog_item: z.string().min(1, "Selecione a sub-conta"),
  kind: enumField(ENTRY_KINDS.map((item) => item.value) as [string, ...string[]]),
  amount: decimalField("Valor", { min: 0.01, max: MAX_MONEY }).refine((value) => value !== undefined, "Informe o valor"),
  description: optionalText("A descrição", 255),
});

export const entriesBatchSchema = z
  .object({
    batch_date: requiredDate("Data do lote"),
    number: intField("Número do lote", 1, 2_147_483_647).refine((value) => value !== undefined, "Informe o número do lote"),
    origin: enumField(BATCH_ORIGINS.map((item) => item.value) as [string, ...string[]]),
    cash_number: intField("Número do caixa", 1, 2_147_483_647),
    lines: z.array(entryLineSchema).min(1, "Adicione ao menos um lançamento"),
  })
  .refine((values) => values.origin === "bank" || values.cash_number !== undefined, {
    path: ["cash_number"],
    message: "Informe o número do caixa",
    when: () => true,
  });

export type EntriesBatchFormInput = z.input<typeof entriesBatchSchema>;
export type EntriesBatchFormOutput = z.output<typeof entriesBatchSchema>;
export type EntryLineFormInput = z.input<typeof entryLineSchema>;

export const EMPTY_ENTRY_LINE: EntryLineFormInput = {
  condominium: "",
  entry_template: "",
  catalog_item: "",
  kind: "debit",
  amount: "",
  description: "",
};

/** O lote novo começa no dia e no número que a coluna da esquerda pediu, na origem Banco e com uma linha em branco. */
export const entriesBatchDefaults = (key: EntryBatchKey): EntriesBatchFormInput => ({
  batch_date: key.date,
  number: String(key.number),
  origin: "bank",
  cash_number: "",
  lines: [{ ...EMPTY_ENTRY_LINE }],
});

/** Corpo do lote: o número e o dia vêm da coluna da esquerda; o número do caixa só nas origens de caixa. */
export const entryBatchToPayload = (values: EntriesBatchFormOutput): Record<string, unknown> => ({
  number: values.number,
  batch_date: values.batch_date,
  origin: values.origin,
  ...(values.origin === "bank" ? {} : { cash_number: values.cash_number }),
});

/** Uma linha do lote; `currentAccount` é a conta corrente do condomínio da linha. A sub-conta vai pelo item do catálogo: o servidor acha a do condomínio ou cria. */
export const entryLineToPayload = (
  line: EntriesBatchFormOutput["lines"][number],
  currentAccount: string
): Record<string, unknown> => ({
  current_account: currentAccount,
  entry_template: line.entry_template,
  catalog_item: line.catalog_item,
  kind: line.kind,
  amount: line.amount,
  ...(line.description ? { description: line.description } : {}),
});

/** Mais lançamentos num lote que já existe: as mesmas linhas do lote novo, sem o dia e o número (o lote já os tem). */
export const addEntriesSchema = z.object({
  lines: z.array(entryLineSchema).min(1, "Adicione ao menos um lançamento"),
});

export type AddEntriesFormInput = z.input<typeof addEntriesSchema>;
export type AddEntriesFormOutput = z.output<typeof addEntriesSchema>;

/** O que se muda num lançamento manual: tipo, valor, modelo, sub-conta (pelo item do catálogo) e descrição. O condomínio, o lote e o dia não mudam. */
export const entryEditSchema = z.object({
  kind: enumField(ENTRY_KINDS.map((item) => item.value) as [string, ...string[]]),
  amount: decimalField("Valor", { min: 0.01, max: MAX_MONEY }).refine((value) => value !== undefined, "Informe o valor"),
  entry_template: z.string().min(1, "Selecione o modelo de lançamento"),
  catalog_item: z.string().min(1, "Selecione a sub-conta"),
  description: optionalText("A descrição", 255),
});

export type EntryEditFormInput = z.input<typeof entryEditSchema>;
export type EntryEditFormOutput = z.output<typeof entryEditSchema>;

/** O formulário de edição começa no que o lançamento tem hoje (a sub-conta pelo item do catálogo dela). */
export const entryEditDefaults = (
  entry: Pick<CurrentAccountEntry, "kind" | "amount" | "entry_template" | "cost_center_catalog_item" | "description">
): EntryEditFormInput => ({
  kind: entry.kind,
  amount: moneyFromApi(entry.amount),
  entry_template: entry.entry_template,
  catalog_item: entry.cost_center_catalog_item,
  description: entry.description ?? "",
});

/** Corpo do PATCH: a descrição vazia vai como vazia, e o servidor a troca pelo nome do modelo. */
export const entryEditToPayload = (values: EntryEditFormOutput): Record<string, unknown> => ({
  kind: values.kind,
  amount: values.amount,
  entry_template: values.entry_template,
  catalog_item: values.catalog_item,
  description: values.description ?? "",
});

/** Motivo e data do estorno de um lançamento. */
export const reverseEntrySchema = z.object({
  reason: requiredText("o motivo", { max: 2000 }),
  reversal_date: requiredDate("Data do estorno"),
});

export type ReverseEntryFormInput = z.input<typeof reverseEntrySchema>;
export type ReverseEntryFormOutput = z.output<typeof reverseEntrySchema>;
