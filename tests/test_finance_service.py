"""Unit tests for ExpenseFlow database finance service layer."""

import unittest
from unittest.mock import MagicMock, patch

from database.finance_service import (
    format_currency,
    get_dashboard_data,
    get_transactions,
    create_transaction,
    update_transaction,
    delete_transaction_by_id,
    get_reports_data,
    create_category,
    update_category,
    delete_category_by_id,
    get_budgets_with_spending,
    upsert_budget,
    delete_budget_by_id,
)


def _make_conn(fetchone_side_effect=None, fetchall_side_effect=None, rowcount=1, lastrowid=10):
    conn = MagicMock()
    conn.is_connected.return_value = True
    cursor = MagicMock()
    cursor.rowcount = rowcount
    cursor.lastrowid = lastrowid
    if fetchone_side_effect is not None:
        cursor.fetchone.side_effect = list(fetchone_side_effect)
    if fetchall_side_effect is not None:
        cursor.fetchall.side_effect = list(fetchall_side_effect)
    conn.cursor.return_value = cursor
    return conn, cursor


class TestFinanceService(unittest.TestCase):
    def test_format_currency(self):
        self.assertEqual(format_currency(1250.5), "₹1,250.50")
        self.assertEqual(format_currency(-400), "-₹400.00")
        self.assertEqual(format_currency(None), "₹0.00")

    @patch("database.finance_service.get_connection", return_value=None)
    def test_get_dashboard_data_db_error(self, _mock_conn):
        ok, msg = get_dashboard_data(1)
        self.assertFalse(ok)
        self.assertIn("database connection failed", msg.lower())

    @patch("database.finance_service.close_connection")
    @patch("database.finance_service.get_connection")
    def test_get_dashboard_data_aggregates_metrics_and_budget_alerts(self, mock_get_conn, _mock_close):
        conn, _cursor = _make_conn(
            fetchone_side_effect=[
                {"total_income": 50000, "total_expenses": 18000, "total_count": 12},
                {"month_income": 25000, "month_expenses": 9000, "month_count": 5},
            ],
            fetchall_side_effect=[
                [{"month": "Dec 2026", "income": 25000, "expense": 9000}],
                [{"id": 1, "transaction_date": "2026-12-08", "category": "Food", "description": "Lunch", "transaction_type": "Expense", "amount": 350}],
                [
                    {"id": 1, "category": "Food", "monthly_limit": 5000, "spent": 5500},
                    {"id": 2, "category": "Travel", "monthly_limit": 4000, "spent": 3400},
                    {"id": 3, "category": "Bills", "monthly_limit": 3000, "spent": 1000},
                ],
            ],
        )
        mock_get_conn.return_value = conn

        ok, data = get_dashboard_data(1)
        self.assertTrue(ok)
        self.assertEqual(data["summary"]["balance"], 32000.0)
        self.assertEqual(len(data["budget_alerts"]), 2)
        self.assertEqual(data["budget_alerts"][0]["status"], "exceeded")
        self.assertEqual(data["budget_alerts"][1]["status"], "warning")

    @patch("database.finance_service.close_connection")
    @patch("database.finance_service.get_connection")
    def test_transactions_crud_and_filters(self, mock_get_conn, _mock_close):
        conn, cursor = _make_conn(fetchall_side_effect=[[{"id": 9, "amount": 250}]], lastrowid=99)
        mock_get_conn.return_value = conn

        ok, rows = get_transactions(
            1,
            search="coffee",
            tx_type="Expense",
            category_id=3,
            date_from="2026-12-01",
            date_to="2026-12-31",
            sort_by="amount_desc",
        )
        self.assertTrue(ok)
        self.assertEqual(len(rows), 1)
        sql, params = cursor.execute.call_args[0]
        self.assertIn("ORDER BY t.amount DESC", sql)
        self.assertIn("%coffee%", params)

        ok, msg = create_transaction(1, 2, "Invalid", 100, "bad", "2026-12-08")
        self.assertFalse(ok)
        self.assertIn("invalid transaction type", msg.lower())

        ok, new_id = create_transaction(1, 2, "Expense", 150.0, "Snacks", "2026-12-08")
        self.assertTrue(ok)
        self.assertEqual(new_id, 99)

        conn2, _c2 = _make_conn(rowcount=0)
        mock_get_conn.return_value = conn2
        ok, msg = update_transaction(1, 55, 2, "Expense", 200.0, "Edit", "2026-12-08")
        self.assertFalse(ok)
        self.assertIn("not found", msg.lower())

        ok, msg = delete_transaction_by_id(1, 55)
        self.assertFalse(ok)
        self.assertIn("not found", msg.lower())

    @patch("database.finance_service.close_connection")
    @patch("database.finance_service.get_connection")
    def test_reports_data_calculations(self, mock_get_conn, _mock_close):
        conn, _cursor = _make_conn(
            fetchone_side_effect=[
                {"total_income": 10000, "total_expenses": 4000, "income_count": 2, "expense_count": 3, "tx_count": 5}
            ],
            fetchall_side_effect=[
                [
                    {"month_label": "Nov 2026", "income": 5000, "expense": 1500, "tx_count": 2},
                    {"month_label": "Dec 2026", "income": 5000, "expense": 2500, "tx_count": 3},
                ],
                [
                    {"category": "Food", "total": 3000, "tx_count": 2},
                    {"category": "Travel", "total": 1000, "tx_count": 1},
                ],
                [
                    {"transaction_date": "2026-12-05", "transaction_type": "Expense", "category": "Food", "amount": 3000, "description": "Groceries"}
                ],
            ],
        )
        mock_get_conn.return_value = conn

        ok, report = get_reports_data(1, period="This Year")
        self.assertTrue(ok)
        self.assertEqual(report["summary"]["net_savings"], 6000.0)
        self.assertAlmostEqual(report["summary"]["savings_rate"], 60.0)
        self.assertEqual(report["summary"]["top_category"]["category"], "Food")
        self.assertAlmostEqual(report["category_expenses"][0]["share_pct"], 75.0)

    @patch("database.finance_service.close_connection")
    @patch("database.finance_service.get_connection")
    def test_categories_crud_and_delete_protection(self, mock_get_conn, _mock_close):
        conn, _c = _make_conn(fetchone_side_effect=[None], lastrowid=15)
        mock_get_conn.return_value = conn
        ok, created = create_category("  Subscriptions ")
        self.assertTrue(ok)
        self.assertEqual(created["name"], "Subscriptions")

        conn_dup, _c_dup = _make_conn(fetchone_side_effect=[(2,)])
        mock_get_conn.return_value = conn_dup
        ok, msg = update_category(15, "Food")
        self.assertFalse(ok)
        self.assertIn("already exists", msg.lower())

        conn_in_use, _c_use = _make_conn(fetchone_side_effect=[(4,)])
        mock_get_conn.return_value = conn_in_use
        ok, msg = delete_category_by_id(15)
        self.assertFalse(ok)
        self.assertIn("currently used", msg.lower())

    @patch("database.finance_service.close_connection")
    @patch("database.finance_service.get_connection")
    def test_budgets_service_statuses_and_validation(self, mock_get_conn, _mock_close):
        ok, msg = upsert_budget(1, 2, -50)
        self.assertFalse(ok)
        ok, msg = upsert_budget(1, 2, float("nan"))
        self.assertFalse(ok)

        conn, _cursor = _make_conn(
            fetchall_side_effect=[
                [
                    {"id": 1, "category_id": 1, "category": "Food", "monthly_limit": 5000, "spent": 5200},
                    {"id": 2, "category_id": 2, "category": "Travel", "monthly_limit": 2000, "spent": 1700},
                    {"id": 3, "category_id": 3, "category": "Bills", "monthly_limit": 3000, "spent": 1000},
                ]
            ]
        )
        mock_get_conn.return_value = conn

        ok, payload = get_budgets_with_spending(1, year=2026, month=12)
        self.assertTrue(ok)
        self.assertEqual(payload["summary"]["exceeded_count"], 1)
        self.assertEqual(payload["summary"]["warning_count"], 1)
        self.assertEqual(payload["items"][0]["status"], "exceeded")
        self.assertEqual(payload["items"][1]["status"], "warning")
        self.assertEqual(payload["items"][2]["status"], "healthy")

        conn_del, _c_del = _make_conn(rowcount=1)
        mock_get_conn.return_value = conn_del
        ok, msg = delete_budget_by_id(1, 1)
        self.assertTrue(ok)
        self.assertIn("removed", msg.lower())


if __name__ == "__main__":
    unittest.main()
