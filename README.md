# Retail Sales Analytics

A small sales-reporting web app. Staff record sales and look up products and customers. The owner also gets a dashboard (KPI cards, monthly revenue chart, top products), revenue reports and an Excel export. The back end is Flask with MySQL (SQLAlchemy models, Alembic migrations); the front end is plain HTML, CSS and JavaScript with `fetch()` and Chart.js, served by Flask.

## Features
- Login with email and password (bcrypt) and a JWT. Two roles: **owner** and **staff**.
- Dashboard (owner only): revenue, orders, units, average order value, monthly revenue chart, top products. It has the same text, date and category filters as the Sales page, and uses the same filter code, so the KPIs, charts, sales list and Excel export always agree.
- Sales: text, date-range and category filters, paged table with a total count, add-sale form, **Download Excel** (owner only) with a Total row.
- Products and customers: everyone can view; only owners add or delete.

| Action | Owner | Staff | Not logged in |
|---|---|---|---|
| Login, health check | yes | yes | yes |
| View sales, products, customers, categories | yes | yes | 401 |
| Record a sale | yes | yes | 401 |
| Dashboard, reports, charts, Excel export | yes | **403** | 401 |
| Add or delete products, customers; delete sale rows | yes | **403** | 401 |

## Architecture
```
static/ (HTML + CSS + JS, fetch + Chart.js)
   -> routes    backend/routes     HTTP only: read the request, call a service, return JSON
   -> services  backend/services   rules and SQL; raise domain errors (backend/errors.py)
   -> models    backend/models.py  SQLAlchemy tables in MySQL
```
- `backend/error_handlers.py` is the one place that turns domain errors into 400, 401, 403, 404, 409 and 422.
- `backend/guards.py` checks the JWT and the role before a route runs (401 not logged in, 403 wrong role).
- `backend/config.py` reads every environment variable once.
- Tables are created only by Alembic (`alembic/versions`), never by hand.
- Every file and design decision is explained in `docs/EXPLAIN.md`; interview prep is in `docs/INTERVIEW_QA.md`.

## Setup (Windows, Git Bash, Docker Desktop)
Run in Git Bash from the project folder.

```bash
# 1. Virtual environment and packages
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements-dev.txt

# 2. Settings: copy the template, then set JWT_SECRET to a long random value
cp .env.example .env

# 3. Start MySQL in Docker (Docker Desktop must be running)
docker compose up -d

# 4. Create the tables, then load the sample data (this also creates the two demo logins below)
alembic upgrade head
flask --app backend.app seed

# Optional: real accounts instead of (or as well as) the demo ones
flask --app backend.app create-user you@example.com "a-long-password" --role owner

# 5. Run the app and open http://127.0.0.1:5000
flask --app backend.app run
```

If your `.env` already has the old `DB_HOST`/`DB_USER`/... lines, they are ignored; only the variables in `.env.example` are used.

### Port 3307 (not 3306)
A MySQL on your PC probably uses 3306, so the container is published on **host port 3307** (`"3307:3306"` in `docker-compose.yml`). `DATABASE_URL` therefore ends with `127.0.0.1:3307/retail_sales`. Your own MySQL is not touched. SQL shell:
```bash
docker exec -it retail-sales-db mysql -uretail_app -pretail_pass retail_sales
```
Stop with `docker compose down` (data is kept in a volume; `docker compose down -v` deletes it).

## Running the tests
```bash
docker compose up -d     # tests need the MySQL container
pytest                   # about one minute
python tools/check_rules.py   # file length, function length, one comment above each function
```
The tests use a separate database, `retail_sales_test`, built by the same Alembic migration and re-seeded before every test, so your real data is never touched. `tests/conftest.py` refuses to run on a database whose name does not end in `_test`.

`tests/test_filter_consistency.py` proves that for the same filters the KPIs, all three charts, the sales list and the Excel Total row give the same totals.

The seeded end-to-end check is `tests/test_e2e_seeded.py`: 37 orders, 201 units, revenue 159188.00, 15 customers, 15 products, 5 categories, 69 sale rows, 6 rows for "karan", 9 for Stationery.

## Using the app (checklist)
After `flask --app backend.app seed` you can log in with these **demo accounts** (no command line needed in the browser):

| Role | Email | Password |
|---|---|---|
| Owner | `owner@demo.com` | `owner123` |
| Staff | `staff@demo.com` | `staff123` |

They are for trying the app only. Do not run `seed` on a real server: it also replaces the customers, products and sales with the sample data.

1. Open http://127.0.0.1:5000 and log in as the **owner**. You land on the Dashboard.
2. Dashboard: KPI cards show 37 orders, 201 units and Rs. 159,188.00 (with the sample data); the line chart has 10 months; the bar chart lists the top 5 products. Type `karan`, tick **Stationery** or pick dates, press Apply: the KPIs and both charts change to those sales only (the Sales page shows the same rows).
3. Sales: type `karan` and press Apply (6 rows). Tick **Stationery** (9 rows). Set From/To dates. Change "per page" and use Previous/Next; the footer shows the total.
4. Click **Download Excel**: the file has the filtered rows and a Total row.
5. Record a sale (customer, product, quantity, discount %). It appears at the top of the list and the dashboard numbers change.
6. Products / Customers: add one; try adding the same product name or customer email again (you get a "already exists" message).
7. Log out and log in as **staff**: there is no Dashboard link and no Excel button, no Delete buttons and no add forms; opening `/dashboard.html` sends you to Sales; the API answers 403 to reports.
8. Without logging in, any page except Login sends you back to Login.

## API summary
Public: `GET /api/health`, `POST /api/auth/login`. Logged in: `GET /api/auth/me`, `GET/POST /api/sales` (`q`, `date_from`, `date_to`, `category=A,B`, `page`, `page_size`), `GET /api/products`, `/api/customers`, `/api/categories`. Owner only: `DELETE /api/sales/<id>`, `POST/DELETE /api/products`, `POST/DELETE /api/customers`, `GET /api/stats`, `/api/charts/monthly-revenue`, `/api/charts/category-sales`, `/api/charts/top-products?limit=5` and `/api/export/excel`. All of these take the same `q`, `date_from`, `date_to` and `category` filters as `GET /api/sales`.

`GET /api/sales` returns `{items, total, page, page_size, pages}`. Errors are `{"error": ..., "message": ...}` with 400 (malformed), 401, 403, 404, 409 (duplicate email / product name, or deleting something that has sales) or 422 (a field rule is broken).

## Other files
`database/sample_data.sql` is the seed data, and `database/analysis.sql` and `admin_demo.sql` are analysis scripts. `data/` holds the CSV and the Excel builder. `docs/old/` keeps the earlier report, viva questions, Excel guide and report generator; they describe the previous single-page version.
