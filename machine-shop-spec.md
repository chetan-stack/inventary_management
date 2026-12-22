# Machine Shop Automation: build spec

A job-shop system that follows a customer PO from intake to delivery and billing.

## 1. Roles

| Role | Access |
|---|---|
| Admin / Owner | Everything, including settings and users |
| Sales / Office | Quotes, POs, customers |
| Engineer | Drawings, BOM, routing |
| Purchase | Suppliers and supplier orders |
| Store | Stock and receipts |
| Planner | Work orders and schedule |
| Operator | Own jobs, time, scrap |
| Quality | Inspections and certificates |
| Dispatch | Shipments |
| Accounts | Invoices and payments |
| Customer | Own orders and documents only |

## 2. Process

PO intake → order review → drawings, BOM and routing → inventory check → order material if short → receive → work orders → shop floor → inspection → ship → invoice.

Shop floor stages: Material Ordered → Inventory (Ready) → Machining → Fabrication → Complete (To Deliver).

## 3. Core screens

### 3.1 Dashboard
- Cards: open POs, material lines to order, pieces in shop, pieces ready to deliver.
- PO status table: PO number, customer, due date, drawings, inventory, shop progress, delivery, status.
- Pieces by stage chart, alerts, links to Inventory Check and Material Ordering.

### 3.2 Purchase Orders
- PO table: PO number, customer, PO date, due date, drawings, total qty, inventory, shop progress, status.
- Line items: line, drawing no, rev, description, qty, material, material status, shop stage, done.
- Attachments, notes and lifecycle: PO Received, Drawings Loaded, Inventory Checked, Material Ordered, In Production, Delivered.
- Actions: New PO, Import PO (PDF), Run Inventory Check, Send to Material Ordering, Open Shop Floor, Open Delivery.

### 3.3 Parts and Drawings
- Table: drawing no, rev, description, PO, qty, material, per piece, process route.
- Drawing preview.
- BOM: item, type, description, qty per piece, unit.
- Routing: step, work center, operation, hours per piece.
- Actions: Add Drawing, Upload Drawing PDF, Create Work Orders, Run Inventory Check.

### 3.4 Inventory Check
- Columns: PO, drawing, type, item, required, on hand, on order, ETA, short, status.
- Readiness summary by PO.
- Actions: Run Check Again, Create Supplier Orders, Open Material Ordering.

### 3.5 Material Ordering
- Open orders: order no, supplier, item, qty, linked PO/drawing, order date, ETA, status.
- Suggested orders: PO, drawing, item, qty, preferred supplier, lead time.
- Receive material: supplier order no, qty received, heat/lot no, storage bin, certificate.

### 3.6 Shop Floor Tracking
- One column per stage. Each card: PO, drawing, part, qty, work center or supplier ETA, due date.
- Move pieces: PO/drawing, qty, from, to, work center, operator.
- Work center load: work center, open jobs, hours left, status.

### 3.7 Delivery and Shipping
- Table: shipment, PO, drawing, description, qty, status, carrier, ship date, ETA/delivered, documents.
- Delivery progress by PO: delivered, ready, in shop, awaiting.
- Packing slip: ship to, drawing, description, rev, qty, box.
- Upcoming dates: PO, customer, due date, days left, delivered, ready, in process, risk.

## 4. Popups

| ID | Popup | Fields | Result |
|---|---|---|---|
| A | New PO | PO no, customer, PO date, due date, partial shipments, cert required, lines (drawing, rev, qty) | PO saved as New |
| B | Import PO | File, PO no, customer, due date, lines with check result | Saved only after confirm |
| C | Add Drawing | PO no, drawing no, rev, description, qty, material, qty per piece, route | Drawing line added |
| D | Upload Drawing PDF | Drawing no, rev, file, keep history | File attached |
| E | Inventory Check Result | Status, lines, change | Summary shown |
| F | Create Supplier Order | Order no, supplier, item, qty, linked PO/drawing, order date, ETA, note | Status Ordered |
| G | Material Received | On hand, on order, status (before and after) | Stock updated, pieces released |
| H | Confirm Move | Qty, work center, from, to, before and after | Stage updated |
| I | New Shipment | Shipment no, PO, drawing, qty, carrier, ship date, packing slip, CoC | Shipment created |
| J | Packing Slip | PO no, ship date, lines | Save PDF or print |
| K | Mark Shipped | Carrier, ship date, before and after | Ready moves to In Transit |
| L | Create Work Orders | PO/drawing, due date, steps and hours | Jobs on shop floor |
| M | Create Supplier Orders | All shortage lines | Orders created together |

## 5. Rules

- Required = qty × qty per piece.
- Short = required − on hand − on order (never below 0).
- OK: on hand covers required. ON ORDER: open orders cover the gap. ORDER NOW: still short.
- No work starts without a released drawing revision and available material.
- Shipment qty cannot exceed ready qty.
- Delivered qty updates only when receipt is confirmed.
- Parts cannot ship until inspection passes.
- Every change is recorded in the audit log.

## 6. Admin screens

- Admin home: users, pending approvals, errors.
- Users and roles: name, email, role, status.
- Company settings: logo, address, currency, tax, time zone, number formats.
- Master data: customers, suppliers, parts, materials, work centers.
- Workflow settings: statuses, reason codes, approval limits, alerts.
- Templates, import/export, audit log, reports.

## 7. Other staff screens

Quotes, Order Review, Stock, Outside Processing, Schedule, Operator View, Quality, Invoices and Payments, Returns, Notifications, My Profile.

## 8. Customer portal

Login, dashboard, request a quote, accept quotes, submit PO, order tracking, drawing approvals, shipments and documents, invoices, messages and returns.

Customers must not see supplier names, costs, machine load or internal notes.

## 9. Data tables

users, roles, customers, suppliers, parts, drawings, bom_items, routing_steps, purchase_orders, po_lines, inventory, stock_movements, supplier_orders, receipts, work_orders, job_moves, inspections, shipments, invoices, audit_log.

## 10. Build order

1. Login, roles, master data, audit log.
2. PO, drawings, inventory, ordering, shop floor, inspection, shipping.
3. Customer portal, quotes, invoices, notifications.
4. PDF and email PO reading, scheduling, reports, integrations.

## 11. Open questions

- Quotes before PO, or PO only?
- Invoicing here or in accounting software?
- Is an Inspection stage needed on the shop floor board?
- Tablets or barcode scanners for operators?
- One shop or many shops (separate data per company)?
