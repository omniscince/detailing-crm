![Detailing CRM: invoicing, PDF statements, reports and QuickBooks export](docs/header.png)

# Detailing CRM

A Django web app for running an auto-detailing / window-tinting shop: invoicing, customers and vehicles, monthly statements, and accounting exports. Built for and used daily in production by a small Ontario business; this repository is the sanitized, demo-data version.

> **Status:** portfolio showcase. All business details are configurable through environment variables, and every record in the demo database is fictional.

![Dashboard](docs/screenshots/dashboard.jpg)

## What it does

- **Invoicing**: create, edit and cancel invoices with line items, automatic `YYYY-NNNNNN` numbering, due dates, PO numbers, draft autosave, PDF download, and one-click e-mail delivery with the PDF attached.
- **Customers and vehicles**: customers with several e-mail addresses, vehicles linked by stock number and VIN, fast search by VIN or stock across the whole database.
- **Reports**: monthly report, crew (per-employee) report and customer report, each with its own remembered filters (month/year or custom date range). The monthly report exports to PDF and the invoice history to Excel.
- **Statements**: preview a customer's statement as PDF in a modal, pick recipients, send. The statement is built by the same filter function as the on-screen report, so what you see is exactly what the customer receives.
- **QuickBooks export**: CSV files in the QuickBooks Online (Canada) invoice-import layout, one file per employee for tag-based tracking, split automatically at the 100-invoice import limit and zipped.
- **Roles**: `owner` sees everything; `staff` sees their own invoices (but can look up any vehicle by VIN/stock).
- **Mobile-first UI**: staff work from phones, so lists collapse to cards and the navigation switches to a bottom bar on small screens.

## Screenshots

All screenshots use the fictional data created by `seed_demo`.

| | |
|---|---|
| ![Invoices](docs/screenshots/invoices.jpg) | ![Monthly report](docs/screenshots/reports.jpg) |
| **Invoice list** with filters and status | **Monthly report** with per-tab remembered filters |
| ![Statement](docs/screenshots/statement.jpg) | ![Mobile](docs/screenshots/mobile-invoices.jpg) |
| **Statement preview** and recipient picker | **Mobile layout** with bottom navigation |

## Tech stack

Django 5.2 · Python 3.10+ · PostgreSQL (SQLite for local use) · ReportLab (PDF) · openpyxl · Bootstrap 5 · gunicorn · nginx · Docker (database and proxy in production)

## Quick start

```bash
git clone https://github.com/omniscince/detailing-crm.git
cd detailing-crm

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # defaults work as they are
python manage.py migrate
python manage.py seed_demo         # fictional users, customers, cars, invoices
python manage.py runserver
```

Open <http://localhost:8000> and sign in as `owner@example.com` with the password printed by `seed_demo` (`demo-pass-123` by default). Staff accounts follow the pattern `alex.morgan@example.com`, `sam.taylor@example.com`, `jordan.lee@example.com`.

Run the tests:

```bash
python manage.py test
```

## Configuration

Everything environment-specific lives in `.env` (see [`.env.example`](.env.example)): secret key, database, allowed hosts, tax rate (`HST_RATE`), the business name/address/tax number printed on invoices (`COMPANY_*`), and the SMTP settings. By default e-mails are printed to the console, so nothing is sent while you explore.

## Engineering notes

- **One filter function for screen, PDF and e-mail.** `filter_invoices()` is the single source of truth for report filtering. Monthly report, PDF, statement preview and statement e-mail all call it, which removed a class of bugs where the statement differed from the screen.
- **Per-tab filter memory.** `report_period()` keeps each report tab's filters in the session independently, with a reset link per tab.
- **Money and dates.** Amounts are `Decimal`; invoice dates use the shop's local timezone (America/Toronto), not UTC, to avoid invoices landing on the wrong day.
- **Safe deployments.** The production setup runs gunicorn behind nginx with Let's Encrypt certificates, nightly database dumps via cron, and a pre-restart check script (syntax, template loading, authenticated smoke tests of the main pages).

## Project layout

```
config/     Django project settings and URL routing
users/      custom user model (e-mail login, owner/staff roles)
customers/  customers and their e-mail addresses
cars/       vehicles (make, model, year, stock number, VIN)
invoices/   invoices, items, reports, PDFs, statements, QuickBooks export
templates/  Django templates (Bootstrap 5, responsive)
static/     logos and assets
```

## Credits

- **[@omniscince](https://github.com/omniscince)**: author and maintainer; backend, data model, PDF/e-mail/QuickBooks features, deployment and operations.
- **[@MiraiMi](https://github.com/MiraiMi)**: responsive and mobile frontend (templates and styling).

## License

Copyright (c) 2026 omniscince and contributors. All rights reserved. The source is published for review as a portfolio piece; contact the author for any other use.
