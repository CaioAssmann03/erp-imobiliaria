---
summary: Spec 078 — a payment with the early-payment discount, or late with fine and interest, is posted in proportion to the document's items instead of waiting for staff.
read-when: you change how a received payment that differs from the document's amount is posted, or investigate an amount_mismatch
skip-if: the webhook, events and the unprocessed queue → features/032-payment-webhook.md; the terms sent to the gateway → features/031-gateway-charge-registration.md; discount lines → features/055-discounts-negative-values.md
---
# 078 — Posting a payment with discount or late charges

**Status:** in-progress · **Level:** full · **Roadmap:** none · **Apps:** billing, finance · **Frontend impact:** none

## Open questions
None.

## Decisions
| Date | Decision | Decided by |
|---|---|---|
| 2026-12-03 | A payment with the early-payment discount is posted: each sub-conta receives what really came in, the discount divided in proportion; the registration fee never gets it; the deadline is checked by the gateway | the user |
| 2026-12-03 | A late payment with fine and interest is posted: the excess is divided among the items in proportion, and the fee's part goes to the administradora's ledger | the user |
| 2026-12-03 | An excess counts as fine and interest only when paid **after** the boleto's due date on a document that charges one of them; the excess has no ceiling | agent, to be confirmed |
| 2026-12-03 | The discount goes to the gateway as a **fixed amount** computed by us, also when there is no fee: the sandbox rounded 5 % of 33.30 to 1.66 where we get 1.67 | agent, to be confirmed |
| 2026-12-03 | Parts are rounded half-up to the cent and the leftover goes to the largest item; a discount line (spec 055) is scaled like the others and keeps its sign | agent, to be confirmed |

## R — Requirements
The sandbox showed that a boleto paid with its discount (114.00 of 120.00) was never marked paid.
- [x] R1 — The document's amount less the discount (the amount sent to the gateway) posts, the discount taken from the condominium's items in proportion; the fee is posted whole
- [x] R2 — More than the amount, after the boleto's due date, on a document with fine or interest, posts with the excess added to every item in proportion; the fee's part credits the administradora
- [x] R3 — The posted entries add up to the paid value, to the cent; the document is `paid` with that value
- [x] R4 — Any other value (including an excess on or before the due date) posts nothing: `amount_mismatch`

## E — Entities
No schema change. `BillingDocument` gains `early_payment_discount`, `charges_late_payment` and `amounts_received`; the ledger factories take the received amount.

## A — Approach
The model explains a paid value and answers what each item received; `process_gateway_event` refuses what it cannot explain and `post_billing_document_payment` posts it. The same discount method gives the fixed discount sent to the gateway. Rejected: crediting the full items and posting the discount as a debit (the user preferred the net credit).

## S — Structure
`apps/billing/models/billing_document.py`, `services/process_gateway_event.py`, `services/post_billing_document_payment.py`, `infrastructure/gateway/charges.py`, `apps/finance/models/current_account_entry.py`, `company_entry.py`. No endpoint changes.

## O — Operations
1. Model. 2. Ledger factories. 3. Services. Events already `unprocessed` are reprocessed by hand (Admin, *Reprocess*).

## N — Norms
The rule lives in the model; the services hold none (`conventions/practices.md` §2).

## S — Safeguards
One transaction and the unique entry per item, as in spec 032. A boleto registered before this change carries a percentage discount: if the gateway rounded it differently, its payment stays in the queue. An item left with nothing posts no entry. Late payments are not validated against the sandbox: it cannot simulate one without a boleto already overdue.

## Test plan
| Criterion | Test |
|---|---|
| R1 | `apps/billing/tests/test_payment_with_discount_or_late_charges.py::test_the_discount_is_taken_from_each_item_in_proportion` · `::test_the_registration_fee_never_gets_the_discount` · `::test_a_discount_line_keeps_its_sign_and_shrinks_with_the_rest` |
| R2 | `…::test_late_charges_are_added_to_each_item_in_proportion` · `::test_the_fee_share_of_the_late_charges_goes_to_the_administradora` |
| R3 | `…::test_the_leftover_cent_goes_to_the_largest_item` · `apps/billing/tests/test_registration_fee.py::test_the_discount_is_sent_rounded_by_us` |
| R4 | `…::test_a_value_that_cannot_be_explained_stays_with_staff` |

## Definition of done
- [x] Every criterion R1… has a passing test in the Test plan
- [x] `pytest apps -q` green; `manage.py check` and `makemigrations --check --dry-run` clean
- [x] `python backend/docs/tools/check_docs.py` passes
- [x] N/A — no API change
- [x] `docs/apps/billing.md` updated
- [x] Index in `features/README.md` updated (no roadmap part)
