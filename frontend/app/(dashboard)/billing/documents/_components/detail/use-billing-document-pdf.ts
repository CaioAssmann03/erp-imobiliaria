"use client";

import { useState } from "react";

import { billingDocumentsPdf2 } from "@/lib/api/generated";
import { apiErrorMessage } from "@/lib/errors/form-errors";
import { toast } from "@/lib/errors/toast";

/** Baixa o PDF do documento, sempre gerado na hora: o guardado pode ser de antes do registro, da 2ª via ou do cancelamento. */
export function useBillingDocumentPdf(documentId: string) {
  const [isPending, setIsPending] = useState(false);

  const download = async () => {
    setIsPending(true);
    try {
      const result = await billingDocumentsPdf2(documentId);
      window.location.assign(result.download_url);
    } catch (error) {
      toast.error(apiErrorMessage(error, "Não foi possível obter o PDF."));
    } finally {
      setIsPending(false);
    }
  };

  return { download, isPending };
}
