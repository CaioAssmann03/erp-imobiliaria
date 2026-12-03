import { longMonthLabel } from "../format/format.ts";
import { registryFrame } from "../navigation/registry-frame.ts";
import { scopeUrl, type UrlParams } from "../navigation/url-scope.ts";

export const entriesUrl = () => "/finance/entries";
export const entryBatchUrl = (batchId: string) => `/finance/entries/${batchId}`;

/** O dia e o número do lote que a coluna da esquerda pede antes de abrir a tela de lançar. */
export interface EntryBatchKey {
  /** O dia em ISO ("2026-10-06"). */
  date: string;
  number: number;
}

/** O lote novo leva o dia e o número já digitados (`?date=2026-10-06&number=150`), o que `entryBatchKey` lê de volta. */
export const newEntryBatchUrl = (key: EntryBatchKey) => scopeUrl("/finance/entries/new", { date: key.date, number: String(key.number) });

/** O maior número que a API guarda (`EntryBatch.number` é um inteiro de 32 bits). */
const MAX_BATCH_NUMBER = 2_147_483_647;

/** O número digitado como inteiro de 1 em diante; qualquer outra coisa (vazio, letras, zero, grande demais) não é número de lote. */
export function parseBatchNumber(text: string | null): number | null {
  const typed = (text ?? "").trim();
  if (!/^\d{1,10}$/.test(typed)) return null;
  const value = Number(typed);
  return value >= 1 && value <= MAX_BATCH_NUMBER ? value : null;
}

/** Um dia que existe no calendário, em ISO ("2026-02-30" não existe). */
export function isRealDay(value: string | null): value is string {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const time = Date.parse(`${value}T00:00:00Z`);
  return !Number.isNaN(time) && new Date(time).toISOString().slice(0, 10) === value;
}

/** O dia e o número lidos de `?date=&number=`; sem os dois válidos a tela de lançar não abre. */
export function entryBatchKey(params: UrlParams): EntryBatchKey | null {
  const date = params.get("date");
  const number = parseBatchNumber(params.get("number"));
  return isRealDay(date) && number !== null ? { date, number } : null;
}

/**
 * A consulta que acha o lote da chave digitada. O número só vale dentro do mês: cada mês numera seus lotes a partir de 1, e o lote 1 de dezembro não é o lote 1 de novembro,
 * por isso a consulta leva o mês do dia digitado (`month` aceita qualquer dia dele) e traz, no máximo, o lote desse número naquele mês.
 */
export const entryBatchLookupParams = (key: EntryBatchKey) => ({ number: key.number, month: key.date, limit: 1 });

/** O lote que o servidor achou pelo número digitado, dentro do mês do dia digitado. */
export interface FoundBatch {
  id: string;
  batch_date: string;
}

/** O que a coluna da esquerda faz com o dia e o número digitados. */
export type EntryBatchOpening =
  /** Falta o dia ou o número (ou algum não vale): nada abre. */
  | { kind: "waiting" }
  /** O número existe e é do dia digitado: abre o lote. */
  | { kind: "open"; batchId: string }
  /** O número existe no mês, mas é de outro dia dele: não abre um lote novo com o dia digitado, avisa de que dia ele é. */
  | { kind: "other-date"; batchId: string; batchDate: string; number: number }
  /** O número não existe no mês: abre a tela de lançar de um lote novo com esse dia e esse número. */
  | { kind: "new"; key: EntryBatchKey };

/** Decide a abertura: `date` é o dia digitado em ISO (ou vazio), `numberText` o número como se digitou e `found` o lote que a API tem com esse número no mês do dia (`null` se não há). */
export function decideEntryBatchOpening(date: string, numberText: string, found: FoundBatch | null): EntryBatchOpening {
  const number = parseBatchNumber(numberText);
  if (!isRealDay(date) || number === null) return { kind: "waiting" };
  if (found === null) return { kind: "new", key: { date, number } };
  if (found.batch_date === date) return { kind: "open", batchId: found.id };
  return { kind: "other-date", batchId: found.id, batchDate: found.batch_date, number };
}

/** Os lotes de um mês como a lista os mostra: o mês no alto e os lotes dele embaixo. */
export interface EntryBatchMonth<T> {
  /** O mês em "2026-12". */
  month: string;
  /** O mês por extenso, "dezembro de 2026". */
  label: string;
  batches: T[];
}

/**
 * Reparte os lotes da lista em meses, na ordem que a API deu (do dia mais recente ao mais antigo, então cada mês vem num pedaço só). Só reparte para mostrar:
 * quantos lançamentos e quanto cada lote movimentou vêm da API (`entries_count` e `balance`), a tela não soma nada.
 */
export function groupBatchesByMonth<T extends { batch_date: string }>(batches: T[]): EntryBatchMonth<T>[] {
  const months: EntryBatchMonth<T>[] = [];
  for (const batch of batches) {
    const month = batch.batch_date.slice(0, 7);
    const last = months[months.length - 1];
    if (last?.month === month) last.batches.push(batch);
    else months.push({ month, label: longMonthLabel(month), batches: [batch] });
  }
  return months;
}

/** "Sem lançamentos", "1 lançamento" ou "12 lançamentos": o tamanho de um lote como a lista e a página dele o dizem. */
export function entriesCountLabel(count: number): string {
  if (count === 0) return "Sem lançamentos";
  return count === 1 ? "1 lançamento" : `${count} lançamentos`;
}

/** A dica sob os campos da coluna: o próximo número livre no mês do dia digitado (o que a API dá a um lote criado sem número). */
export const nextBatchNumberHint = (date: string, number: number) => `Próximo número livre em ${longMonthLabel(date.slice(0, 7))}: ${number}`;

/** Seções da página de um lote (e do lote novo), na ordem em que aparecem; o índice da direita usa estes ids. */
export const ENTRY_BATCH_SECTIONS = [
  { id: "lote", label: "Lote" },
  { id: "lancamentos", label: "Lançamentos" },
] as const;

export interface EntryBatchFrameState {
  /** A coluna da lista só envolve as telas do lançamento manual: a vazia, o lote novo e o lote aberto. */
  hasFrame: boolean;
  batchId: string | null;
  isNew: boolean;
  /** No celular a lista e o lote aberto são telas separadas. */
  showListOnPhone: boolean;
  showPageOnPhone: boolean;
}

/** Que moldura uma URL tem: `/finance/entries` (a vazia), `/finance/entries/new` e `/finance/entries/[batchId]`. */
export function entryBatchFrameState(pathname: string | null): EntryBatchFrameState {
  const { id, ...frame } = registryFrame(pathname, "finance", "entries");
  return { ...frame, batchId: id };
}
