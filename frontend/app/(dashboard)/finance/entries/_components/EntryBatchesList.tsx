"use client";

import { keepPreviousData } from "@tanstack/react-query";
import { Hash } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Fragment, useRef, useState } from "react";

import { CompactFilter, type CompactFilterGroup } from "@/components/filters/CompactFilter";
import { DateSelect } from "@/components/dates/DateSelect";
import { ShowMore } from "@/components/data-list";
import { ScopeSearchCard, ScopeSearchRow } from "@/components/filters/ScopeSearchCard";
import { RegistryList, RegistryListHeading } from "@/components/layout/RegistryList";
import { Button } from "@/components/ui/button";
import { useGrowingLimit } from "@/hooks/use-growing-limit";
import { entryBatchesList, useEntryBatchesList, useEntryBatchesNextNumber } from "@/lib/api/generated";
import type { EntryBatchesListOrigin } from "@/lib/api/generated/models";
import { apiErrorMessage } from "@/lib/errors/form-errors";
import { toast } from "@/lib/errors/toast";
import {
  decideEntryBatchOpening,
  entryBatchLookupParams,
  entryBatchUrl,
  groupBatchesByMonth,
  isRealDay,
  newEntryBatchUrl,
  nextBatchNumberHint,
} from "@/lib/finance/entry-batch-workspace";
import { formatDate, todayIso } from "@/lib/format/format";
import { BATCH_ORIGINS } from "@/lib/schemas/entry-batch";

import { EntryBatchListItem } from "./EntryBatchListItem";

/** O que a coluna diz abaixo dos campos quando o lote não abre: falta o dia ou o número, ou o número é de outro dia. */
type Notice = { kind: "missing" } | { kind: "other-date"; batchId: string; batchDate: string; number: number };

/**
 * Client Component: a coluna da esquerda do lançamento manual. Em cima, o **dia** (digitável em `dd/mm/aaaa` ou pelo calendário, `DateSelect`) e o **número do lote**, e o botão
 * **Abrir** (ou Enter): o número é consultado na API dentro do mês do dia digitado (cada mês numera seus lotes a partir de 1) e `decideEntryBatchOpening` decide: um lote que existe naquele dia abre; um número de outro dia do mês avisa de que dia ele é e não abre nada;
 * um número que não existe abre a tela de lançar de um lote novo com aquele dia e aquele número. Abre só ao pedir (e não ao digitar), porque "1" e "12" são números diferentes.
 * Com o dia digitado, a coluna diz o **próximo número livre** do mês dele (a API o dá, pela regra de quando o lote é criado sem número) e o **Usar** o coloca no campo.
 * Abaixo, os lotes do mais recente ao mais antigo, **repartidos por mês**, 10 de cada vez, cortados pelo dia digitado e pelo filtro discreto de origem, com o aberto marcado; cada um
 * diz quantos lançamentos tem e o saldo (`EntryBatchListItem`). Um lote nunca se exclui.
 */
export function EntryBatchesList({ openBatchId, className }: { openBatchId: string | null; className?: string }) {
  const router = useRouter();
  const [date, setDate] = useState("");
  const [numberText, setNumberText] = useState("");
  const [origin, setOrigin] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);
  const [isOpening, setIsOpening] = useState(false);
  const numberInput = useRef<HTMLInputElement>(null);

  const { limit, showMore } = useGrowingLimit(`${origin}|${date}`);
  const { data, isLoading, isPlaceholderData } = useEntryBatchesList(
    {
      limit,
      ...(origin ? { origin: origin as EntryBatchesListOrigin } : {}),
      ...(date ? { batch_date: date } : {}),
    },
    { query: { placeholderData: keepPreviousData } }
  );
  const results = data?.results ?? [];
  // O próximo número livre só se consulta com um dia que existe: a API o calcula no mês dele.
  const { data: nextNumber } = useEntryBatchesNextNumber({ batch_date: date }, { query: { enabled: isRealDay(date) } });

  const open = async (event: React.FormEvent) => {
    event.preventDefault();
    setNotice(null);
    // Sem nenhum lote achado ainda, só um dia ou um número que não valem respondem "waiting": é a checagem antes de consultar a API.
    const typed = decideEntryBatchOpening(date, numberText, null);
    if (typed.kind !== "new") {
      setNotice({ kind: "missing" });
      return;
    }
    setIsOpening(true);
    try {
      const found = (await entryBatchesList(entryBatchLookupParams(typed.key))).results[0];
      const opening = decideEntryBatchOpening(date, numberText, found ? { id: found.id, batch_date: found.batch_date } : null);
      if (opening.kind === "open") router.push(entryBatchUrl(opening.batchId));
      else if (opening.kind === "new") router.push(newEntryBatchUrl(opening.key));
      else if (opening.kind === "other-date") setNotice(opening);
    } catch (error) {
      toast.error(apiErrorMessage(error, "Não foi possível consultar o lote."));
    } finally {
      setIsOpening(false);
    }
  };

  const groups: CompactFilterGroup[] = [{ key: "origin", label: "Origem", value: origin, onChange: setOrigin, options: BATCH_ORIGINS }];

  return (
    <RegistryList
      label="Lançamento manual"
      title="Lançamento manual"
      toolbar={
        <>
          <ScopeSearchCard>
            <ScopeSearchRow>
              <DateSelect
                className="flex-1"
                label="Data do lote"
                value={date}
                today={todayIso()}
                placeholder="Data do lote"
                allLabel="Limpar a data"
                onChange={(value) => {
                  setDate(value);
                  setNotice(null);
                }}
              />
              <CompactFilter groups={groups} onClear={() => setOrigin("")} />
            </ScopeSearchRow>
            <form onSubmit={open} className="border-t border-ink/10">
              <ScopeSearchRow>
                <Hash className="size-4 shrink-0" aria-hidden />
                <input
                  ref={numberInput}
                  type="text"
                  inputMode="numeric"
                  autoComplete="off"
                  aria-label="Número do lote"
                  placeholder="Número do lote"
                  value={numberText}
                  onChange={(event) => {
                    setNumberText(event.target.value.replace(/\D/g, "").slice(0, 10));
                    setNotice(null);
                  }}
                  className="min-w-0 flex-1 bg-transparent text-body text-ink outline-none placeholder:text-ink-faint"
                />
                <Button type="submit" size="sm" disabled={isOpening}>
                  {isOpening ? "Abrindo…" : "Abrir"}
                </Button>
              </ScopeSearchRow>
            </form>
          </ScopeSearchCard>
          <p role="status" aria-live="polite" className="min-h-5 px-2 text-caption text-ink-soft">
            {notice?.kind === "missing" && "Digite o dia e o número do lote para abrir a tela de lançamentos."}
            {notice?.kind === "other-date" && (
              <>
                O lote {notice.number} é do dia {formatDate(notice.batchDate)}.{" "}
                <Link href={entryBatchUrl(notice.batchId)} className="font-medium text-brand underline-offset-2 hover:underline">
                  Abrir esse lote
                </Link>
              </>
            )}
            {!notice && isRealDay(date) && nextNumber && (
              <>
                {nextBatchNumberHint(date, nextNumber.number)}{" "}
                <button
                  type="button"
                  onClick={() => {
                    setNumberText(String(nextNumber.number));
                    numberInput.current?.focus(); // com o foco no campo, o Enter abre
                  }}
                  className="font-medium text-brand underline-offset-2 hover:underline"
                >
                  Usar
                </button>
              </>
            )}
          </p>
        </>
      }
      navLabel="Lista de lotes"
      isLoading={isLoading}
      isPlaceholderData={isPlaceholderData}
      isEmpty={results.length === 0}
      emptyMessage={origin || date ? "Nenhum lote com esse filtro." : "Nenhum lançamento manual ainda."}
      footer={data && <ShowMore shown={results.length} total={data.count} noun="lote(s)" onMore={showMore} />}
      className={className}
    >
      {groupBatchesByMonth(results).map((group) => (
        <Fragment key={group.month}>
          <RegistryListHeading>{group.label}</RegistryListHeading>
          {group.batches.map((batch) => (
            <EntryBatchListItem key={batch.id} batch={batch} isOpen={batch.id === openBatchId} dimmed={Boolean(openBatchId)} />
          ))}
        </Fragment>
      ))}
    </RegistryList>
  );
}
