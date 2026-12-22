# Machine Shop Automation

Job-shop management system: PO intake → drawings/BOM → inventory → shop floor → shipping → billing. See `machine-shop-spec.md` for the full product spec.

**Status: Phase 1 only** (per spec §10 build order) — login, roles, master data (customers, suppliers, materials, parts, work centers), audit log. PO/drawings/shop-floor/shipping/customer-portal are later phases, not built yet.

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
python manage.py createsuperuser
python manage.py runserver
```
Django admin (add/edit any record directly): http://127.0.0.1:8000/admin/

Frontend (http://localhost:4200):
```
cd frontend
npm install
ng serve
```
Log in at `/login` with the superuser you created above.

## Test

```
cd backend && python manage.py test
cd frontend && ng build && ng test --watch=false
```

## API

JWT auth (`POST /api/token/`, `POST /api/token/refresh/`), `GET /api/me/`, full CRUD at `/api/customers/`, `/api/suppliers/`, `/api/materials/`, `/api/parts/`, `/api/work-centers/`, read-only `/api/audit-log/`. All except `/api/token/*` require `Authorization: Bearer <token>`.

## Managing data

Two ways to add/edit master data: the Django admin (`/admin/`, every field editable, no code needed) or the Angular UI pages (Customers/Suppliers/Materials/Parts/Work Centers), which call the same API.
