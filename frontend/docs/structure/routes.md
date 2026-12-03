---
summary: Route table: URL → folder, the frame that wraps it, and the behaviors of each screen that code alone does not make obvious.
read-when: you need to know which file serves a URL, or how a screen behaves (redirects, URL params, empty states)
skip-if: how a frame, list, header, menu and back button work → structure/registry-layout.md; folder tree → structure/folders.md
---
# Routes

All ERP routes live under `app/(dashboard)/`. Every registry route below is in the 3-column layout (`structure/registry-layout.md`): `layout.tsx` draws the frame, `page.tsx` is the empty screen, `new/page.tsx` and `[id]/page.tsx` render only the content. A route segment that is not an id is **reserved** in `/condominiums/<segment>` (`new`, `units`, `blocks`, `cost-centers`, `persons`, `events`).

## Public

| URL | Folder | Notes |
|---|---|---|
| `/` | `(marketing)/page.tsx` | landing, the default route |
| `/features`, `/how-it-works` | `(marketing)/...` | text in `_components/content.ts` |
| `/features/[slug]` | `(marketing)/features/[slug]/` | one landing per module; slugs in `MODULE_SLUGS` (`lib/site/public-pages.ts`) |
| `/contato` | `(marketing)/contato/` | **visual only**: the form does not send and the WhatsApp card has no link yet; target of every "Agendar demonstração" (`CONTACT_HREF`) |
| `/login` | `login/` | |
| `/robots.txt`, `/sitemap.xml`, `/opengraph-image` | `app/robots.ts`, `sitemap.ts`, `opengraph-image.tsx` | outside the `proxy.ts` matcher |

Details of the public pages: `features/marketing.md`.

## Dashboard

| URL | Notes |
|---|---|
| `/dashboard` | home; login and `proxy.ts` send authenticated users here. `?focus=<card>` opens a card's focus view; each card row that opens a module carries its filter in the URL (`/reports/delinquency?condominium=`, `/finance/accounts-payable?due=`) |

## Module menu

The rail (`Rail`; `MobileMenu` on the phone) is drawn from `lib/navigation/module-menu.ts`. A menu is a module, not a folder: **the URLs did not move**, and `activeModule(pathname)` picks the module that owns the **longest** matching prefix (`/finance/statement` is Conta corrente, the rest of `/finance` is Financeiro; `/reports` stays in Condomínios). An item without `href` is shown disabled as "Em breve" and hidden on the phone. A menu with four sections is drawn in two columns (`menuColumns`).

| Module | Sections and items (URL) |
|---|---|
| Painel | direct link to `/dashboard` |
| Condomínios | **Cadastros**: Condomínios, Unidades, Sub-contas (`/condominiums/cost-centers`), Pessoas, Áreas (soon) · **Relatórios**: Ficha da unidade, Relatórios, Taxa de administração, Inadimplência, Prestação de contas (`/reports/*`) |
| Financeiro | **Contas a receber**: Inclusão de valores (`/billing/entries`), Cálculo da emissão (soon), Emissão de boletos (`/billing/runs`), Boletos emitidos (`/billing/documents`), Boleto extra (`/billing/extra`) · **Cobrança**: Inadimplência (`/reports/delinquency`), Acordos (soon) · **Contas a pagar**: Contas a pagar (`/finance/accounts-payable`), Guias fiscais (soon) · **Mais opções**: Sub-contas, Planos de cobrança (`/billing/plans`), Garantia de boletos (soon), Recibo (soon) |
| Conta corrente | **Lançamentos**: Extrato (`/finance/statement`), Lançamento manual (`/finance/entries`), Conta da imobiliária (`/finance/company-account`) · **Cadastros**: Catálogo de sub-contas (`/finance/cost-center-catalog`), Eventos (`/condominiums/events`) |

There is no Cobrança module (removed for now): its screens are in the Financeiro menu and keep the `/billing` URLs. *Emitir mês* calculates and issues in one step; the separate *Cálculo da emissão* screen does not exist yet. Each boleto is e-mailed to the payer by itself when its charge is registered (spec 035) and the delivery shows on the boleto's page; there is no screen yet that lists the month's e-mails.

## Condomínios

| URL | Frame | Notes |
|---|---|---|
| `/condominiums`, `/new`, `/[id]` | `CondominiumsFrame` (`condominiums/layout.tsx`) | files in the `(condominium)/` route group. `/condominiums` is an empty state; `/[id]` is only the condominium's own form (`dados-gerais`, `taxa-e-cobranca`); `?pending=` (dashboard *Pendências*) opens the list with the pending filter set. Picking another condominium keeps the open screen (Blocos, Unidades, Sub-contas or the data page). Section ids and URLs: `lib/condominiums/condominium-registry.ts` |
| `/condominiums/[id]/blocks`, `/units`, `/persons`, `/cost-centers` | `CondominiumsFrame` | the condominium's sub-screens (*Blocos*, *Unidades*, *Pessoas*, *Sub-contas*), each a `RegistrySubList` in the middle. *Pessoas* are the people with a current owner/tenant link to any unit (`condominium-people?condominium=`) |
| `/condominiums/[id]/cost-centers/new`, `/[id]/units/new`, `/[id]/blocks/new` | the module's frame | create inside a chosen condominium |
| `/condominiums/blocks`, `/new`, `/[id]` | `BlocksFrame` | the list **redirects** to the condominium's *Blocos* screen (or `/condominiums`); forms stay and return to it. `/blocks/new` with no condominium asks for it (`NewBlockChooseCondominium`). `/blocks/[id]/units` is the block's units as a sub-screen |
| `/condominiums/units`, `/new` | `UnitsFrame` | `?condominium=` picks the condominium; `?pending=` lists the units with that pendency across **all** condominiums and keeps the filter while you open them one by one; `?block=` keeps the list on a block. `/new` without a condominium asks for it |
| `/condominiums/[id]/units/new`, `/[unitId]` | `UnitsFrame` | the unit form: *Dados gerais*, *Proprietário*, *Inquilino*, *Cobrança*; one Salvar. On a **new** unit the owner/tenant links are collected and posted after the unit (`PendingLink`); a refused link does not undo the unit. `/[unitId]/persons` is the unit's people sub-screen |
| `/condominiums/cost-centers`, `/new`, `/[id]` | `CostCentersFrame` (in a `Suspense`) | a sub-conta is **chosen from the catalog** and only `active` changes (spec 053). `?condominium=` pre-filters; `/new` without a condominium asks for it |
| `/condominiums/persons`, `/new`, `/[id]` | `PersonsFrame` | list scope from `?condominium=` / `?unit=` (switches to `condominium-people`); `?from=` drives the back button. Persons have no module of their own in the module menu |
| `/condominiums/events`, `/new`, `/[id]` | `BillingEventsFrame` | event CRUD: code, name, active, **Receita da imobiliária**. An event used by launches is refused on delete |

## Cobrança (`/billing`, in the Financeiro menu)

`/billing` redirects to `/billing/entries`; there is no `billing/layout.tsx` and no tabs: the module menu is the way between screens. Scope lives in the URL: `?condominium=` (and `&month=` / `&reference_month=` as `2026-10-01`), through `lib/billing/*-workspace.ts`. Each frame is in a `Suspense` because it reads the URL.

| URL | Frame | Notes |
|---|---|---|
| `/billing/entries`, `/new`, `/[id]` | `BillingEntriesFrame` | **Inclusão de valores** (spec 039). Empty screen = the month's grid by unit, full width, no menu. `new` has a live preview (`POST /billing-entries/preview/`). `[id]` is read-only with **Encerrar** (repeats always) and **Excluir** (no document used it) |
| `/billing/extra`, `/new`, `/[id]` | `ExtraBillingFrame` | **Boleto extra** (spec 054). Units by rule: all / by block / specific (server search); all and by-block fetch the active units page by page. Posts `POST /billing-documents/extra/` and shows issued and skipped units in the same place. `[id]` is the document view |
| `/billing/plans`, `/new`, `/[id]` | `BillingPlansFrame` | plan with nested `items` (`useFieldArray`, move up/down); the condominium is fixed after create; **Excluir** returns to the empty screen |
| `/billing/documents`, `/[id]` | `BillingDocumentsFrame` | the condominium is a **required** scope (nothing lists until chosen), then the reference month; no **+** (a document comes from the issuance or Boleto extra); `[id]` is the summary, actions, *Boleto*, *Itens*, *Condições na emissão* |
| `/billing/runs`, `/[id]` | `BillingRunsFrame` | required condominium scope; the **+** opens **Emitir mês** filled with the list's scope; `[id]` shows counts and *Problemas*, explained by `lib/billing/billing-run-problems.ts` |

## Financeiro and Conta corrente (`/finance`)

`/finance` redirects to `/finance/accounts-payable`; there is no `finance/layout.tsx` and no tabs.

| URL | Frame | Notes |
|---|---|---|
| `/finance/accounts-payable`, `/new`, `/[id]` | `AccountsPayableFrame` | action bar: **Cancelar conta**, **Dar baixa** (dialog), **Salvar**. A paid or cancelled account opens read-only |
| `/finance/statement`, `/[id]` | `StatementFrame` | one statement per condominium; `?condominium=<id>` redirects to `/finance/statement/<id>`; each row shows its sub-conta with the code and its batch (**Lote N**, a link to `/finance/entries/<batch>`, spec 073); reversing is a dialog |
| `/finance/entries`, `/new`, `/[id]` | `EntriesFrame` | **Lançamento manual** (spec 073): the column asks for a day and a batch number (`Abrir`: the number is looked up in the month of that day, because each month numbers its batches from 1; one of that day opens the batch, one of another day of the month says which day, a new one opens `/new?date=&number=`; with the day typed the column hints the next free number of its month, from `GET /entry-batches/next-number/`, and **Usar** types it); the list is split by month (`groupBatchesByMonth`, a `RegistryListHeading` each) and every row says its balance and how many entries it has, as the API summarizes them; a batch of lines posted all or none, each with a condominium, a template (a full row, so its name shows whole), a catalog sub-conta (the Conta Normal by default), a kind and an amount, and a description on a row of its own, but no date or competence; an open batch shows its totals (`EntryBatchTotals`: entries, credits, debits and balance from the API) and is listed 10 per page, each manual entry with **Editar**, **Apagar** (confirmed) and **Estornar** (an automatic one only **Estornar**, a reversal or a reversed one none, and the row says why), and **Adicionar lançamentos** posts more lines into it at any time |
| `/finance/company-account`, `/[id]` | `CompanyAccountFrame` | **Conta da imobiliária** (spec 038): the empty screen is the balance; entries are read-only |
| `/finance/cost-center-catalog`, `/new`, `/[id]` | `CatalogFrame` | **Catálogo de sub-contas** (spec 053). **Excluir** is refused while a condominium uses it |

## Relatórios

| URL | Frame | Notes |
|---|---|---|
| `/reports`, `/reports/delinquency`, `/reports/accountability`, `/reports/administration-fee`, `/reports/unit-sheet` | `ReportsFrame` (`lib/reports/report-catalog.ts`) | 2 columns (no right menu). `/reports` is an overview; **Inadimplência** opens summarized by unit (spec 072: a line per unit with the total and the months open; an arrow opens a unit's months, which are asked from the API only then) and has a condominium, unit and month scope (`?condominium=&unit=&reference_month=`, `lib/navigation/url-scope.ts`; filtering a unit shows its months at once), a checkbox to include the months in the PDF, 10 boletos per page (`?page=`, spec 057); **Prestação de contas** is one condominium and month; **Taxa de administração** (spec 070) is one month: a row per active condominium with the contract rule, the month's base (credits or debits of the statement), the fee due and whether ISS is charged, a contract not started or missing listed and not counted; **Ficha da unidade** (spec 071) is a condominium, a unit and a period (default 12 months): data and people, the boletos with their totals and the unit's entries, opened already filled from the *Ficha da unidade* link of the unit page (`unitSheetUrl`); all have **Baixar PDF** (a blob through the `/api` proxy, saved by `lib/reports/download.ts`) |
