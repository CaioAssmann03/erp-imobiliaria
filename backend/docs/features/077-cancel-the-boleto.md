---
summary: Spec 077 — cancelling a billing document cancels its live boleto at the gateway first; if the gateway does not, nothing is cancelled.
read-when: you change how a billing document is cancelled, or investigate a boleto that stayed payable after a cancellation
skip-if: the second copy → features/034-overdue-handling-reissue.md; the gateway's cancellation events → features/034-overdue-handling-reissue.md; what a cancelled PDF prints → features/076-registered-document-statement.md
---
# 077 — Cancelling the document cancels the boleto

**Status:** in-progress · **Level:** full · **Roadmap:** none · **Apps:** billing, frontend · **Frontend impact:** new screens

## Open questions
None.

## Decisions
| Date | Decision | Decided by |
|---|---|---|
| 2026-12-03 | When the gateway is unavailable or refuses, the document is **not** cancelled: the error is shown and staff try again. A document is never cancelled here while its boleto can be paid there | the user |

## R — Requirements
Cancelling only changed our status: the boleto stayed payable at Asaas and its payment reached the unprocessed queue.
- [x] R1 — Cancelling a document with an active registration deletes the charge at the gateway, marks the registration `cancelled` and the document `cancelled`
- [x] R2 — A refusal (400) or an outage (503) of the gateway changes nothing
- [x] R3 — A document that cannot be cancelled (paid) is refused before the gateway is called
- [x] R4 — A document without an active registration is cancelled without calling the gateway
- [x] R5 — The cancellation event the gateway then sends is ignored

## E — Entities
No schema change.

## A — Approach
`services/cancel_billing_document.py` runs in one transaction with the document locked: validate the transition, delete the charge, save. If saving failed after the deletion, the gateway's `PAYMENT_DELETED` event marks the registration `cancelled` and a new attempt succeeds.

## S — Structure
`services/cancel_billing_document.py`, `views/billing_document_views.py` (`cancel`), `CancelBillingDocumentButton.tsx` (the confirmation says the boleto stops being payable).
| Method | URL | Request | Response | Notes |
|---|---|---|---|---|
| POST | `/api/billing-documents/{id}/cancel/` | none | the document (`registration` null) | 400 `gateway_account.gateway.rejected`, 503 `gateway_account.gateway.unavailable` |

## O — Operations
1. Service. 2. Error mapping in the view. 3. Confirmation text.

## N — Norms
The allowed transition stays in the model; the service only orders the calls.

## S — Safeguards
The row lock is held during the gateway call (at most its 15 s timeout). Gaps, written in `known-gaps.md`: a charge created at the gateway but not yet recorded here, and an old charge whose cancellation failed on a second copy, are not deleted.

## Test plan
| Criterion | Test |
|---|---|
| R1 | `apps/billing/tests/test_cancel_billing_document.py::test_the_boleto_is_cancelled_at_the_gateway` · `::test_the_api_answers_the_cancelled_document_without_a_boleto` |
| R2 | `…::test_nothing_changes_when_the_gateway_does_not_cancel` · `::test_the_api_reports_why_it_did_not_cancel` |
| R3 | `…::test_a_paid_document_is_refused_before_the_gateway_is_called` |
| R4 | `…::test_without_a_live_boleto_the_gateway_is_not_called` |
| R5 | `…::test_the_event_our_cancellation_causes_is_ignored` |

## Definition of done
- [x] Every criterion R1… has a passing test in the Test plan
- [ ] `pytest apps -q` green; `manage.py check` and `makemigrations --check --dry-run` clean
- [ ] `python backend/docs/tools/check_docs.py` passes
- [x] N/A — no new field or endpoint
- [x] `docs/apps/billing.md` and `docs/known-gaps.md` updated
- [x] Index in `features/README.md` updated (no roadmap part)
