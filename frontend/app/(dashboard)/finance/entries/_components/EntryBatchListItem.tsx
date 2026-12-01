import type { EntryBatch } from "@/lib/api/generated/models";
import { entriesCountLabel, entryBatchUrl } from "@/lib/finance/entry-batch-workspace";
import { brl, formatDate } from "@/lib/format/format";
import { BATCH_ORIGINS } from "@/lib/schemas/entry-batch";
import { RegistryListItem } from "@/components/layout/RegistryList";
import { cn } from "@/lib/utils";

/** A origem do lote em texto: "Banco", "Caixa nº 12" ou "Caixa extra nº 3". */
export function batchOriginLabel(batch: Pick<EntryBatch, "origin" | "cash_number">) {
  const origin = BATCH_ORIGINS.find((item) => item.value === batch.origin)?.label ?? batch.origin;
  return batch.cash_number ? `${origin} nº ${batch.cash_number}` : origin;
}

/**
 * Um lote na lista no padrão da lista de condomínios: o número e a data em cima, com o saldo do lote (créditos menos débitos, como a API o dá) à direita,
 * e embaixo a origem e quantos lançamentos ele tem. `isOpen` marca o aberto e `dimmed` apaga os outros quando há um aberto (voltam ao passar o mouse ou focar).
 */
export function EntryBatchListItem({ batch, isOpen = false, dimmed = false }: { batch: EntryBatch; isOpen?: boolean; dimmed?: boolean }) {
  return (
    <RegistryListItem href={entryBatchUrl(batch.id)} isOpen={isOpen} dimmed={dimmed}>
      <span className="flex items-baseline justify-between gap-3">
        <span className="min-w-0 truncate text-body font-medium tabular-nums">
          Lote {batch.number} · {formatDate(batch.batch_date)}
        </span>
        {batch.entries_count > 0 && (
          <span
            title="Saldo do lote: créditos menos débitos"
            className={cn("shrink-0 whitespace-nowrap text-caption tabular-nums", Number(batch.balance) > 0 ? "text-success" : "text-ink-soft")}
          >
            {brl(batch.balance)}
          </span>
        )}
      </span>
      <span className="block truncate text-caption text-ink-soft">
        {batchOriginLabel(batch)} · {entriesCountLabel(batch.entries_count)}
      </span>
    </RegistryListItem>
  );
}
