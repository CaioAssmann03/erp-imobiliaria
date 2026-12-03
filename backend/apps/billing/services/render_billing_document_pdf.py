from django.template.loader import render_to_string

from apps.billing.infrastructure.rendering.boleto_template import template_context
from apps.billing.models import BillingDocument
from apps.core.infrastructure.pdf import render_pdf

TEMPLATE = "billing/boleto.html"


def render_billing_document_pdf(document: BillingDocument) -> bytes:
    """The PDF of a document as bytes: a draft or the statement of its boleto (the renderer loads nothing from outside)."""
    return render_pdf(render_to_string(TEMPLATE, template_context(document)))
