from typing import Any, Protocol

from django.db import transaction

from apps.billing.infrastructure.gateway.asaas_client import AsaasClient
from apps.billing.models import BillingDocument, BillingDocumentRegistration


class CancellationGateway(Protocol):
    def delete_payment(self, payment_id: str) -> dict[str, Any]: ...


@transaction.atomic
def cancel_billing_document(
    document: BillingDocument, client: CancellationGateway | None = None
) -> BillingDocument:
    """Cancel an issued or registered document; the model refuses any other transition (spec 077).

    A live boleto is cancelled at the gateway first: if it is refused or the gateway is unavailable the error is raised
    and nothing changes here, so a document is never cancelled while its boleto can still be paid.
    """
    _ = BillingDocument.objects.select_for_update().get(pk=document.pk)
    document.refresh_from_db()
    document.status = BillingDocument.Status.CANCELLED
    document.full_clean()
    registration = (
        BillingDocumentRegistration.objects.select_related("gateway_account")
        .filter(document=document, status=BillingDocumentRegistration.Status.ACTIVE)
        .first()
    )
    if registration is not None:
        _cancel_boleto(registration, client or AsaasClient(api_key=registration.gateway_account.api_key))
    document.save()
    return document


def _cancel_boleto(registration: BillingDocumentRegistration, gateway: CancellationGateway) -> None:
    _ = gateway.delete_payment(registration.gateway_payment_id)
    registration.status = BillingDocumentRegistration.Status.CANCELLED
    registration.full_clean()
    registration.save()
