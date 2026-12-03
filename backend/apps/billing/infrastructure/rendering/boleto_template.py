"""What the boleto PDF template prints: Brazilian formats, the payment terms (spec 027) and how to pay (spec 076)."""

from decimal import Decimal
from typing import Any

import segno
from django.utils.safestring import SafeString, mark_safe

from apps.billing.infrastructure.rendering.interleaved_barcode import interleaved_2_of_5_svg
from apps.billing.models import BillingDocument, BillingDocumentRegistration, CondominiumBillingRules
from apps.core.infrastructure.formatting import format_date, format_money, format_month
from apps.core.models import Address
from apps.persons.models import Person

CPF_LENGTH = 11
CNPJ_LENGTH = 14
PIX_QR_MODULE_SIZE = 3
DIGITABLE_LINE_LENGTH = 47
BARCODE_LENGTH = 44
DRAFT_FILE_PREFIX = "boleto-rascunho"
REGISTERED_FILE_PREFIX = "boleto"

def format_percentage(value: Decimal) -> str:
    return f"{value:.2f}".replace(".", ",").removesuffix(",00") + "%"


def format_days(days: int) -> str:
    return f"{days} dia" if days == 1 else f"{days} dias"


def format_cpf_cnpj(digits: str) -> str:
    if len(digits) == CPF_LENGTH:
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    if len(digits) == CNPJ_LENGTH:
        return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"
    return digits


def format_digitable_line(line: str) -> str:
    """The 47 digits in the groups printed on a boleto; any other text is left as the gateway sent it."""
    if len(line) != DIGITABLE_LINE_LENGTH or not line.isdigit():
        return line
    return (
        f"{line[:5]}.{line[5:10]} {line[10:15]}.{line[15:21]} {line[21:26]}.{line[26:32]} {line[32]} {line[33:]}"
    )


def payer_document(person: Person) -> str:
    """The payer's CPF or CNPJ formatted, or an empty text when the person has neither."""
    if hasattr(person, "people_individual"):
        return format_cpf_cnpj(person.people_individual.cpf)
    if hasattr(person, "people_legal"):
        return format_cpf_cnpj(person.people_legal.cnpj)
    return ""


def address_line(address: Address | None) -> str:
    if address is None:
        return ""
    street = ", ".join(part for part in (address.street, address.number, address.complement) if part)
    place = " - ".join(part for part in (address.district, address.city) if part)
    region = f"{place}/{address.state}" if place and address.state else place
    return " - ".join(part for part in (street, region) if part)


def payment_terms(document: BillingDocument) -> list[str]:
    """The instructions printed under the items, built only from the terms copied onto the document."""
    terms: list[str] = []
    if document.discount_percentage > 0:
        deadline = (
            f"até {format_days(document.discount_days)} antes do vencimento"
            if document.discount_days
            else "até o vencimento"
        )
        over_fee = " (sobre o valor sem a tarifa)" if document.fee_amount() > 0 else ""
        terms.append(f"Desconto de {format_percentage(document.discount_percentage)}{over_fee} para pagamento {deadline}.")
    if document.late_fee_percentage > 0:
        if document.initial_late_fee_percentage is not None and document.initial_late_fee_days:
            terms.append(
                f"Multa de {format_percentage(document.initial_late_fee_percentage)} nos primeiros "
                f"{format_days(document.initial_late_fee_days)} de atraso e de "
                f"{format_percentage(document.late_fee_percentage)} depois."
            )
        else:
            terms.append(f"Multa de {format_percentage(document.late_fee_percentage)} após o vencimento.")
    if document.monthly_interest_percentage > 0:
        counting = (
            "calculados por dia de atraso"
            if document.interest_calculation == CondominiumBillingRules.InterestCalculation.PER_DAY
            else "cobrados pelo mês cheio"
        )
        grace = f", após {format_days(document.interest_grace_days)} de tolerância" if document.interest_grace_days else ""
        terms.append(f"Juros de {format_percentage(document.monthly_interest_percentage)} ao mês, {counting}{grace}.")
    return terms


def download_file_name(document: BillingDocument) -> str:
    is_draft = document.slip_state == BillingDocument.SlipState.DRAFT
    prefix = DRAFT_FILE_PREFIX if is_draft else REGISTERED_FILE_PREFIX
    return f"{prefix}-{document.unit.name}-{document.reference_month:%Y-%m}.pdf"


def pix_qr_code(payload: str) -> SafeString:
    """The QR code as inline SVG (the renderer loads no image); the markup is `segno`'s own, the payload is only data."""
    return mark_safe(segno.make_qr(payload, error="m").svg_inline(scale=PIX_QR_MODULE_SIZE))


def bar_code(digits: str) -> SafeString | str:
    """The bar code of the boleto, or nothing when the gateway did not send its 44 digits."""
    if len(digits) != BARCODE_LENGTH or not digits.isdecimal():
        return ""
    return interleaved_2_of_5_svg(digits)


def how_to_pay(registration: BillingDocumentRegistration) -> dict[str, Any]:
    url = registration.boleto_url
    return {
        "digitable_line": format_digitable_line(registration.digitable_line),
        # The link comes from the gateway: only an https one is printed.
        "boleto_url": url if url.startswith("https://") else "",
        "bar_code": bar_code(registration.barcode),
        "pix_payload": registration.pix_payload,
        "pix_qr_code": pix_qr_code(registration.pix_payload) if registration.pix_payload else "",
    }


def template_context(document: BillingDocument) -> dict[str, Any]:
    unit = document.unit
    condominium = unit.condominium
    company = condominium.company
    state = document.slip_state
    registration = document.active_registration if state == BillingDocument.SlipState.PAYABLE else None
    return {
        "state": state.value,
        "how_to_pay": how_to_pay(registration) if registration else None,
        "administrator_name": company.legal_name,
        "administrator_cnpj": format_cpf_cnpj(company.cnpj),
        "beneficiary_name": condominium.name,
        "beneficiary_cnpj": format_cpf_cnpj(condominium.cnpj),
        "beneficiary_address": address_line(condominium.address),
        "payer_name": document.payer.name,
        "payer_document": payer_document(document.payer),
        "unit_label": f"{unit.block.name} - {unit.name}" if unit.block else unit.name,
        "reference_month": format_month(document.reference_month),
        "competence_month": format_month(document.competence_month),
        # A second copy moves the due date of the boleto, not of the document.
        "due_date": format_date(registration.registered_due_date if registration else document.due_date),
        "total": format_money(document.amount),
        "items": [
            {
                "description": item.description,
                "cost_center": item.cost_center.name if item.cost_center else "",
                "amount": format_money(item.amount),
            }
            for item in document.items.all()
        ],
        "payment_terms": payment_terms(document),
    }
