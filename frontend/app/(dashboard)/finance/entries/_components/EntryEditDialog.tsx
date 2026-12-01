"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { FormProvider, useForm } from "react-hook-form";

import { SearchSelectField, SelectField, TextField } from "@/components/form/fields";
import { FieldRow } from "@/components/form/FormSection";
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
import {
  getCurrentAccountEntriesListQueryKey,
  getCurrentAccountsListQueryKey,
  useCostCenterCatalogList,
  useCurrentAccountEntriesPartialUpdate,
  useEntryTemplatesList,
} from "@/lib/api/generated";
import type { CurrentAccountEntry, PatchedEntryChange } from "@/lib/api/generated/models";
import { applyServerErrors } from "@/lib/errors/form-errors";
import { toast } from "@/lib/errors/toast";
import { formatCode } from "@/lib/format/format";
import { maskMoney } from "@/lib/format/masks";
import { invalidateEntryBatches } from "@/lib/query/entry-batches";
import {
  ENTRY_KINDS,
  entryEditDefaults,
  entryEditSchema,
  entryEditToPayload,
  type EntryEditFormInput,
  type EntryEditFormOutput,
} from "@/lib/schemas/entry-batch";

/**
 * Editar um lançamento manual: tipo, valor, modelo, sub-conta e descrição (o condomínio, o lote e o dia não mudam: para mudar um deles, apague e lance de novo).
 * O saldo do condomínio acompanha a diferença. A sub-conta é a do catálogo, como ao lançar; descrição vazia vale o nome do modelo.
 */
export function EntryEditDialog({ entry }: { entry: CurrentAccountEntry }) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();
  const update = useCurrentAccountEntriesPartialUpdate();

  const methods = useForm<EntryEditFormInput, unknown, EntryEditFormOutput>({
    resolver: zodResolver(entryEditSchema),
    defaultValues: entryEditDefaults(entry),
    mode: "onTouched",
  });
  const { handleSubmit, setError, reset } = methods;

  const { data: templates } = useEntryTemplatesList({ condominium: entry.condominium, active: true, limit: 100 }, { query: { enabled: open } });
  const { data: catalog } = useCostCenterCatalogList({ active: true, limit: 100 }, { query: { enabled: open } });
  // A sub-conta de hoje entra sempre nas opções (mesmo que o item tenha sido desativado depois), para o campo mostrar o nome dela.
  const catalogOptions = (catalog?.results ?? []).map((item) => ({ value: item.id, label: `${formatCode(item.code ?? 0)} · ${item.name}` }));
  if (!catalogOptions.some((option) => option.value === entry.cost_center_catalog_item)) {
    catalogOptions.unshift({ value: entry.cost_center_catalog_item, label: `${formatCode(entry.cost_center_code)} · ${entry.cost_center_name}` });
  }
  const templateOptions = (templates?.results ?? []).map((item) => ({ value: item.id, label: item.name }));
  if (!templateOptions.some((option) => option.value === entry.entry_template)) {
    templateOptions.unshift({ value: entry.entry_template, label: entry.entry_template_name });
  }

  const openDialog = () => {
    reset(entryEditDefaults(entry));
    setOpen(true);
  };

  const submit = (values: EntryEditFormOutput) =>
    update.mutate(
      { id: entry.id, data: entryEditToPayload(values) as unknown as PatchedEntryChange },
      {
        onSuccess: () => {
          queryClient.invalidateQueries({ queryKey: getCurrentAccountEntriesListQueryKey() });
          queryClient.invalidateQueries({ queryKey: getCurrentAccountsListQueryKey() });
          invalidateEntryBatches(queryClient);
          toast.success("Lançamento atualizado.");
          setOpen(false);
        },
        onError: (error) => toast.error(applyServerErrors(error, setError)),
      }
    );

  return (
    <>
      <Button type="button" variant="ghost" size="sm" className="text-ink-soft hover:text-ink" onClick={openDialog}>
        Editar
      </Button>
      <AlertDialog open={open} onOpenChange={setOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Editar o lançamento {entry.registry}</AlertDialogTitle>
            <AlertDialogDescription>
              {entry.condominium_name}. O condomínio, o lote e o dia não mudam; o saldo acompanha a diferença.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <FormProvider {...methods}>
            <form noValidate onSubmit={handleSubmit(submit)} className="space-y-3" id={`edit-${entry.id}`}>
              <FieldRow columns={2}>
                <SelectField name="kind" label="Tipo" required options={ENTRY_KINDS} />
                <TextField name="amount" label="Valor" required inputMode="numeric" placeholder="0,00" mask={(value) => maskMoney(value, 12)} />
              </FieldRow>
              <SearchSelectField name="entry_template" label="Modelo de lançamento" required placeholder="Digite o nome ou escolha" options={templateOptions} />
              <SearchSelectField name="catalog_item" label="Sub-conta" required placeholder="Digite o número ou o nome" options={catalogOptions} />
              <TextField name="description" label="Descrição" hint="Vazia, vale o nome do modelo." maxLength={255} autoComplete="off" />
            </form>
          </FormProvider>
          <AlertDialogFooter>
            <AlertDialogCancel>Fechar</AlertDialogCancel>
            <Button type="submit" form={`edit-${entry.id}`} disabled={update.isPending}>
              {update.isPending ? "Salvando…" : "Salvar"}
            </Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
