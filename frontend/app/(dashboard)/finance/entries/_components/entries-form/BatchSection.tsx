"use client";

import { useWatch } from "react-hook-form";

import { SelectField, TextField } from "@/components/form/fields";
import { FieldRow, FormSection } from "@/components/form/FormSection";
import type { EntryBatchKey } from "@/lib/finance/entry-batch-workspace";
import { formatDate } from "@/lib/format/format";
import { BATCH_ORIGINS } from "@/lib/schemas/entry-batch";

/** O lote novo: o dia e o número que a coluna da esquerda pediu (não se mudam aqui), a origem (banco, caixa ou caixa extra) e, nos caixas, o número do caixa. */
export function BatchSection({ batchKey }: { batchKey: EntryBatchKey }) {
  const origin = useWatch({ name: "origin" }) as string;

  return (
    <FormSection title="Lote" description="Um lote tem um dia só, o número dele não se repete no mês e ele pode reunir lançamentos de vários condomínios.">
      <dl className="flex flex-wrap gap-x-10 gap-y-3">
        <div>
          <dt className="text-caption text-ink-soft">Número do lote</dt>
          <dd className="text-body tabular-nums">{batchKey.number}</dd>
        </div>
        <div>
          <dt className="text-caption text-ink-soft">Data do lote</dt>
          <dd className="text-body tabular-nums">{formatDate(batchKey.date)}</dd>
        </div>
      </dl>
      <FieldRow columns={3}>
        <SelectField name="origin" label="Origem" required options={BATCH_ORIGINS} />
        {origin !== "bank" && (
          <TextField
            name="cash_number"
            label="Número do caixa"
            required
            inputMode="numeric"
            mask={(value) => value.replace(/\D/g, "").slice(0, 9)}
          />
        )}
      </FieldRow>
    </FormSection>
  );
}
