"use client";

import { useQueryClient } from "@tanstack/react-query";

import {
  currentAccountsList,
  getCurrentAccountEntriesListQueryKey,
  getCurrentAccountsListQueryKey,
  useCurrentAccountsCreate,
  useEntryBatchesPostEntries,
} from "@/lib/api/generated";
import type { BatchEntryLine, CurrentAccount } from "@/lib/api/generated/models";
import { formFieldName } from "@/lib/errors/form-errors";
import { invalidateEntryBatches } from "@/lib/query/entry-batches";
import { entryLineToPayload, type EntriesBatchFormOutput } from "@/lib/schemas/entry-batch";

type Lines = EntriesBatchFormOutput["lines"];

/** `entries.2.amount` (API) → `lines.2.amount` (formulário); a conta corrente da linha é o condomínio escolhido. */
export function toFormPath(path: string): string {
  const match = /^entries\.(\d+)\.(.+)$/.exec(path);
  if (!match) return formFieldName(path);
  const field = match[2] === "current_account" ? "condominium" : match[2];
  return `lines.${match[1]}.${field}`;
}

/**
 * Postar linhas num lote, para o lote novo e para "Adicionar lançamentos" de um lote que já existe: a conta corrente de cada condomínio (criada se faltar) e os
 * lançamentos de uma vez (todos juntos ou nenhum). A sub-conta de cada linha vai pelo item do catálogo; o servidor acha a do condomínio ou cria.
 */
export function usePostEntryLines() {
  const queryClient = useQueryClient();
  const createAccount = useCurrentAccountsCreate();
  const postEntries = useEntryBatchesPostEntries();

  const currentAccountOf = async (condominium: string): Promise<string> => {
    const existing = await currentAccountsList({ condominium });
    if (existing.results[0]) return existing.results[0].id;
    const created = await createAccount.mutateAsync({ data: { condominium } as CurrentAccount });
    return created.id;
  };

  /** O id da conta corrente de cada condomínio das linhas. */
  const resolveAccounts = async (lines: Lines): Promise<Map<string, string>> => {
    const accounts = new Map<string, string>();
    for (const condominium of new Set(lines.map((line) => line.condominium))) accounts.set(condominium, await currentAccountOf(condominium));
    return accounts;
  };

  /** Posta as linhas no lote e devolve quantas eram; as listas que mostram lançamentos, contas e lotes são atualizadas. */
  const post = async (batchId: string, lines: Lines, accounts: Map<string, string>): Promise<number> => {
    const entries = lines.map((line) => entryLineToPayload(line, accounts.get(line.condominium) as string) as unknown as BatchEntryLine);
    await postEntries.mutateAsync({ id: batchId, data: { entries } });
    queryClient.invalidateQueries({ queryKey: getCurrentAccountEntriesListQueryKey() });
    queryClient.invalidateQueries({ queryKey: getCurrentAccountsListQueryKey() });
    invalidateEntryBatches(queryClient);
    return entries.length;
  };

  return { resolveAccounts, post };
}

export const postedMessage = (count: number) => (count === 1 ? "Lançamento registrado." : `${count} lançamentos registrados.`);
