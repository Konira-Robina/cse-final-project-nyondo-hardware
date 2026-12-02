# Nyondo Stock

Nyondo Stock is a Django-based hardware stock and sales management system for recording products, suppliers, sales, supplier credit accounts, customer deposits, notifications, and business reports.

## Features

- Role-based staff accounts:
  - Sales Attendant
  - Store Manager
  - Accounts / Admin
- Product and category management
- Low-stock tracking
- Customer shopping cart and checkout
- Wholesale, retailer, and individual customer pricing
- Printable sales receipts
- Supplier and supplier-delivery records
- Supplier credit accounts and payment tracking
- Deposit-scheme customer registration and installment payments
- Deposit progress and goods-pickup tracking
- Role-targeted notifications
- Sales, stock, credit, and deposit reports
- Django administration panel

## Technology Stack

- Python
- Django 6
- SQLite
- WhiteNoise
- Bootstrap and custom CSS

## Project Structure

```text
cse-final-project-2026-Robina/
|-- requirements.txt
|-- README.md
`-- nyondo_stock/
    |-- manage.py
    |-- db.sqlite3
    |-- requirements.txt
    |-- accounts/
    |-- deposits/
    |-- notifications/
    |-- reports/
    |-- sales/
    |-- stock/
    |-- suppliers/
    |-- static/
    |-- staticfiles/
    `-- templates/
```

## Prerequisites

- Python 3.12 or newer, as required by Django 6
- `pip`
- `venv` or another Python virtual-environment tool

## Local Installation

Clone the repository and enter the project directory:

```powershell
git clone <repository-url>
cd cse-final-project-2026-Robina
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Move into the Django project:

```powershell
cd nyondo_stock
```

Apply database migrations:

```powershell
python manage.py migrate
```

Create an administrator account:

```powershell
python manage.py createsuperuser
```

Start the development server:

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in a browser.

The administration panel is available at `http://127.0.0.1:8000/admin/`.

## Staff Roles

Staff accounts are assigned a role through `UserProfile`:

| Role | Typical access |
|---|---|
| Sales Attendant | Sales, carts, receipts, and deposit operations |
| Store Manager | Stock, categories, products, and stock/sales reports |
| Accounts / Admin | User management and full administrative/report access |

## Running Tests

Run the complete Django test suite from the `nyondo_stock` directory:

```powershell
python manage.py test
```

## Static Files

For development, Django uses the files in `nyondo_stock/static`.

When preparing static files for a production-style deployment:

```powershell
python manage.py collectstatic --noinput
```

The project includes WhiteNoise middleware for serving collected static files.

## Production Notes

- Set `SECRET_KEY` through the environment in production.
- Replace the checked-in SQLite database with a managed database if the system will serve many concurrent users.
- Configure `ALLOWED_HOSTS` for the deployed domain.
- Set `DEBUG` appropriately for the environment.
- Use HTTPS and an appropriate Django production server or hosting platform.

The included `nyondo_stock/requirements.txt` also contains Gunicorn and WhiteNoise for deployment.

## Main Routes

| Area | URL |
|---|---|
| Login / dashboard | `/accounts/login/` and `/dashboard/` |
| Stock | `/stock/` |
| Suppliers | `/suppliers/` |
| Sales | `/sales/` |
| Deposits | `/deposits/` |
| Notifications | `/notifications/` |
| Reports | `/reports/` |
| Administration | `/admin/` |

## License

No license has been specified for this project.
