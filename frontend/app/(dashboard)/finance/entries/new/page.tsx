import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { PhoneBackLink } from "@/components/layout/BackLink";
import { entriesUrl, entryBatchKey } from "@/lib/finance/entry-batch-workspace";

import { NewEntriesForm } from "../_components/NewEntriesForm";

export const metadata: Metadata = { title: "Novo lote" };

/** O dia e o número do lote vêm da coluna da esquerda (`?date=&number=`); sem os dois, a tela de lançar não abre e volta para a coluna. */
export default async function NewEntriesPage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const query = await searchParams;
  const first = (name: string) => {
    const value = query[name];
    return (Array.isArray(value) ? value[0] : value) ?? null;
  };
  const key = entryBatchKey({ get: first });
  if (!key) redirect(entriesUrl());

  return (
    <>
      <div className="mb-6">
        <PhoneBackLink href={entriesUrl()} label="Lançamento manual" />
        <h1 className="text-title">Lote {key.number}</h1>
        <p className="mt-1 text-body text-ink-soft">Tarifas, ajustes e outros movimentos fora de contas a pagar.</p>
      </div>
      <NewEntriesForm batchKey={key} />
    </>
  );
}
