"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { getCurrentAccountEntriesListQueryKey, getCurrentAccountsListQueryKey, useCurrentAccountEntriesDestroy } from "@/lib/api/generated";
import type { CurrentAccountEntry } from "@/lib/api/generated/models";
import { apiErrorMessage } from "@/lib/errors/form-errors";
import { toast } from "@/lib/errors/toast";
import { brl } from "@/lib/format/format";
import { invalidateEntryBatches } from "@/lib/query/entry-batches";

/**
 * Apagar um lançamento manual, depois de confirmar: ele sai do extrato, dos relatórios e do saldo (o saldo volta ao que era sem ele); a linha e o número de
 * registro ficam guardados no sistema, e o número não é reaproveitado.
 */
export function EntryDeleteDialog({ entry }: { entry: CurrentAccountEntry }) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();
  const destroy = useCurrentAccountEntriesDestroy();

  const confirm = () =>
    destroy.mutate(
      { id: entry.id },
      {
        onSuccess: () => {
          queryClient.invalidateQueries({ queryKey: getCurrentAccountEntriesListQueryKey() });
          queryClient.invalidateQueries({ queryKey: getCurrentAccountsListQueryKey() });
          invalidateEntryBatches(queryClient);
          toast.success("Lançamento apagado.");
          setOpen(false);
        },
        onError: (error) => toast.error(apiErrorMessage(error, "Não foi possível apagar o lançamento.")),
      }
    );

  return (
    <>
      <Button type="button" variant="ghost" size="sm" className="text-ink-soft hover:text-danger" onClick={() => setOpen(true)}>
        Apagar
      </Button>
      <AlertDialog open={open} onOpenChange={setOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Apagar o lançamento {entry.registry}?</AlertDialogTitle>
            <AlertDialogDescription>
              {entry.description} · {entry.kind === "credit" ? "crédito" : "débito"} de {brl(entry.amount)} em {entry.condominium_name}. Ele sai do extrato, dos relatórios e do saldo, e o número{" "}
              {entry.registry} não é usado de novo.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <Button type="button" variant="destructive" disabled={destroy.isPending} onClick={confirm}>
              {destroy.isPending ? "Apagando…" : "Apagar"}
            </Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
