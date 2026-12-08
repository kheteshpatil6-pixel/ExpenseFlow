# ExpenseFlow

**ExpenseFlow** is a modern desktop personal finance management application built with **Python**, **CustomTkinter**, **Matplotlib**, and **MySQL**. It helps users track income and expenses, set monthly category budgets with spending alerts, analyze financial trends, and export reports to CSV and PDF.

---

## Features

- **Authentication & Profile Security**
  - Split-screen Login and Registration views with validation.
  - Password hashing using `bcrypt` with per-user salted hashes.
  - Profile management (update display name) and secure password change.
- **Dashboard**
  - All-time KPI cards (Total Income, Total Expenses, Available Balance).
  - Current-month financial summary strip (Monthly Income, Expenses, Net Flow, Savings Rate).
  - Budget alert banner when any category reaches `>= 80%` or `>= 100%` of its monthly limit.
  - Interactive Matplotlib charts (Monthly Expenses & Income vs Expenses) and Recent Transactions feed.
- **Transactions Management**
  - Add, edit, and delete income/expense transactions.
  - Live search by description or category, type filter, category filter, custom date range + "This Month" preset, and sorting.
- **Budgets & Alerts**
  - Set monthly spending limits per category.
  - Live progress bars with status indicators: **On Track** (`< 80%`), **Near Limit** (`80%–99%`), and **Exceeded** (`>= 100%`).
- **Reports & Analytics**
  - Filterable by period (`All Time`, `This Year`, `Last 6 Months`, `This Month`).
  - Income vs Expense comparison, Spending Trends with period average baseline, Category-wise Donut chart, Highest Spending Categories ranking, and Monthly Breakdown table.
  - One-click **CSV Export** (UTF-8 BOM) and **PDF Report Export** (multi-page A4 report via Matplotlib `PdfPages`).
- **Categories Management**
  - Create, rename, search, and safely delete categories (deletion is protected if transactions reference the category).
- **Theming**
  - Instant Light Mode / Dark Mode switching persisted locally in `app_settings.json`.

---

## Tech Stack

- **GUI Framework:** CustomTkinter (`customtkinter`)
- **Charts & PDF Export:** Matplotlib (`matplotlib`)
- **Database:** MySQL (`mysql-connector-python`)
- **Security:** `bcrypt`
- **Icons / Imaging:** Pillow (`pillow`)
- **Testing:** Python `unittest`

---

## Project Structure

```text
ExpenseFlow/
├── main.py                     # App entry point, window shell & sidebar navigation
├── config.py                   # App metadata & MySQL config (.env + env var support)
├── requirements.txt            # Python dependencies
├── .env.example                # Sample environment variables for MySQL config
├── .gitignore                  # Git ignore rules
├── assets/
│   ├── icon.ico                # Windows application icon
│   └── icon.png                # PNG application icon
├── auth/
│   └── authentication.py       # Registration, login, bcrypt hashing, profile & password updates
├── database/
│   ├── connection.py           # MySQL connection & safe cleanup helpers
│   ├── finance_service.py      # Dashboard, transactions, budgets, reports & categories queries
│   ├── init_db.py              # Automated MySQL database & schema bootstrap script
│   └── schema.sql              # Database DDL + default categories seed
├── views/
│   ├── theme.py                # Centralized Light/Dark theme tokens & preferences
│   ├── scroll_fix.py           # Tk 9.0 <TouchpadScroll> & smooth MouseWheel support
│   ├── login.py                # Login screen
│   ├── register.py             # Registration screen
│   ├── dashboard.py            # Main financial overview dashboard
│   ├── transactions.py         # Transaction CRUD, search, filtering & sorting
│   ├── budgets.py              # Monthly category budgets & spending alerts
│   ├── reports.py              # Analytics charts, monthly summary, CSV & PDF export
│   ├── categories.py           # Category management with deletion protection
│   └── settings.py             # User profile, password security & theme settings
└── tests/
    ├── test_auth_unit.py       # Auth & profile unit tests
    ├── test_finance_service.py # Finance service & budget logic unit tests
    ├── test_reports_export.py  # CSV/PDF export & SQL schema tests
    └── test_scroll_fix.py      # Trackpad & MouseWheel scrolling tests
```

---

## Setup & Installation

### 1. Create & Activate Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure MySQL Credentials

Copy `.env.example` to `.env` and update your local MySQL credentials:

```powershell
Copy-Item .env.example .env
```

Or set the environment variables `EXPENSEFLOW_DB_HOST`, `EXPENSEFLOW_DB_USER`, `EXPENSEFLOW_DB_PASSWORD`, `EXPENSEFLOW_DB_NAME`, and `EXPENSEFLOW_DB_PORT`.

### 3. Initialize the MySQL Database

Ensure your MySQL server is running, then run the automated setup script:

```powershell
.\.venv\Scripts\python.exe database\init_db.py
```

Alternatively, execute `database/schema.sql` directly in MySQL Workbench or the MySQL CLI.

### 4. Run ExpenseFlow

```powershell
.\.venv\Scripts\python.exe main.py
```

---

## Running Tests

Run the automated unit test suite (mocked DB + real CSV/PDF export & schema checks):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
