"use client";

import { useEffect } from "react";
import { useFormContext, useFormState, useWatch } from "react-hook-form";

import { SearchSelectField, SelectField, TextField } from "@/components/form/fields";
import { FieldRow } from "@/components/form/FormSection";
import { Button } from "@/components/ui/button";
import { useCostCenterCatalogList, useEntryTemplatesList } from "@/lib/api/generated";
import { costCenterLabel } from "@/lib/format/format";
import { maskMoney } from "@/lib/format/masks";
import { ENTRY_KINDS } from "@/lib/schemas/entry-batch";

import { useCondominiumOptions } from "./use-condominium-options";

/** O número da Conta Normal, a sub-conta que cada lançamento começa usando (a administradora a tem em todo condomínio). */
const CONTA_NORMAL_CODE = 0;

/**
 * Um lançamento do lote: **condomínio**, **modelo** e **sub-conta** se digitam (o número ou o nome) ou se escolhem, e o campo mostra o nome inteiro; o tipo, o valor e a
 * descrição (opcional: vazia, vale o nome do modelo). Não há data nem competência: são as do lote. A sub-conta é a do catálogo da administradora e **começa na Conta Normal**,
 * sem seguir o modelo; o servidor cria a sub-conta do condomínio na primeira vez que ela é usada. O modelo e a descrição ocupam a linha inteira, para o nome do modelo
 * aparecer por inteiro.
 */
export function EntryLineFields({
  index,
  canRemove,
  onRemove,
}: {
  index: number;
  canRemove: boolean;
  onRemove: () => void;
}) {
  const { setValue } = useFormContext();
  const { dirtyFields } = useFormState();
  const prefix = `lines.${index}`;
  const condominium = useWatch({ name: `${prefix}.condominium` }) as string;
  const catalogItem = useWatch({ name: `${prefix}.catalog_item` }) as string;

  const condominiums = useCondominiumOptions(condominium);
  const { data: entryTemplates } = useEntryTemplatesList(
    { condominium, active: true, limit: 100 },
    { query: { enabled: condominium !== "" } }
  );
  const { data: catalog } = useCostCenterCatalogList({ active: true, limit: 100 });

  // A sub-conta começa na Conta Normal; só enquanto a pessoa não escolheu outra (e nunca por cima de uma escolha).
  const contaNormal = catalog?.results.find((item) => item.code === CONTA_NORMAL_CODE);
  const choseCatalogItem = Boolean((dirtyFields.lines as Array<{ catalog_item?: boolean } | undefined> | undefined)?.[index]?.catalog_item);
  useEffect(() => {
    if (contaNormal && catalogItem === "" && !choseCatalogItem) setValue(`${prefix}.catalog_item`, contaNormal.id, { shouldValidate: false });
  }, [contaNormal, catalogItem, choseCatalogItem, prefix, setValue]);

  // Trocar o condomínio invalida o modelo, que é dele; a sub-conta é do catálogo e não depende do condomínio.
  const chooseCondominium = () => setValue(`${prefix}.entry_template`, "", { shouldDirty: true });

  return (
    <div className="space-y-3 rounded-panel bg-surface-muted/40 p-4">
      <div className="flex items-center justify-between">
        <h3 className="text-caption font-medium uppercase tracking-wide text-ink-soft">Lançamento {index + 1}</h3>
        {canRemove && (
          <Button type="button" variant="ghost" size="sm" className="text-ink-soft hover:text-danger" onClick={onRemove}>
            Remover
          </Button>
        )}
      </div>
      <SearchSelectField
        name={`${prefix}.condominium`}
        label="Condomínio"
        required
        placeholder="Digite o número ou o nome"
        onValueChange={chooseCondominium}
        onSearch={condominiums.onSearch}
        options={condominiums.options}
      />
      <SearchSelectField
        name={`${prefix}.entry_template`}
        label="Modelo de lançamento"
        required
        placeholder={condominium ? "Digite o nome ou escolha" : "Escolha o condomínio"}
        disabled={!condominium}
        options={(entryTemplates?.results ?? []).map((item) => ({ value: item.id, label: item.name }))}
      />
      <FieldRow template="repeat(4, minmax(0, 1fr))">
        <SearchSelectField
          name={`${prefix}.catalog_item`}
          label="Sub-conta"
          required
          placeholder="Digite o número ou o nome"
          className="col-span-2"
          options={(catalog?.results ?? []).map((item) => ({ value: item.id, label: costCenterLabel(item.code ?? 0, item.name) }))}
        />
        <SelectField name={`${prefix}.kind`} label="Tipo" required options={ENTRY_KINDS} />
        <TextField
          name={`${prefix}.amount`}
          label="Valor"
          required
          inputMode="numeric"
          placeholder="0,00"
          mask={(value) => maskMoney(value, 12)}
        />
      </FieldRow>
      <TextField name={`${prefix}.description`} label="Descrição" hint="Vazia, vale o nome do modelo." maxLength={255} autoComplete="off" />
    </div>
  );
}
