# Deploying on Render with TiDB Cloud Starter

## 1. TiDB (database)
Create a TiDB Cloud Starter cluster, then create the database once (SQL Editor): `CREATE DATABASE retail_sales;`.

Connection URL (one line, no quotes). Put it in your local `.env` as `TIDB_DATABASE_URL`, and on Render as `DATABASE_URL`:

```
mysql+pymysql://<USERNAME>:<URL_ENCODED_PASSWORD>@<HOST>:4000/retail_sales?ssl_ca=/etc/ssl/certs/ca-certificates.crt
```

- `<USERNAME>` looks like `abc123.root`; `<HOST>` looks like `gateway01.<region>.prod.aws.tidbcloud.com`.
- **URL-encode the password** (`@` -> `%40`, `/` -> `%2F`, `:` -> `%3A`, `#` -> `%23`, `%` -> `%25`, space -> `%20`). To encode it without showing it on screen:
  `python -c "import urllib.parse,getpass;print(urllib.parse.quote(getpass.getpass('Password: '),safe=''))"`
- TLS: the certificate **and** host name are always verified. `ssl_ca` points at the system CA bundle on Render. That path does not exist on Windows, so the app uses the Windows certificate store instead; the same URL works in both places. `ssl_verify_cert=false` is refused.
- A URL without `ssl_ca` (the local Docker MySQL) connects exactly as before.

## 2. Render (web service, free)
| Setting | Value |
|---|---|
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `python -m alembic upgrade head && gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 60 "backend.app:create_app()"` |
| Health check path | `/api/health` |

Environment variables:

| Name | Value |
|---|---|
| `DATABASE_URL` | the TiDB URL above (with `ssl_ca=...`) |
| `JWT_SECRET` | a long random value, 32+ characters (`python -c "import secrets;print(secrets.token_urlsafe(48))"`) |
| `PYTHON_VERSION` | `3.13.7` (the version the app was tested with) |
| `FLASK_DEBUG` | `0` (the default) |

Optional: `JWT_EXPIRE_MINUTES` (default 60), `BCRYPT_ROUNDS` (default 12).

The migrations run on every start; `alembic upgrade head` does nothing when the database is already up to date.

## 3. Demo data (once, from your laptop)
Render's free plan has no shell, so run these on your laptop against TiDB (Git Bash, project folder):

```bash
export DATABASE_URL="$(grep '^TIDB_DATABASE_URL=' .env | cut -d= -f2-)"   # real environment variables win over .env
python -m alembic upgrade head
python -m flask --app backend.app seed-demo
```

`seed-demo` creates `owner@demo.com / owner123` and `staff@demo.com / staff123` plus the sample sales, **only on an empty database**. If any table already has rows it stops, says which, and changes nothing. (The older `flask seed` command replaces the sales data; do not run it against a real database.)
The demo passwords are weak on purpose; delete those users, or do not seed, for a real site.

## TiDB compatibility notes
- The migration and the queries use no triggers, stored procedures or user-defined functions. The only MySQL-specific function in the app is `DATE_FORMAT(sale_date, '%Y-%m')`, which TiDB supports.
- The tables are created with `utf8mb4` + `utf8mb4_unicode_ci` explicitly. TiDB's default collation is case-sensitive `utf8mb4_bin` and cannot be changed on an indexed column later, so without this the search box would become case-sensitive.
- `database/admin_demo.sql` and `database/analysis.sql` are study scripts (views, GRANTs); the app never runs them.
