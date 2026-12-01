import type { EntryBatch } from "@/lib/api/generated/models";
import { brl } from "@/lib/format/format";
import { cn } from "@/lib/utils";

function Figure({ label, title, className, children }: { label: string; title?: string; className?: string; children: React.ReactNode }) {
  return (
    <div title={title}>
      <dt className="text-caption text-ink-soft">{label}</dt>
      <dd className={cn("text-body tabular-nums", className)}>{children}</dd>
    </div>
  );
}

/**
 * O que o lote movimentou, como a API o resume (`entries_count`, `credit_total`, `debit_total` e `balance`, só dos lançamentos que não foram apagados). A tela não soma
 * nada, e a soma cobre o lote inteiro, não só a página de lançamentos que está aberta.
 */
export function EntryBatchTotals({ batch }: { batch: EntryBatch }) {
  return (
    <dl aria-label="Totais do lote" className="flex flex-wrap gap-x-10 gap-y-3 border-t border-ink/10 pt-4">
      <Figure label="Lançamentos">{batch.entries_count}</Figure>
      <Figure label="Créditos" className={cn(Number(batch.credit_total) > 0 && "text-success")}>
        {brl(batch.credit_total)}
      </Figure>
      <Figure label="Débitos">{brl(batch.debit_total)}</Figure>
      <Figure label="Saldo" title="Créditos menos débitos" className="font-medium">
        {brl(batch.balance)}
      </Figure>
    </dl>
  );
}
