# Machine Shop Automation

A multi-tenant job-shop management system: quote → PO intake → drawings/BOM/routing → inventory
check → material ordering → shop floor → quality inspection → shipping → invoicing, plus a
customer portal. Built to match `Machine Shop UI prototype.html` and
`machine-shop-spec.md` / `Machine Shop Automation Product and Screen Plan.docx`.

**Status: feature-complete** against the approved roadmap (13 milestones). See [Deferred /
out of scope](#deferred--out-of-scope) for what's intentionally not built yet.

## Stack

- Backend: Django 5 + Django REST Framework + SimpleJWT, SQLite. `backend/`
- Frontend: Angular (standalone components), plain CSS. `frontend/`

## Prerequisites

- Python 3.12+, Node 24+ / npm 11+, Angular CLI (`npm i -g @angular/cli` if `ng` isn't found)

## Run it

Backend (http://localhost:8000):
```
cd backend
source venv/Scripts/activate   # venv\Scripts\activate.bat on cmd.exe
python manage.py migrate
python manage.py seed_demo      # optional: seeds a demo company, master data, a sample PO, etc.
python manage.py runserver
```
Django admin (every field editable, no code needed): http://127.0.0.1:8000/admin/

Frontend (http://localhost:4200):
```
cd frontend
npm install
ng serve
```

## Log in

Run `python manage.py seed_demo` first, then log in at `/login` with any of these (all under
one demo company, `password123` except `admin`):

| Username | Password | Role | What they can do |
|---|---|---|---|
| `admin` | `admin123` | Admin | Everything |
| `test_sales` | `password123` | Sales | Quotes, POs, customers |
| `test_engineer` | `password123` | Engineer | Parts, drawings/BOM/routing on POs |
| `test_purchase` | `password123` | Purchase | Suppliers, supplier orders |
| `test_store` | `password123` | Store | Inventory, receiving |
| `test_planner` | `password123` | Planner | Work orders, scheduling |
| `test_operator` | `password123` | Operator | Shop-floor job moves |
| `test_quality` | `password123` | Quality | Inspections, returns |
| `test_dispatch` | `password123` | Dispatch | Shipments |
| `test_accounts` | `password123` | Accounts | Invoices, payments |
| `test_customer` | `password123` | Customer | **Portal only** — own orders/quotes/shipments/invoices/messages |

Every role except Admin and Customer can still *read* everything (reference data needed across
the UI) but can only *write* to the area listed above — see [Roles & permissions](#roles--permissions).

## Features, by module

### Core: master data & audit
Customers, Suppliers, Materials, Parts, Work Centers — plain CRUD via the Angular UI or
`/admin/`. Every change (create/update/delete) is recorded in the audit log
(`Audit Log` isn't in the nav yet, but every row is visible via `/admin/` or `GET /api/audit-log/`).

### Quotes
Sales creates a quote for a customer (part description, qty, price). A customer can **Accept**
or **Reject** their own pending quote from the portal. Sales/Admin can **Convert to PO** —
creates a real Purchase Order (no lines yet) linked back to the quote.

### Purchase Orders
PO header (customer, dates, status, partial-shipments/cert-required flags) plus line items
(drawing no/rev/description/qty). **Import PO (PDF)**: upload a PDF, the system does a
best-effort extraction of a PO number and due date from the text and pre-fills the New PO form
for you to review before saving — it never saves anything on its own.

### Drawings / BOM / Routing
Each PO line carries a Bill of Materials (raw material / purchased component / outside-process
items with qty-per-piece) and a Routing (ordered steps, each at a work center, with hours per
piece). Also: **Order Review** notes — a running checklist/log per PO (e.g. "Drawing revision:
OK", "Price and due date: Pending") that Sales/Engineer can add to.

### Inventory Check
A live, computed report (not a form) showing, for every BOM item across every PO: **Required**
(qty × qty-per-piece) vs **On Hand** vs **On Order** vs **Short**, with a status of `OK`,
`ON ORDER`, or `ORDER NOW` — exactly the spec's rule: *required − on hand − on order, never
below zero*. Grouped by PO with a per-PO readiness summary.

### Inventory & Material Ordering
Store maintains on-hand stock levels directly (`Inventory` page). Purchase creates Supplier
Orders against a supplier for a specific stock item; Store **Records a Receipt** against an
order (qty, heat/lot no, storage bin, certificate) — this bumps the stock level and flips the
order to In Transit/Received automatically. The Inventory Check report's "On Order" column is
driven live by open supplier orders.

### Shop Floor / Work Orders
Planner creates Work Orders from a PO line and assigns a work center/date/priority. The
**Shop Floor** board shows every work order's pieces across the 5 stages (Material Ordered →
Inventory Ready → Machining → Fabrication → Complete), computed from a move history — Operator
or Planner **Records a Move** (qty, from stage, to stage, work center, operator), and the board
updates live. **Work Center Load** shows open-job counts and remaining hours per work center.
**Outside Processing** tracks jobs sent to an external vendor (a Supplier) and their return.

### Quality / Inspections
Quality logs First Article / In-Process / Final inspections per work order with a measured
value and result (Pending/Passed/Rework/Scrap). **A work order can't ship until it has a
passed Final inspection covering its full quantity** — enforced server-side, not just a UI hint.

### Delivery & Shipping
Dispatch creates a Shipment against a work order. Two rules are enforced on creation: the work
order must have passed final inspection, and the shipment quantity can't exceed what's
currently sitting at the "Complete" stage minus whatever's already been shipped. **Delivery
Progress** shows, per PO, how many pieces are delivered/ready/in-shop/awaiting.

### Invoices & Payments
Accounts creates an Invoice against a Shipment (the customer is derived automatically from the
shipment's PO, never trusted from the request). **Record a Payment** — once cumulative payments
meet the invoice amount, it flips to Paid. The UI shows "Overdue" for anything still Pending
past its due date (computed on the fly, not a stored state).

### Returns
Quality or Sales logs a customer return/complaint against a PO (qty, problem, status).

### Notifications
An in-app notification feed. Currently wired for one event: a customer portal message creates a
notification for every Sales user at that company — a pattern easy to extend to more events
later, not a full event bus yet.

### Company Settings
Admin can edit the shop's own address, tax rate, currency, timezone, and PO-number prefix.

### Scheduling Suggestions
A simple read-only helper: for any Work Order with no work center assigned yet, suggests the
least-busy eligible work center (based on its routing steps) and "start today" — a heuristic,
not a real finite-capacity scheduler.

### Customer Portal
A `customer`-role login sees an entirely separate, much shorter nav: **My Dashboard** (open
orders / pending quotes / unpaid invoices at a glance), **My Orders** (with **+ Submit PO** —
creates a PO header for staff to review and add drawings/BOM to), **My Quotes** (with
**+ Request a Quote** and Accept/Reject on quotes already priced), **My Shipments**,
**My Invoices**, and **Messages** (two-way with Sales). Customers never see supplier names,
internal notes, costs, or other customers' data — every portal endpoint is scoped to exactly
one `Customer` record.

### Multi-tenancy & permissions
Every shop's data (`Company`) is fully isolated from every other shop's — enforced on every API
call, not just hidden in the UI. See the role table above for what each role can write; reads
are open to all internal staff roles except `customer` (who only sees their own portal data).

## Deferred / out of scope

These were explicitly scoped out rather than built shallow:
- **Templates, Import/Export, Reports, a configurable workflow/approval-limits engine** — each
  is its own substantial subsystem, not included.
- **Email-inbox PO monitoring and EDI/accounting-software integrations** — need a real external
  account or vendor choice that doesn't exist yet.
- **Packing-slip PDF generation** and the dashboard's "upcoming dates / risk" column.
- Per-lot stock tracking (`Inventory.on_hand` is a simple aggregate; `Receipt` records heat/lot
  at receiving time for audit, but there's no full movement ledger).

## Test

```
cd backend && python manage.py test
cd frontend && ng build && ng test --watch=false
```

## API

JWT auth: `POST /api/token/`, `POST /api/token/refresh/`. Everything else requires
`Authorization: Bearer <token>`.

Internal (role-scoped, company-isolated): `/api/customers/`, `/api/suppliers/`, `/api/materials/`,
`/api/parts/`, `/api/work-centers/`, `/api/purchase-orders/` (+ nested lines/BOM/routing,
`/review-notes/`), `/api/inventory/`, `/api/inventory-check/`, `/api/supplier-orders/`
(+ `/receipts/`), `/api/work-orders/` (+ `/moves/`), `/api/shop-floor/`,
`/api/outside-process-jobs/`, `/api/inspections/`, `/api/shipments/`, `/api/delivery-progress/`,
`/api/quotes/` (+ `/convert/`), `/api/invoices/` (+ `/payments/`), `/api/returns/`,
`/api/notifications/` (+ `/mark-read/`), `/api/company-settings/`, `/api/po-import/parse/`,
`/api/schedule-suggestions/`, `/api/messages/`, `/api/me/`, read-only `/api/audit-log/`.

Customer portal (scoped to one `Customer` record): `/api/portal/orders/`, `/api/portal/quotes/`
(+ `/accept/`, `/reject/`), `/api/portal/shipments/`, `/api/portal/invoices/`,
`/api/portal/messages/`.

## Managing data

Two ways to add/edit data: the Django admin (`/admin/`, every field editable, no code needed) or
the Angular UI pages, which call the same API and enforce the same role/tenant rules.
