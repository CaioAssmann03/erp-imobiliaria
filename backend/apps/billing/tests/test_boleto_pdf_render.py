"""The draft boleto: Brazilian formats, the printed terms and the rendered PDF (spec 027, R1, R2, R6)."""

from datetime import date
from decimal import Decimal

import pytest
from django.template.loader import render_to_string

from apps.billing.models import CondominiumBillingRules
from apps.billing.infrastructure.rendering import boleto_template

from ..models import BillingDocument, BillingDocumentRegistration, GatewayAccount
from apps.core.infrastructure import formatting
from apps.core.infrastructure.pdf import _refuse_every_url

from ..services.render_billing_document_pdf import TEMPLATE, render_billing_document_pdf

pytestmark = pytest.mark.django_db


def test_money_is_written_the_brazilian_way() -> None:
    assert formatting.format_money(Decimal("1234567.5")) == "R$ 1.234.567,50"
    assert formatting.format_money(Decimal("0.05")) == "R$ 0,05"


def test_percentages_drop_empty_cents() -> None:
    assert boleto_template.format_percentage(Decimal("2.00")) == "2%"
    assert boleto_template.format_percentage(Decimal("1.50")) == "1,50%"


def test_documents_and_months_are_formatted() -> None:
    assert boleto_template.format_cpf_cnpj("12345678909") == "123.456.789-09"
    assert boleto_template.format_cpf_cnpj("11222333000181") == "11.222.333/0001-81"
    assert formatting.format_month(date(2026, 3, 1)) == "março/2026"
    assert formatting.format_date(date(2026, 10, 5)) == "05/10/2026"


def test_the_digitable_line_is_grouped_the_banking_way() -> None:
    grouped = "46191.11000 00000.000000 14568.761010 6 16510000012000"

    assert boleto_template.format_digitable_line("46191110000000000000014568761010616510000012000") == grouped
    assert boleto_template.format_digitable_line(grouped) == grouped
    assert boleto_template.format_digitable_line("123") == "123"


def printed(document: BillingDocument) -> str:
    return render_to_string(TEMPLATE, boleto_template.template_context(document))


def test_the_page_names_everyone_and_everything_it_charges(document: BillingDocument) -> None:
    page = printed(document)

    for text in ("Residencial Sol", "11.222.333/0001-81", "Maria Souza", "101", "outubro/2026", "10/10/2026", "R$ 450,00"):
        assert text in page
    assert "Taxa condominial" in page and "Taxa Ordinária" in page and "R$ 400,00" in page and "R$ 50,00" in page


def test_the_page_is_a_draft_without_bank_data(document: BillingDocument) -> None:
    page = printed(document)

    assert "RASCUNHO" in page
    assert "Sem valor para pagamento" in page
    assert "aparecem quando o título for registrado" in page


def test_the_terms_come_from_the_document(document: BillingDocument) -> None:
    assert boleto_template.payment_terms(document) == [
        "Desconto de 5% para pagamento até 3 dias antes do vencimento.",
        "Multa de 2% após o vencimento.",
        "Juros de 1% ao mês, cobrados pelo mês cheio, após 1 dia de tolerância.",
    ]


def test_the_first_days_fine_and_per_day_interest_are_described(document: BillingDocument) -> None:
    document.initial_late_fee_percentage = Decimal("1.00")
    document.initial_late_fee_days = 5
    document.interest_calculation = CondominiumBillingRules.InterestCalculation.PER_DAY
    document.interest_grace_days = 0
    document.discount_percentage = Decimal(0)

    assert boleto_template.payment_terms(document) == [
        "Multa de 1% nos primeiros 5 dias de atraso e de 2% depois.",
        "Juros de 1% ao mês, calculados por dia de atraso.",
    ]


def test_text_typed_by_staff_is_escaped(document: BillingDocument) -> None:
    document.payer.name = '<img src="http://attacker.invalid/x.png">'

    page = printed(document)

    assert "<img" not in page
    assert "&lt;img" in page


def test_rendering_produces_a_pdf(document: BillingDocument) -> None:
    content = render_billing_document_pdf(document)

    assert content.startswith(b"%PDF")
    assert len(content) > 1000


def test_rendering_refuses_every_url() -> None:
    with pytest.raises(ValueError, match="external resources"):
        _refuse_every_url("http://attacker.invalid/logo.png")


BARCODE = "46196165100000120001110000000000001456876101"


def register(document: BillingDocument, **overrides: object) -> BillingDocumentRegistration:
    account = GatewayAccount.objects.create(
        company=document.unit.condominium.company, api_key="k", webhook_token="t", status=GatewayAccount.Status.ACTIVE
    )
    fields: dict[str, object] = {
        "document": document,
        "gateway_account": account,
        "registered_due_date": date(2026, 11, 20),
        "gateway_payment_id": "pay_1",
        "digitable_line": "46191.11000 00000.000000 14568.761010 6 16510000012000",
        "boleto_url": "https://asaas.test/boleto/1",
        "pix_payload": "00020126pix-copia-e-cola",
        "barcode": BARCODE,
    }
    registration = BillingDocumentRegistration.objects.create(**{**fields, **overrides})
    set_status(document, BillingDocument.Status.REGISTERED)
    return registration


def set_status(document: BillingDocument, status: str) -> None:
    BillingDocument.objects.filter(pk=document.pk).update(status=status)
    document.refresh_from_db()


def assert_cannot_be_paid(page: str) -> None:
    assert "Sem valor para pagamento" in page
    for payment_data in ("46191.11000", "00020126pix", "asaas.test", "<svg", "Código de barras"):
        assert payment_data not in page


def test_a_registered_document_prints_a_statement_with_how_to_pay(document: BillingDocument) -> None:
    _ = register(document)

    page = printed(document)

    assert document.slip_state == BillingDocument.SlipState.PAYABLE
    assert "Boleto de cobrança" in page and 'width="103mm"' in page
    assert "RASCUNHO" not in page and "Sem valor para pagamento" not in page
    for text in ("Taxa condominial", "R$ 450,00", "20/11/2026", "46191.11000", "00020126pix-copia-e-cola", "<svg"):
        assert text in page
    assert 'href="https://asaas.test/boleto/1"' in page
    assert render_billing_document_pdf(document).startswith(b"%PDF-")


def test_a_paid_document_prints_like_a_registered_one(document: BillingDocument) -> None:
    _ = register(document)
    set_status(document, BillingDocument.Status.PAID)

    page = printed(document)

    assert "Boleto de cobrança" in page and "46191.11000" in page and "<svg" in page


def test_without_a_pix_payload_there_is_no_qr_code(document: BillingDocument) -> None:
    _ = register(document, pix_payload="", barcode="")

    page = printed(document)

    assert "46191.11000" in page
    assert "<svg" not in page and "Pix" not in page


@pytest.mark.parametrize("barcode", ["", "123", "4619616510000012000111000000000000145687610X"])
def test_a_bar_code_is_drawn_only_from_the_44_digits(document: BillingDocument, barcode: str) -> None:
    _ = register(document, pix_payload="", barcode=barcode)

    assert "<svg" not in printed(document)


def test_only_an_https_boleto_link_is_printed(document: BillingDocument) -> None:
    _ = register(document, boleto_url="http://asaas.test/boleto/1")

    assert "asaas.test" not in printed(document)


def test_a_cancelled_document_says_so_and_cannot_be_paid(document: BillingDocument) -> None:
    _ = register(document)
    set_status(document, BillingDocument.Status.CANCELLED)

    page = printed(document)

    assert "CANCELADO" in page and "BOLETO CANCELADO" not in page
    assert_cannot_be_paid(page)


def test_a_boleto_cancelled_at_the_gateway_says_so(document: BillingDocument) -> None:
    registration = register(document)
    BillingDocumentRegistration.objects.filter(pk=registration.pk).update(
        status=BillingDocumentRegistration.Status.CANCELLED
    )

    page = printed(document)

    assert "BOLETO CANCELADO" in page
    assert_cannot_be_paid(page)
