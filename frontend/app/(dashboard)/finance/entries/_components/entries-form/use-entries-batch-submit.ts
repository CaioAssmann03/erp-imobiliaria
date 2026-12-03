"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import type { UseFormSetError } from "react-hook-form";

import { useEntryBatchesCreate } from "@/lib/api/generated";
import type { EntryBatch } from "@/lib/api/generated/models";
import { applyServerErrors } from "@/lib/errors/form-errors";
import { toast } from "@/lib/errors/toast";
import { entryBatchUrl } from "@/lib/finance/entry-batch-workspace";
import { entryBatchToPayload, type EntriesBatchFormInput, type EntriesBatchFormOutput } from "@/lib/schemas/entry-batch";

import { postedMessage, toFormPath, usePostEntryLines } from "./use-post-entry-lines";

/**
 * Lançamento manual em lote, em três passos: a conta corrente de cada condomínio (criada se faltar), o lote e os lançamentos (todos juntos ou nenhum).
 * Se os lançamentos forem recusados, o lote já criado é reaproveitado ao tentar de novo, em vez de criar outro vazio.
 */
export function useEntriesBatchSubmit(setError: UseFormSetError<EntriesBatchFormInput>) {
  const router = useRouter();
  const createBatch = useEntryBatchesCreate();
  const { resolveAccounts, post } = usePostEntryLines();
  const batchId = useRef<string | undefined>(undefined);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const submit = async (values: EntriesBatchFormOutput) => {
    setIsSubmitting(true);
    try {
      const accounts = await resolveAccounts(values.lines);
      if (!batchId.current) {
        const batch = await createBatch.mutateAsync({ data: entryBatchToPayload(values) as unknown as EntryBatch });
        batchId.current = batch.id;
      }
      const count = await post(batchId.current, values.lines, accounts);
      toast.success(postedMessage(count));
      router.push(entryBatchUrl(batchId.current));
    } catch (error) {
      toast.error(applyServerErrors(error, setError, toFormPath));
    } finally {
      setIsSubmitting(false);
    }
  };

  return { submit, isSubmitting };
}
