"use client";

import type { CurrentAccountEntry } from "@/lib/api/generated/models";
import { entryActions } from "@/lib/finance/entry-actions";

import { ReverseEntryDialog } from "../../_components/ReverseEntryDialog";
import { EntryDeleteDialog } from "./EntryDeleteDialog";
import { EntryEditDialog } from "./EntryEditDialog";

/**
 * O que a página do lote oferece em cada lançamento: **Editar**, **Apagar** e **Estornar** num lançamento manual que está de pé; só **Estornar** num automático; nada num
 * estorno ou num lançamento já estornado. Quando falta botão, a linha diz o porquê (`entryActions`); quem recusa de verdade é o servidor.
 */
export function EntryRowActions({ entry }: { entry: CurrentAccountEntry }) {
  const actions = entryActions(entry);

  return (
    <>
      {actions.reason && <span className="text-caption text-ink-faint">{actions.reason}</span>}
      {actions.edit && <EntryEditDialog entry={entry} />}
      {actions.remove && <EntryDeleteDialog entry={entry} />}
      {actions.reverse && <ReverseEntryDialog entry={entry} />}
    </>
  );
}
