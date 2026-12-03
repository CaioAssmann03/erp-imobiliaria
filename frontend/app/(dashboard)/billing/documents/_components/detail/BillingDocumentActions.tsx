"use client";

import { Button } from "@/components/ui/button";
import type { BillingDocument } from "@/lib/api/generated/models";
import { canCancelDocument, canReissueDocument, pdfButton } from "@/lib/billing/billing-documents";

import { CancelBillingDocumentButton } from "./CancelBillingDocumentButton";
import { ReissueBillingDocumentDialog } from "./ReissueBillingDocumentDialog";
import { useBillingDocumentPdf } from "./use-billing-document-pdf";

/** O PDF do sistema (o boleto, depois do registro; gerado na hora), a reemissão (só registrado) e o cancelamento (só emitido ou registrado). */
export function BillingDocumentActions({ document }: { document: BillingDocument }) {
  const { download, isPending } = useBillingDocumentPdf(document.id);
  const pdf = pdfButton(document.status, document.registration !== null);

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Button type="button" variant={pdf.isMain ? "default" : "secondary"} disabled={isPending} onClick={download}>
        {isPending ? "Gerando PDF…" : pdf.label}
      </Button>
      {canReissueDocument(document.status) && <ReissueBillingDocumentDialog document={document} />}
      {canCancelDocument(document.status) && <CancelBillingDocumentButton document={document} />}
    </div>
  );
}
