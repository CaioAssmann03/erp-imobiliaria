"""Cancelling a document cancels its boleto at the gateway first (spec 077)."""

from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.finance.tests.base import body, errors

from ..errors import GatewayAccountError
from ..infrastructure.gateway.asaas_client import GatewayError, GatewayUnavailable
from ..models import BillingDocument, BillingDocumentRegistration, GatewayAccount, GatewayEvent
from ..services import cancel_billing_document as service
from ..services.process_gateway_event import process_gateway_event
from .test_gateway_webhook import make_event

pytestmark = pytest.mark.django_db

CANCEL = "billing-document-cancel"


class FakeCancellationGateway:
    def __init__(self, failure: GatewayError | None = None) -> None:
        self.deleted: list[str] = []
        self.failure = failure

    def delete_payment(self, payment_id: str) -> dict[str, Any]:
        if self.failure:
            raise self.failure
        self.deleted.append(payment_id)
        return {"deleted": True, "id": payment_id}


def refusal() -> GatewayError:
    return GatewayError(GatewayAccountError.GATEWAY_REJECTED, codes=("invalid_action",))


@pytest.fixture
def account(document: BillingDocument) -> GatewayAccount:
    return GatewayAccount.objects.create(
        company=document.unit.condominium.company, api_key="k", webhook_token="t", status=GatewayAccount.Status.ACTIVE
    )


@pytest.fixture
def registered(document: BillingDocument, account: GatewayAccount) -> BillingDocumentRegistration:
    registration = BillingDocumentRegistration.objects.create(
        document=document, gateway_account=account, registered_due_date=document.due_date, gateway_payment_id="pay_1"
    )
    document.status = BillingDocument.Status.REGISTERED
    document.save()
    return registration


def test_the_boleto_is_cancelled_at_the_gateway(document: BillingDocument, registered: BillingDocumentRegistration) -> None:
    gateway = FakeCancellationGateway()

    _ = service.cancel_billing_document(document, gateway)

    registered.refresh_from_db()
    document.refresh_from_db()
    assert gateway.deleted == ["pay_1"]
    assert document.status == BillingDocument.Status.CANCELLED
    assert registered.status == BillingDocumentRegistration.Status.CANCELLED


@pytest.mark.parametrize("failure", [refusal(), GatewayUnavailable("timeout")])
def test_nothing_changes_when_the_gateway_does_not_cancel(
    document: BillingDocument, registered: BillingDocumentRegistration, failure: GatewayError
) -> None:
    with pytest.raises(type(failure)):
        _ = service.cancel_billing_document(document, FakeCancellationGateway(failure))

    registered.refresh_from_db()
    assert BillingDocument.objects.get(pk=document.pk).status == BillingDocument.Status.REGISTERED
    assert registered.status == BillingDocumentRegistration.Status.ACTIVE


def test_a_paid_document_is_refused_before_the_gateway_is_called(
    document: BillingDocument, registered: BillingDocumentRegistration
) -> None:
    BillingDocument.objects.filter(pk=document.pk).update(status=BillingDocument.Status.PAID)
    gateway = FakeCancellationGateway()

    with pytest.raises(ValidationError):
        _ = service.cancel_billing_document(document, gateway)

    assert gateway.deleted == []


@pytest.mark.parametrize("has_cancelled_boleto", [False, True])
def test_without_a_live_boleto_the_gateway_is_not_called(
    document: BillingDocument, account: GatewayAccount, has_cancelled_boleto: bool
) -> None:
    if has_cancelled_boleto:
        _ = BillingDocumentRegistration.objects.create(
            document=document,
            gateway_account=account,
            registered_due_date=document.due_date,
            gateway_payment_id="pay_1",
            status=BillingDocumentRegistration.Status.CANCELLED,
        )
        BillingDocument.objects.filter(pk=document.pk).update(status=BillingDocument.Status.REGISTERED)
    gateway = FakeCancellationGateway()

    cancelled = service.cancel_billing_document(document, gateway)

    assert cancelled.status == BillingDocument.Status.CANCELLED
    assert gateway.deleted == []


def test_the_event_our_cancellation_causes_is_ignored(
    document: BillingDocument, registered: BillingDocumentRegistration, account: GatewayAccount
) -> None:
    _ = service.cancel_billing_document(document, FakeCancellationGateway())

    event = process_gateway_event(make_event(account, {"id": "evt_d", "event": "PAYMENT_DELETED", "payment": {"id": "pay_1"}}))

    assert (event.outcome, event.reason) == (GatewayEvent.Outcome.IGNORED, "registration_not_active")


@pytest.mark.parametrize(
    ("failure", "expected_status", "code"),
    [
        (refusal(), status.HTTP_400_BAD_REQUEST, "gateway_account.gateway.rejected"),
        (GatewayUnavailable("timeout"), status.HTTP_503_SERVICE_UNAVAILABLE, "gateway_account.gateway.unavailable"),
    ],
)
def test_the_api_reports_why_it_did_not_cancel(
    api_client: APIClient,
    document: BillingDocument,
    registered: BillingDocumentRegistration,
    monkeypatch: pytest.MonkeyPatch,
    failure: GatewayError,
    expected_status: int,
    code: str,
) -> None:
    monkeypatch.setattr(service, "AsaasClient", lambda api_key: FakeCancellationGateway(failure))

    response = api_client.post(reverse(CANCEL, args=[document.pk]))

    assert response.status_code == expected_status
    assert [item["code"] for item in errors(response)] == [code]
    assert BillingDocument.objects.get(pk=document.pk).status == BillingDocument.Status.REGISTERED


def test_the_api_answers_the_cancelled_document_without_a_boleto(
    api_client: APIClient,
    document: BillingDocument,
    registered: BillingDocumentRegistration,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(service, "AsaasClient", lambda api_key: FakeCancellationGateway())

    response = api_client.post(reverse(CANCEL, args=[document.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert (body(response)["status"], body(response)["registration"]) == ("cancelled", None)
