---
summary: Spec 076 — once registered, the document PDF is the system's boleto: items, digitable line, Pix QR, bar code; cancelled ones say so.
read-when: you change what the billing document PDF prints, or the PDF and boleto buttons of the document page
skip-if: the draft PDF, storage and signed URL → apps/billing.md; the registration itself → features/031-gateway-charge-registration.md; the boleto section of the page → features/036-registration-payment-screens.md
---
# 076 — The system's boleto of a registered document

**Status:** in-progress · **Level:** full · **Roadmap:** none · **Apps:** billing, frontend · **Frontend impact:** new screens

## Open questions
None.

## Decisions
| Date | Decision | Decided by |
|---|---|---|
| 2026-12-03 | Before registration the PDF stays the draft (*RASCUNHO*). After it, the PDF is a **Demonstrativo de cobrança** without watermark: items, digitable line, Pix QR and copy-and-paste, link to the boleto. No bar code of our own: the payable boleto is the gateway's | the user |
| 2026-12-03 | The document page's main button, **Baixar boleto**, opens the gateway's boleto | the user |
| 2026-12-03 | (replaces the two rows above where they differ) The system's PDF draws the **bar code** and is the main boleto, so the payer does not see the gateway's header; it does not follow the full bank layout (*ficha de compensação*), accepted for the demonstration. The gateway's page stays as a link in the *Boleto* section. Title and file name say *boleto* | the user |
| 2026-12-03 | (replaces the link in the rows above) The PDF prints **no link** to the gateway's page; the screen keeps *Abrir no Asaas* | the user |
| 2026-12-03 | A **paid** document prints like a registered one (payment data included) | the user |
| 2026-12-03 | A cancelled document, or a boleto the gateway cancelled with no second copy yet, prints a warning: *Sem valor para pagamento*, no payment data | the user |

## R — Requirements
After a boleto is registered the system's PDF still said *RASCUNHO* and *Sem valor para pagamento*, and only the gateway's boleto (which does not list the items) could be paid. The PDF must show what is charged and how to pay it.
- [x] R1 — An issued document with no active registration prints the draft, as before
- [x] R2 — A registered or paid document with an active registration prints the boleto: no watermark, no *Sem valor para pagamento*, the items, the due date of the registration, the digitable line; no link to the gateway's page
- [x] R3 — With a Pix payload the statement prints its QR code and copy-and-paste text; without one it prints neither
- [x] R4 — A cancelled document prints *CANCELADO*; a registered one without an active registration prints *BOLETO CANCELADO*; both say *Sem valor para pagamento* and carry no payment data
- [x] R5 — The downloaded file is named `boleto-rascunho-…` for a draft and `boleto-…` otherwise
- [x] R6 — With an active registration the page's main button is **Baixar boleto** and downloads the system's PDF; the button always downloads a PDF rendered now
- [x] R7 — The bar code is Interleaved 2 of 5 from the 44 digits of the registration, 103 × 13 mm; other values draw none

## E — Entities
No schema change. `BillingDocument` gains `SlipState` (`draft`, `payable`, `slip_cancelled`, `cancelled`) and the derived `slip_state`.

## A — Approach
- The state is derived by the model; the renderer only chooses what to print for it.
- The PDF button calls `POST /{id}/pdf/` (generate now) instead of reading the stored file, so it never shows a state that changed since. Rejected: regenerating on every state change, or comparing timestamps (the registration is also changed by queryset updates, which do not move `updated_at`).
- The Pix QR is drawn from the stored payload as inline SVG with `segno` (new dependency, no dependencies of its own): the renderer refuses every URL.

## S — Structure
`apps/billing/models/billing_document.py`, `infrastructure/rendering/boleto_template.py`, `infrastructure/rendering/interleaved_barcode.py`, `infrastructure/rendering/templates/billing/boleto.html` (was `boleto_draft.html`), `services/render_billing_document_pdf.py`, `views/billing_document_views.py`, `requirements.in` and lockfiles; frontend `lib/billing/billing-documents.ts`, `billing/documents/_components/detail/BillingDocumentActions.tsx`, `use-billing-document-pdf.ts`.
| Method | URL | Request | Response | Notes |
|---|---|---|---|---|
| GET, POST | `/api/billing-documents/{id}/pdf/` | unchanged | unchanged | only the file content and name change |

## O — Operations
1. Add `segno` and recompile the lockfiles. 2. `slip_state`. 3. Template and context. 4. File name. 5. Frontend buttons.

## N — Norms
Business states are derived in the model (`conventions/practices.md` §2).

## S — Safeguards
The renderer still loads nothing from outside. The gateway's link is not printed. No API contract or data change. `GET` keeps answering the last generated file.

## Test plan
| Criterion | Test |
|---|---|
| R1 | `apps/billing/tests/test_boleto_pdf_render.py::test_the_page_is_a_draft_without_bank_data` |
| R2 | `apps/billing/tests/test_boleto_pdf_render.py::test_a_registered_document_prints_a_statement_with_how_to_pay` · `::test_a_paid_document_prints_like_a_registered_one` |
| R3 | `apps/billing/tests/test_boleto_pdf_render.py::test_a_registered_document_prints_a_statement_with_how_to_pay` · `::test_without_a_pix_payload_there_is_no_qr_code` |
| R2 (grouping of the digitable line) | `apps/billing/tests/test_boleto_pdf_render.py::test_the_digitable_line_is_grouped_the_banking_way` |
| R4 | `apps/billing/tests/test_boleto_pdf_render.py::test_a_cancelled_document_says_so_and_cannot_be_paid` · `::test_a_boleto_cancelled_at_the_gateway_says_so` |
| R5 | `apps/billing/tests/test_billing_document_pdf_api.py::test_the_file_of_a_registered_document_is_named_a_boleto` |
| R7 | `apps/billing/tests/test_interleaved_barcode.py` · `test_boleto_pdf_render.py::test_a_bar_code_is_drawn_only_from_the_44_digits`; read back from the rendered PDF with `zbar` once, by hand |
| R6 | `frontend/tests/billing-boleto.test.mjs` (`payableBoletoUrl`, `pdfButton`); that the button regenerates is checked by hand: a gap written down |

## Definition of done
- [x] Every criterion R1… has a passing test in the Test plan
- [x] `pytest apps -q` green; `manage.py check` and `makemigrations --check --dry-run` clean
- [x] `python backend/docs/tools/check_docs.py` passes
- [x] N/A — no API change (same endpoints, fields and responses)
- [x] `docs/apps/billing.md` and `frontend/docs/domain-model.md` updated
- [x] Index in `features/README.md` updated (no roadmap part)
