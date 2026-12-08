"""Tests for CSV/PDF report exports and database schema SQL parsing."""

import csv
import os
import tempfile
import unittest

from database.init_db import _split_sql_statements, SCHEMA_PATH
from views.reports import ReportsFrame


SAMPLE_REPORT = {
    "summary": {
        "total_income": 60000.0,
        "total_expenses": 24500.0,
        "net_savings": 35500.0,
        "savings_rate": 59.1666,
        "avg_monthly_income": 30000.0,
        "avg_monthly_expense": 12250.0,
        "active_months": 2,
        "tx_count": 4,
        "income_count": 2,
        "expense_count": 2,
        "top_category": {"category": "Food", "total": 14500.0, "share_pct": 59.18},
    },
    "monthly_breakdown": [
        {"month": "Nov 2026", "income": 28000.0, "expense": 11000.0, "net": 17000.0, "tx_count": 2},
        {"month": "Dec 2026", "income": 32000.0, "expense": 13500.0, "net": 18500.0, "tx_count": 2},
    ],
    "category_expenses": [
        {"category": "Food", "total": 14500.0, "tx_count": 1, "share_pct": 59.18},
        {"category": "Bills", "total": 10000.0, "tx_count": 1, "share_pct": 40.82},
    ],
    "export_rows": [
        {
            "transaction_date": "2026-12-08",
            "transaction_type": "Expense",
            "category": "Food",
            "amount": 14500.0,
            "description": "Monthly groceries",
        },
        {
            "transaction_date": "2026-12-01",
            "transaction_type": "Income",
            "category": "Salary",
            "amount": 32000.0,
            "description": "December salary",
        },
    ],
}


class TestExportsAndSchema(unittest.TestCase):
    def test_write_csv_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "report.csv")
            ReportsFrame.write_csv_file(csv_path, SAMPLE_REPORT)
            self.assertTrue(os.path.exists(csv_path))

            with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))

            self.assertEqual(rows[0], ["Date", "Type", "Category", "Amount (INR)", "Description"])
            self.assertEqual(rows[1][2], "Food")
            self.assertIn(["Net Savings (INR)", "35500.00"], rows)

    def test_write_pdf_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = os.path.join(tmp, "report.pdf")
            ReportsFrame.write_pdf_file(
                pdf_path,
                SAMPLE_REPORT,
                period="This Year",
                user_name="Test User",
            )
            self.assertTrue(os.path.exists(pdf_path))
            with open(pdf_path, "rb") as f:
                header = f.read(5)
            self.assertEqual(header, b"%PDF-")
            self.assertGreater(os.path.getsize(pdf_path), 5000)

    def test_schema_sql_contains_all_tables(self):
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            statements = _split_sql_statements(f.read())
        joined = "\n".join(statements).upper()
        self.assertIn("CREATE DATABASE IF NOT EXISTS EXPENSEFLOW_DB", joined)
        self.assertIn("CREATE TABLE IF NOT EXISTS USERS", joined)
        self.assertIn("CREATE TABLE IF NOT EXISTS CATEGORIES", joined)
        self.assertIn("CREATE TABLE IF NOT EXISTS TRANSACTIONS", joined)
        self.assertIn("CREATE TABLE IF NOT EXISTS BUDGETS", joined)


if __name__ == "__main__":
    unittest.main()
