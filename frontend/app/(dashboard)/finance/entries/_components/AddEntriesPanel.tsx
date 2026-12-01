"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { FormProvider, useFieldArray, useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { applyServerErrors } from "@/lib/errors/form-errors";
import { toast } from "@/lib/errors/toast";
import {
  EMPTY_ENTRY_LINE,
  addEntriesSchema,
  type AddEntriesFormInput,
  type AddEntriesFormOutput,
} from "@/lib/schemas/entry-batch";

import { EntryLineFields } from "./entries-form/EntryLineFields";
import { postedMessage, toFormPath, usePostEntryLines } from "./entries-form/use-post-entry-lines";

function AddEntriesForm({ batchId, onClose }: { batchId: string; onClose: () => void }) {
  const methods = useForm<AddEntriesFormInput, unknown, AddEntriesFormOutput>({
    resolver: zodResolver(addEntriesSchema),
    defaultValues: { lines: [{ ...EMPTY_ENTRY_LINE }] },
    mode: "onTouched",
  });
  const { fields, append, remove } = useFieldArray({ control: methods.control, name: "lines" });
  const { resolveAccounts, post } = usePostEntryLines();
  const [isSubmitting, setIsSubmitting] = useState(false);

  const submit = async (values: AddEntriesFormOutput) => {
    setIsSubmitting(true);
    try {
      const accounts = await resolveAccounts(values.lines);
      const count = await post(batchId, values.lines, accounts);
      toast.success(postedMessage(count));
      onClose();
    } catch (error) {
      toast.error(applyServerErrors(error, methods.setError, toFormPath));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <FormProvider {...methods}>
      <form noValidate onSubmit={methods.handleSubmit(submit)} className="space-y-4">
        {fields.map((field, index) => (
          <EntryLineFields key={field.id} index={index} canRemove={fields.length > 1} onRemove={() => remove(index)} />
        ))}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Button type="button" variant="secondary" onClick={() => append({ ...EMPTY_ENTRY_LINE })}>
            Mais um lançamento
          </Button>
          <div className="flex items-center gap-2">
            <Button type="button" variant="ghost" onClick={onClose} disabled={isSubmitting}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Registrando…" : "Registrar lançamentos"}
            </Button>
          </div>
        </div>
      </form>
    </FormProvider>
  );
}

/**
 * **Adicionar lançamentos** a um lote que já existe: o lote aceita lançamentos a qualquer hora, de qualquer condomínio e em qualquer quantidade, no dia dele. Abre as mesmas
 * linhas do lote novo (condomínio, modelo, sub-conta, tipo, valor, descrição) aqui mesmo, e registra todas juntas ou nenhuma.
 */
export function AddEntriesPanel({ batchId }: { batchId: string }) {
  const [open, setOpen] = useState(false);

  if (!open)
    return (
      <div>
        <Button type="button" variant="secondary" onClick={() => setOpen(true)}>
          Adicionar lançamentos
        </Button>
      </div>
    );

  return <AddEntriesForm batchId={batchId} onClose={() => setOpen(false)} />;
}
