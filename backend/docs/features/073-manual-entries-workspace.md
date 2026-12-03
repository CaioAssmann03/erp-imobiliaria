---
summary: Spec 073 — the manual entry screen opens from a typed date and batch number (one date per batch, a number unique in its month), its lines drop the date and the competence, take typed or chosen condominium, template and sub-conta (the Conta Normal by default, created on use for the condominium), and a manual entry can be edited or deleted; each batch carries the summary of its entries.
read-when: you change the manual entry (Lançamento manual) screens, the entry batches, or how a manual ledger entry is edited or deleted
skip-if: the ledger and its rules → apps/finance.md; the catalog of entry templates → features/074-entry-template-catalog.md; reversing an automatic entry → apps/finance.md
---
# 073 — Manual entries workspace

**Status:** in-progress · **Level:** full · **Roadmap:** none · **Apps:** finance, frontend · **Frontend impact:** client regeneration, changed screens

## Open questions
None.

## Decisions
| Date | Decision | Decided by |
|---|---|---|
| 2026-11-28 | The spec is **approved** ("APROVADO"), including every decision the agent marked below; implementation order: this spec (backend, then frontend), then 075, then 074 | the user |
| 2026-11-26 | Before the entry part opens, the left column asks for a typed **date** (in place of the condominium select) and, below it, the typed **batch number**; with both, the entry screen opens | the user |
| 2026-11-26 | A batch has **one date** and its **number is unique in its month** (see 2026-12-02): a number cannot repeat inside the month and a batch cannot have several days; a day can have several batches, each with its own number | the user |
| 2026-11-26 | The number of the batch is new in **every** batch (bank, cash and extra cash), unique in the company and the month (2026-12-02); the origin stays (Banco by default) and the *número do caixa* stays only for the cash origins; the batches that exist get numbers in order, month by month | the user |
| 2026-11-26 | Condominium, template and sub-conta are typed (their number) or chosen, and the field shows the whole name. There is no automatic sub-conta: it starts as **0 - Normal** and changes by typing another number | the user |
| 2026-11-26 | The description is **optional**: the template already says what the entry is | the user |
| 2026-11-26 | No competence on a line: the date defines it | the user |
| 2026-11-26 | A batch takes entries of **several condominiums, as many times as wanted**: no limit of one entry per batch | the user |
| 2026-11-26 | An entry can be **edited** or **deleted**. Only the **manual** ones (those made on this screen); the automatic ones (a paid account payable, a paid boleto) keep only the reversal | the user |
| 2026-11-26 | **Deleting** marks the entry as deleted: it leaves the screens, the reports and the balance, but the row stays, with its registry number, who deleted it and when | the user |
| 2026-11-26 | The templates become one **catalog of the administradora** with a unique number (spec 074). This spec does not wait for it: until it lands the template is chosen by name from the condominium's templates, whatever their sub-conta | the user (the catalog); agent, confirmed by the user on 2026-11-28 (the order) |
| 2026-11-27 | The sub-contas are the **administradora's standard model**: the **Conta Normal** is the same in every condominium and always there, and nothing has to be "activated" for a condominium. A manual entry names the sub-conta by its number; if the condominium does not have it yet, the system creates it when the entry is posted, and the statement shows the sub-conta with the value | the user |
| 2026-11-26 | The date of a manual entry is its **batch's date** and its competence is the first day of that month; the server sets both (the form does not send them) | agent, confirmed by the user on 2026-11-28 |
| 2026-11-26 | A blank description stores the **name of the template**, so every statement and report still shows a text | agent, confirmed by the user on 2026-11-28 |
| 2026-11-28 | The Conta Normal is number **0** ("CONTA NORMAL 00"), as in the system today; it is the same in every condominium, created with every new condominium and, by a data migration, for the existing ones | the user |
| 2026-12-01 | The Conta Normal is **the active catalog item numbered 0 of the company**; the system gives it to a condominium only when the company has defined it (it never invents the item). A new condominium gets it through a hook that `finance` registers in `condominiums` (`creation_hooks`, as the person modules do), because `condominiums` must not import `finance`; the data migration gives it to the live condominiums that do not have it | agent, to be confirmed |
| 2026-11-27 | The "Nova sub-conta" button of the condominium page stays (optional); billing plans and the other screens that list a condominium's sub-contas keep reading the ones that exist, which now include those created by use | agent, confirmed by the user on 2026-11-28 |
| 2026-11-26 | The batch is **created with its first entries**, as today (no empty batch is left by a number that was only typed); a typed number that exists in the month of the typed date opens that batch, and when the batch is of another day it says "O lote N é do dia …" | agent, confirmed by the user on 2026-11-28 |
| 2026-11-26 | The list of batches stays under the two fields, narrowed by the typed date (and by the origin filter); the condominium scope leaves the screen (the API filter stays) | agent, confirmed by the user on 2026-11-28 |
| 2026-11-26 | Editing changes the **kind, amount, template, sub-conta and description**; not the condominium, the batch or the date (to move an entry: delete it and post it again) | agent, confirmed by the user on 2026-11-28 |
| 2026-11-26 | An entry that has a reversal, that is a reversal, or is already deleted cannot be edited or deleted (the reversal pair would stop matching) | agent, confirmed by the user on 2026-11-28 |
| 2026-12-01 | The audit log records every **change and deletion** of a manual entry, not its **creation**: the ledger is the table that grows most and the row already says who created it and when (`created_by`, `created_at`, `registry`) | agent, to be confirmed |
| 2026-11-28 | `number` is **optional** on `POST /api/entry-batches/`: left out, the batch takes the next free number (the one after the highest of the company in the month of the batch's date, under a lock on the company row), which is how the batches of the automatic postings (a paid account payable, a paid boleto) are numbered; so the screen of today keeps working until the new one lands. The new screen always sends the typed number | agent, to be confirmed |
| 2026-12-02 | The batch number **restarts every month**: lote 1 of 01/12/2026 and lote 1 of 01/11/2026 are two batches, and the same number in another month never interferes. The number is unique in the **company and the month of the batch's date** (not in the whole company), several batches may share a day (each with its own number), and the screen looks a typed number up in the month of the typed date | the user |
| 2026-12-03 | After the screens were driven in a browser, the user approved a round of improvements: every batch shows the **count and totals** of its entries (the list groups the batches by month, the batch page shows the totals), typing the day hints the **next number** of its month, the sub-conta is **always shown with its code**, the Extrato names the **batch** of a manual entry with a link to it, and the template names are fully visible in the lines. The API gives the numbers (a summary per batch, the next number, the batch number on an entry); the screens never add entries up | the user |

## R — Requirements
The staff post entries in batches the way the administradora already works: a day, a batch number, and then as many entries as the batch holds, of any condominium, which they can still correct.
- [x] R1 — The left column of *Lançamento manual* has a **date** field and, below it, a **batch number** field instead of the condominium select; the list of batches follows the typed date; the entry screen opens only with both
- [x] R2 — `EntryBatch.number`: a positive integer, **unique in the company and the month of the batch's date** (each month numbers from 1), never changes (the next free one of the month when left out); the existing batches get 1, 2, 3… per company and month by date and creation; `GET /api/entry-batches/?number=&month=`; a repeated number in the month is a coded 400
- [x] R3 — A batch's `batch_date` never changes; typing the number of a batch of that month that has another date does not open a form for the typed date and says which day the batch belongs to; a manual entry's `entry_date` is its batch's date (rule in the model)
- [x] R4 — A number that does not exist in the month of the typed date opens the entry form for a new batch with that date and number (origin Banco by default, the *número do caixa* only for the cash origins); the batch is created together with its first entries
- [x] R5 — A line of the form has condominium, template, sub-conta, kind, amount and description only. The server sets `entry_date` (the batch's) and `competence_month` (the first day of its month) for a manual entry; a blank description becomes the template's name
- [x] R6 — Condominium, template and sub-conta accept the number typed or the name chosen, with the **full name visible**; the sub-conta field lists the **catalog** of the administradora (spec 053), starts as the **Conta Normal** and does **not** follow the template; typing another number picks that catalog sub-conta
- [x] R7 — A batch takes entries at any time, of any condominiums and in any quantity: the batch page has **Adicionar lançamentos** (the existing `POST /api/entry-batches/{id}/entries/`)
- [x] R8 — A manual entry can be **edited** (`PATCH /api/current-account-entries/{id}/`: kind, amount, template, sub-conta, description); the account's balance moves by the difference in the same transaction
- [x] R9 — A manual entry can be **deleted** (`DELETE /api/current-account-entries/{id}/`): it is marked as deleted, leaves the balance, the statement and the reports, and keeps its registry number
- [x] R10 — Only a manual entry that is not deleted, has no reversal and is not a reversal can be edited or deleted; anything else is a coded 400 and the reversal is the way
- [x] R11 — Every edit and every deletion is in the audit log with the actor: `CurrentAccountEntry` leaves `AUDIT_EXEMPT` and is audited
- [x] R12 — The batch page lists the entries with **Editar**, **Apagar** (confirmed) and **Estornar** (as today), and says what it is when a button is missing (an automatic entry, a reversed one)
- [x] R13 — The line carries the **catalog sub-conta** (`catalog_item`); posting finds or creates the condominium's own sub-conta for it (idempotent, one per condominium and item), so a sub-conta needs no activation and the statement shows it with the posted value; an inactive item or another company's is refused
- [x] R14 — Every condominium has the **Conta Normal** (the company's catalog item numbered 0, when it has defined it): created with the condominium (`create_condominium` runs the hook `finance` registers) and, for the ones that exist, by a data migration
- [x] R15 — Every batch carries the **summary of its entries that are not deleted**: `entries_count`, `credit_total`, `debit_total` and `balance` (credits minus debits), in the list, the detail and the answer to a create; the `?condominium=` filter does not change it (it covers the whole batch)
- [x] R16 — `GET /api/entry-batches/next-number/?batch_date=`: the number a batch of that day's month gets when its number is left out (one after the highest of the company in the month, 1 in an empty month) — the same rule as the creation
- [x] R17 — A ledger entry says the **number of its batch** (`batch_number`), so a statement row can name the batch
- [x] R18 — The screens use the summary: the list **groups the batches by month** and shows the count and the balance on each row, the batch page shows the credits, the debits and the balance, typing the day shows the **next free number** as a hint, and the line shows the **template name in full** and keeps the description on a row of its own
- [x] R19 — The **sub-conta is always shown with its code** ("0000 · Normal") in the entry form, the lists, the statement and the billing inclusion; the **Extrato names the batch** of a manual entry ("Lote N") with a link to its page

## E — Entities
| Entity | Change | Fields / rules |
|---|---|---|
| `finance.EntryBatch` | `number` | `PositiveIntegerField` (blank: `save()` takes the next free number of the month), validator ≥ 1; `UniqueConstraint(company, year and month of batch_date, number)` (an expression index, `entry_batch_unique_number_per_month`, coded message); rule `EntryBatchRules`: `number` and `batch_date` cannot change once saved |
| `finance.CurrentAccountEntry` | soft delete | `SoftDeleteMixin` (`deleted_at`): `objects` hides the deleted ones, `all_objects` shows them; `delete()` stays refused (a deletion goes through `delete_entry`); `save()` of a saved entry stays refused except through `update_entry` |
| `finance.CurrentAccountEntryRules` | rules | a manual entry's `entry_date` equals its batch's `batch_date`; new `EntryChangeRules`: only `origin=manual`, no `reversal_of`, no `reversal`, not deleted (coded errors) |
| `finance.CostCenter` | created on use | `ensure_cost_center(condominium, catalog_item)`: finds the condominium's sub-conta of that item or creates it (unique `(condominium, catalog_item)` already exists); `ensure_conta_normal` runs after `create_condominium` (a registered hook); a data migration adds it to the existing condominiums |
| `core.audit` | exemption removed | `finance.CurrentAccountEntry` is registered in `finance/audit.py` and leaves `AUDIT_EXEMPT`; its creation is written inside `without_audit_log()` (only changes and deletions are logged) |

## A — Approach
- **The number is the key of a batch inside its month** and the date is a property that cannot change: the screen looks the number up in the month of the typed date (`?number=&month=`), compares the days and either opens the batch or the form for a new one. No endpoint is needed for "open or create".
- **Rules in the models**; the services only orchestrate the transaction and the balance. `update_entry(entry, changes, user)` locks the account row (as `post_entry` does), runs the rules and `full_clean()`, saves, and adds the signed difference to `CurrentAccount.balance`; `delete_entry(entry, user)` marks the entry as deleted and subtracts its signed amount. Both leave `CurrentAccount.recalculated_balance()` equal to the cached balance.
- **Deleted, not erased**, like the registries (spec 062): the row keeps its links, its registry number is never reused, and nobody has to explain a gap in the sequence. Every default query (statement, reports, balances, dashboard) already reads `objects`, so they ignore deleted entries without change; the few that use a raw table or `all_objects` are listed in the Test plan.
- **The sub-conta is the catalog's**: the line names a catalog item and the server turns it into the condominium's sub-conta (`ensure_cost_center`), creating it the first time. The ledger, the statement and the reports keep grouping by the condominium's sub-conta row, so nothing else changes; "activating" becomes a side effect of use.
- **The sub-conta is independent of the template**: the ledger already allows any template of the condominium with any sub-conta of the condominium (`CurrentAccountEntryRules` checks the condominium of each, not that they match). Only the screen tied them; it stops doing so.
- **Server fills what the form does not send**: date, competence and the text of an empty description; automatic postings (payment of a payable, boleto) keep sending their own values.
- **The summary is the API's** (R15): the screens never add entries up. `EntryBatchQuerySet.with_entry_summary()` uses correlated subqueries because the `?condominium=` filter already joins the entries (a join aggregate would count them again and again) and reads `CurrentAccountEntry.objects`, so a deleted entry is left out. The next-number hint (R16) calls the rule the creation uses (`EntryBatch.next_number_in`), so the typed day and the saved batch agree.
- Rejected: erasing the row (the registry sequence would have holes and the audit would be the only trace); editing the automatic entries (they are tied to a payable or a boleto); creating the batch as soon as the number is typed (abandoned forms would leave empty batches).

## S — Structure
Backend (`apps/finance/`):
- `models/entry_batch.py`, `models/rules/entry_batch.py`: `number`, the immutability rule; `errors/entry_batch.py` new codes; `core/infrastructure/dates.py`: `month_range`, shared by the next number and the `?month=` filter
- `models/current_account_entry.py`, `models/rules/current_account_entry.py` (+ `models/rules/entry_change.py`), `models/querysets/`: soft delete, rules; `errors/current_account_entry.py` new codes
- `services/update_entry.py`, `services/delete_entry.py`, `services/ensure_cost_center.py`: new; `services/post_entry.py` and `update_entry.py`: turn the entry's `catalog_item` into the condominium's sub-conta; `condominiums/creation_hooks.py` and `services/create_condominium.py`: run the hooks that other apps register; `finance/apps.py` registers `ensure_conta_normal`
- `serializers/current_account_entry_serializers.py`: `BatchEntryLineSerializer` without `entry_date`/`competence_month`, optional `description`; an update serializer for the editable fields
- `views/current_account_entry_views.py`: `PATCH` and `DELETE` (the docstring "never changed or deleted" is rewritten); `views/entry_batch_views.py`, `filters.py`: `?number=` and `?month=`
- `audit.py`: register the entry; `core/infrastructure/audit.py`: drop the exemption
- `migrations/`: `number` (schema, numbering by data migration, constraint), `deleted_at`, and the data migration that gives every condominium its Conta Normal
- `models/querysets/entry_batch.py` (`with_entry_summary`), `serializers/entry_batch_serializers.py` (the summary fields, the next-number serializers), `views/entry_batch_views.py` (the `next-number` action), `serializers/current_account_entry_serializers.py` (`batch_number`): the summary, the next number and the batch number (R15–R17)

Frontend (`app/(dashboard)/finance/entries/`, `lib/finance/entry-batch-workspace.ts`, `lib/schemas/entry-batch.ts`): the list column with the date and the number, the opening logic (pure, tested), the new form lines, the batch page with *Adicionar lançamentos*, the edit dialog and the delete confirmation; the client is regenerated.

| Method | URL | Request | Response | Notes |
|---|---|---|---|---|
| GET | `/api/entry-batches/` | `?number=`, `?month=` (any day of the month), `?batch_date=`, `?origin=`, `?condominium=` | page of batches | `number` and the summary (`entries_count`, `credit_total`, `debit_total`, `balance`) in each row |
| GET | `/api/entry-batches/next-number/` | `?batch_date=` (required) | `{number}` | the number a batch of that month gets when it is created without one; invalid or missing date → 400 |
| POST | `/api/entry-batches/` | `batch_date`, `number?`, `origin`, `cash_number?` | the batch, with its summary | `number` repeated in the month of `batch_date` → 400; left out, the next free one of the month |
| POST | `/api/entry-batches/{id}/entries/` | `lines: [{current_account, entry_template, catalog_item, kind, amount, description?}]` | the entries | all or none; date and competence from the batch |
| PATCH | `/api/current-account-entries/{id}/` | any of `kind, amount, entry_template, catalog_item, description` | the entry | manual only; balance adjusted |
| DELETE | `/api/current-account-entries/{id}/` | — | 204 | marks as deleted; manual only |
| GET | `/api/current-account-entries/` | (as today) | page of entries | `batch_number` in each row |

## O — Operations
1. `EntryBatch.number`: schema migration (nullable), data migration numbering each company's batches month by month by `(batch_date, created_at)`, constraint migration (required, unique per company and month).
2. `CurrentAccountEntry.deleted_at` and the managers; the audit registration and the exemption removal.
3. The rules (`EntryBatchRules`, the date rule, `EntryChangeRules`) and the coded errors; `ensure_cost_center` and the Conta Normal (service and data migration).
4. `update_entry` and `delete_entry`; the PATCH and DELETE actions; the batch entries serializer without date and competence.
5. Filters `?number=` and `?month=`; tests; docs (`apps/finance.md`, `architecture/api.md` if the contract rules change); regenerate the client.
6. Frontend: the column, the opening logic, the form lines, the batch page, edit and delete; tests; docs.
7. The summary of a batch, `GET /api/entry-batches/next-number/` and `batch_number` on the entry (R15–R17: backend, tests, docs, client), then the screens that use them (R18, R19).

## N — Norms
Rules in the models, services orchestrate (`conventions/practices.md` §2, §3b); names in English; user text in Portuguese; filters and search on the server (`?query=` for the condominium and sub-conta fields, never a client filter); one concern per PR (backend, then frontend).

## S — Safeguards
- **Sub-conta on use:** `ensure_cost_center` runs inside the posting transaction and relies on the unique `(condominium, catalog_item)` constraint, so two simultaneous postings create one sub-conta; the catalog item must belong to the condominium's company and be active.
- **Company scoping:** the new endpoints use the existing company-scoped viewset; another company's entry or batch is a 404; the number is unique per company and month, not global.
- **Integrity:** one transaction per change, the account row locked, the balance moved by the exact difference; `recalculated_balance()` still equals the cached balance after any sequence of post, edit, delete and reverse (a test). Two users typing the same new number: the second submit gets the model rule's coded 400, and the unique constraint closes the race of a few milliseconds between the check and the insert.
- **Closed months:** closings do not exist yet (phase 6). When they do, editing and deleting an entry of a closed month must be refused; recorded in `known-gaps.md`.
- **Audit:** who changed or deleted what, and when, is in the audit log; the deleted row stays in the table.
- **Compatibility:** `number` may be left out when a batch is created (it takes the next free one of the month), so the screen of today and the automatic postings keep working; `entry_date` and `competence_month` become optional on the batch entries endpoint and are ignored for a manual entry; the automatic postings do not change.
- **Performance:** the constraint is an index on `(company, year, month, number)` (`EXTRACT` of a `date` is immutable, so it can be indexed); the opening check is one `?number=&month=` query; the summary is three correlated subqueries per row of a page of batches (the page size bounds it) over the index of `CurrentAccountEntry.batch`.

## Test plan
| Criterion | Test |
|---|---|
| R1 | `frontend/tests/entry-batch-workspace.test.mjs` (the opening decision from a typed date and number); the column was driven in a browser |
| R2 | `apps/finance/tests/test_entry_batch_number.py` (unique in the month and free in another month, year or company; the next number of the month; never changes; the migration numbers each month from 1; `?number=` and `?month=`) |
| R3 | `apps/finance/tests/test_entry_batch_number.py::test_the_date_of_a_batch_never_changes` and `test_current_account_entry.py::test_a_new_manual_entry_has_the_date_of_its_batch`; the message of another day: frontend test |
| R4 | `frontend/tests/entry-batch-workspace.test.mjs`; the form was driven in a browser |
| R5 | `apps/finance/tests/test_batch_entries_api.py::test_the_server_sets_the_date_the_competence_and_the_description` |
| R6 | none automated: the line fields driven in a browser (typing the number or the name of the condominium, the whole name visible, the Conta Normal chosen by default, another catalog number picked by typing it); the template is chosen by name until spec 074 (a written gap) |
| R7 | `apps/finance/tests/test_batch_entries_api.py::test_a_batch_takes_more_entries_later_from_other_condominiums`; the page driven in a browser |
| R8 | `apps/finance/tests/test_update_entry.py` (balance difference, fields, company scoping) |
| R9 | `apps/finance/tests/test_delete_entry.py` (leaves balance, statement and reports; the registry number stays; `recalculated_balance` matches) |
| R10 | `apps/finance/tests/test_update_entry.py` (`test_an_automatic_entry_is_refused`, `test_a_reversal_is_refused`, `test_a_reversed_entry_is_refused`, `test_a_deleted_entry_is_refused`) and `test_delete_entry.py` (the same refusals through the API) |
| R11 | `apps/finance/tests/test_update_entry.py::test_the_change_is_in_the_audit_log_with_the_actor` and `test_delete_entry.py::test_the_deletion_is_in_the_audit_log_with_the_actor`; `apps/core/tests/infrastructure/test_audit_trail.py` |
| R12 | `frontend/tests/entry-actions.test.mjs` (which buttons each kind of entry has and the sentence that explains the missing ones); the batch page driven in a browser (add, edit, delete) |
| R13 | `apps/finance/tests/test_ensure_cost_center.py` (created once, found the second time, inactive and other-company items refused) and `test_batch_entries_api.py::test_a_manual_entry_creates_the_condominium_sub_conta_of_the_catalog_item` |
| R14 | `apps/finance/tests/test_conta_normal.py` (a new condominium has it when the company defined it; none otherwise) and `test_conta_normal_migration.py` (the migration gives it to the live condominiums that lack it) |
| R15 | `apps/finance/tests/test_entry_batch_summary.py` (an empty batch; deleted entries left out; a negative balance; the `?condominium=` filter does not multiply or narrow it; a new batch and the detail carry it) |
| R16 | `apps/finance/tests/test_entry_batch_summary.py` (an empty month, the highest plus one, another month and company, an invalid date, the hint equals the number a batch gets) |
| R17 | `apps/finance/tests/test_entry_batch_summary.py::test_an_entry_says_the_number_of_its_batch` |
| R18 | `frontend/tests/entry-batch-workspace.test.mjs` (the months of the list, the size of a batch in words, the next-number hint); the list by month with count and balance, the hint and **Usar**, the totals of a batch and the line layout (the template and the description on full rows) driven in a browser |
| R19 | `frontend/tests/cost-center-label.test.mjs` (the label of a sub-conta in a field and inside a dot-separated line); the statement rows with the sub-conta code and the **Lote N** link, the entry form and edit dialog, and the billing inclusion driven in a browser. The balances by sub-conta of the statement and the reports (the unit sheet, the billing document) still show the name only: their API answers carry no code (a written gap) |

Layers: model/constraint, rules, services (balance), API (permissions, company scoping, errors), migrations (numbering), frontend pure helpers.

## Definition of done
- [ ] Every criterion R1… has a passing test in the Test plan, or a written gap
- [ ] `pytest apps -q` green; `manage.py check` and `makemigrations --check --dry-run` clean; `mypy apps config` clean
- [ ] `python backend/docs/tools/check_docs.py` passes
- [ ] Frontend client regenerated and callers fixed (`pnpm generate:api`); `tsc`, `eslint`, `pnpm test`, `pnpm build` clean
- [ ] `docs/apps/finance.md` updated (the entry is no longer immutable: the rules above); `known-gaps.md`: the closed-month note
- [ ] The screens were driven in a browser (the column, the form, the batch page, edit and delete); what was not checked is written down
