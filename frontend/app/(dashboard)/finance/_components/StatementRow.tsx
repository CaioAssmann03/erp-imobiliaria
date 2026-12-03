"use client";

import Link from "next/link";
import { Fragment } from "react";

import { RowActions } from "@/components/data-list";
import type { CurrentAccountEntry } from "@/lib/api/generated/models";
import { entryBatchUrl } from "@/lib/finance/entry-batch-workspace";
import { brl, costCenterInline, formatDate, formatMonth } from "@/lib/format/format";
import { BATCH_ORIGINS } from "@/lib/schemas/entry-batch";
import { cn } from "@/lib/utils";

import { ReverseEntryDialog } from "./ReverseEntryDialog";

/**
 * Um lançamento do extrato, como linha de lista (sem tabela, sem rolagem lateral): data, descrição com uma linha de apoio
 * (condomínio quando há vários, a sub-conta com o código, unidade, nº e, no extrato, o lote, que abre a página dele) e o valor. Usada no extrato e nos lotes do lançamento manual.
 * O resto (modelo, competência, lote) fica no `title`, ao passar o mouse.
 */
export function StatementRow({
  entry,
  showCondominium = false,
  showBatch = false,
  actions,
}: {
  entry: CurrentAccountEntry;
  /** O lote reúne vários condomínios: a linha de apoio começa pelo nome do condomínio. */
  showCondominium?: boolean;
  /** A linha de apoio diz de que lote é o lançamento, com um link para a página dele (o extrato; na página do lote seria ela mesma). */
  showBatch?: boolean;
  /** As ações da linha no lugar do estorno de sempre (a página do lote oferece também editar e apagar). */
  actions?: React.ReactNode;
}) {
  const isReversal = entry.reversal_of !== null;
  const note = [entry.is_reversed ? "Estornado" : null, isReversal ? "Estorno" : null].filter(Boolean).join(" · ");
  const origin = BATCH_ORIGINS.find((item) => item.value === entry.batch_origin)?.label ?? entry.batch_origin;
  const support = [
    showCondominium ? entry.condominium_name : null,
    costCenterInline(entry.cost_center_code, entry.cost_center_name),
    entry.unit_name && `Unid. ${entry.unit_name}`,
    `Nº ${entry.registry}`,
    showBatch ? (
      <Link href={entryBatchUrl(entry.batch)} title={`Abrir o lote ${entry.batch_number}`} className="underline-offset-2 hover:text-ink hover:underline">
        Lote {entry.batch_number}
      </Link>
    ) : null,
    note,
  ].filter(Boolean);
  // As respostas sempre trazem a data e a competência; o tipo as dá como opcionais porque a mesma forma serve à escrita (o servidor as preenche pelo lote).
  const entryDate = entry.entry_date ?? entry.batch_date;
  const fullDetails = [
    entry.entry_template_name,
    `Competência ${formatMonth(entry.competence_month ?? entryDate)}`,
    `Lote ${entry.batch_number}: ${origin} ${formatDate(entry.batch_date)}`,
  ].join(" · ");
  const isCredit = entry.kind === "credit";
  const [year, month, day] = entryDate.split("-");

  return (
    <li
      title={fullDetails}
      className={cn(
        "group/row flex items-start gap-3 rounded-panel px-3 py-3 transition-colors hover:bg-surface-muted sm:gap-4",
        entry.is_reversed && "text-ink-faint"
      )}
    >
      <time dateTime={entryDate} title={`${day}/${month}/${year}`} className="w-11 shrink-0 pt-0.5 text-caption text-ink-soft tabular-nums">
        {day}/{month}
      </time>
      <div className="min-w-0 flex-1">
        <p className={cn("text-body [overflow-wrap:anywhere]", entry.is_reversed && "line-through")}>{entry.description}</p>
        <p className="mt-0.5 text-caption text-ink-soft [overflow-wrap:anywhere]">
          {support.map((part, index) => (
            <Fragment key={index}>
              {index > 0 && " · "}
              {part}
            </Fragment>
          ))}
        </p>
      </div>
      <div className="shrink-0 text-right">
        <p className={cn("whitespace-nowrap text-body font-medium tabular-nums", isCredit && !entry.is_reversed && "text-success")}>
          {isCredit ? "+" : "−"} {brl(entry.amount)}
        </p>
        <RowActions>{actions ?? (!entry.is_reversed && !isReversal && <ReverseEntryDialog entry={entry} />)}</RowActions>
      </div>
    </li>
  );
}
