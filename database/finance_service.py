"""Database query and service layer for ExpenseFlow financial data."""

import math
from datetime import datetime
from database.connection import get_connection, close_connection


SORT_CLAUSES = {
    "date_desc": "t.transaction_date DESC, t.id DESC",
    "date_asc": "t.transaction_date ASC, t.id ASC",
    "amount_desc": "t.amount DESC, t.transaction_date DESC, t.id DESC",
    "amount_asc": "t.amount ASC, t.transaction_date DESC, t.id DESC",
}


def format_currency(amount):
    """Format a numeric value as Indian Rupee currency with clean sign handling."""
    value = float(amount or 0)
    if value < 0:
        return f"-₹{abs(value):,.2f}"
    return f"₹{value:,.2f}"


def get_dashboard_data(user_id):
    """Fetch all dashboard metrics, monthly series, and recent transactions for a user.

    Returns (True, data_dict) on success, or (False, error_message) on failure.
    """
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed. Please check MySQL."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        # 1. All-time Income & Expense totals
        cursor.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS total_expenses,
                COUNT(*) AS total_count
            FROM transactions
            WHERE user_id = %s
            """,
            (user_id,),
        )
        totals_row = cursor.fetchone() or {}
        total_income = float(totals_row.get("total_income") or 0)
        total_expenses = float(totals_row.get("total_expenses") or 0)
        balance = total_income - total_expenses

        # 2. Current Month Financial Summary
        cursor.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS month_income,
                COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS month_expenses,
                COUNT(*) AS month_count
            FROM transactions
            WHERE user_id = %s
              AND YEAR(transaction_date) = YEAR(CURDATE())
              AND MONTH(transaction_date) = MONTH(CURDATE())
            """,
            (user_id,),
        )
        month_row = cursor.fetchone() or {}
        month_income = float(month_row.get("month_income") or 0)
        month_expenses = float(month_row.get("month_expenses") or 0)
        month_net = month_income - month_expenses
        month_count = int(month_row.get("month_count") or 0)

        # 3. Monthly Income vs Expense series (recent 6 active months, chronological)
        cursor.execute(
            """
            SELECT
                month_label AS month,
                income,
                expense
            FROM (
                SELECT
                    YEAR(transaction_date) AS yr,
                    MONTH(transaction_date) AS mo,
                    DATE_FORMAT(transaction_date, '%b %Y') AS month_label,
                    COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS income,
                    COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS expense
                FROM transactions
                WHERE user_id = %s
                GROUP BY
                    YEAR(transaction_date),
                    MONTH(transaction_date),
                    DATE_FORMAT(transaction_date, '%b %Y')
                ORDER BY yr DESC, mo DESC
                LIMIT 6
            ) AS recent_months
            ORDER BY yr ASC, mo ASC
            """,
            (user_id,),
        )
        monthly_series = [
            {
                "month": row["month"],
                "income": float(row["income"] or 0),
                "expense": float(row["expense"] or 0),
            }
            for row in cursor.fetchall()
        ]

        # 4. Recent 6 Transactions
        cursor.execute(
            """
            SELECT
                t.id,
                t.transaction_date,
                COALESCE(c.name, 'Uncategorized') AS category,
                t.description,
                t.transaction_type,
                t.amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = %s
            ORDER BY t.transaction_date DESC, t.id DESC
            LIMIT 6
            """,
            (user_id,),
        )
        recent_transactions = cursor.fetchall()

        # 5. Current Month Budget Alerts (categories >= 80% of monthly limit)
        budget_alerts = []
        try:
            _ensure_budgets_table(cursor)
            cursor.execute(
                """
                SELECT
                    b.id,
                    c.name AS category,
                    b.monthly_limit,
                    COALESCE(SUM(CASE
                        WHEN t.transaction_type = 'Expense'
                         AND YEAR(t.transaction_date) = YEAR(CURDATE())
                         AND MONTH(t.transaction_date) = MONTH(CURDATE())
                        THEN t.amount ELSE 0 END), 0) AS spent
                FROM budgets b
                INNER JOIN categories c ON b.category_id = c.id
                LEFT JOIN transactions t
                    ON t.category_id = b.category_id AND t.user_id = b.user_id
                WHERE b.user_id = %s
                GROUP BY b.id, c.name, b.monthly_limit
                ORDER BY (spent / NULLIF(b.monthly_limit, 0)) DESC
                """,
                (user_id,),
            )
            for row in cursor.fetchall():
                limit_val = float(row["monthly_limit"] or 0)
                spent_val = float(row["spent"] or 0)
                pct = (spent_val / limit_val * 100.0) if limit_val > 0 else 0.0
                if pct >= 80.0:
                    budget_alerts.append(
                        {
                            "category": row["category"],
                            "monthly_limit": limit_val,
                            "spent": spent_val,
                            "usage_pct": pct,
                            "status": "exceeded" if pct >= 100.0 else "warning",
                        }
                    )
        except Exception:
            budget_alerts = []

        return True, {
            "summary": {
                "total_income": total_income,
                "total_expenses": total_expenses,
                "balance": balance,
                "total_count": int(totals_row.get("total_count") or 0),
            },
            "monthly_summary": {
                "month_label": datetime.now().strftime("%B %Y"),
                "month_income": month_income,
                "month_expenses": month_expenses,
                "month_net": month_net,
                "month_count": month_count,
            },
            "monthly_series": monthly_series,
            "recent_transactions": recent_transactions,
            "budget_alerts": budget_alerts,
        }

    except Exception as e:
        print("Dashboard Service Error:", e)
        return False, "Failed to load dashboard data from MySQL."

    finally:
        close_connection(connection, cursor)


def get_categories():
    """Return all categories ordered by name: (True, list_of_dicts) or (False, error)."""
    connection = get_connection()
    if connection is None:
        return False, "Unable to connect to MySQL."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, name FROM categories ORDER BY name ASC")
        return True, cursor.fetchall()
    except Exception as e:
        print("Category Fetch Error:", e)
        return False, "Unable to load categories."
    finally:
        close_connection(connection, cursor)


def get_transactions(
    user_id,
    search="",
    tx_type="All",
    category_id=None,
    date_from=None,
    date_to=None,
    sort_by="date_desc",
):
    """Fetch filtered and sorted transactions for a single user."""
    connection = get_connection()
    if connection is None:
        return False, "Unable to load transactions. Check MySQL connection."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        conditions = ["t.user_id = %s"]
        params = [user_id]

        if tx_type in ("Income", "Expense"):
            conditions.append("t.transaction_type = %s")
            params.append(tx_type)

        if category_id is not None:
            conditions.append("t.category_id = %s")
            params.append(category_id)

        if date_from:
            conditions.append("t.transaction_date >= %s")
            params.append(date_from)

        if date_to:
            conditions.append("t.transaction_date <= %s")
            params.append(date_to)

        clean_search = (search or "").strip()
        if clean_search:
            like_term = f"%{clean_search}%"
            conditions.append("(COALESCE(t.description, '') LIKE %s OR COALESCE(c.name, 'Uncategorized') LIKE %s)")
            params.extend([like_term, like_term])

        where_sql = " AND ".join(conditions)
        order_sql = SORT_CLAUSES.get(sort_by, SORT_CLAUSES["date_desc"])

        query = f"""
            SELECT
                t.id,
                t.category_id,
                t.transaction_type,
                t.amount,
                t.description,
                t.transaction_date,
                COALESCE(c.name, 'Uncategorized') AS category
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE {where_sql}
            ORDER BY {order_sql}
        """

        cursor.execute(query, tuple(params))
        return True, cursor.fetchall()

    except Exception as e:
        print("Transaction Query Error:", e)
        return False, "Error loading transaction history."
    finally:
        close_connection(connection, cursor)


def create_transaction(user_id, category_id, tx_type, amount, description, tx_date):
    """Insert a new transaction for the logged-in user."""
    if tx_type not in ("Income", "Expense"):
        return False, "Invalid transaction type."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO transactions
                (user_id, category_id, transaction_type, amount, description, transaction_date)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (user_id, category_id, tx_type, amount, description, tx_date),
        )
        connection.commit()
        return True, cursor.lastrowid
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Create Transaction Error:", e)
        return False, "Unable to save transaction."
    finally:
        close_connection(connection, cursor)


def update_transaction(user_id, tx_id, category_id, tx_type, amount, description, tx_date):
    """Update an existing transaction owned by the logged-in user."""
    if tx_type not in ("Income", "Expense"):
        return False, "Invalid transaction type."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE transactions
            SET category_id = %s,
                transaction_type = %s,
                amount = %s,
                description = %s,
                transaction_date = %s
            WHERE id = %s AND user_id = %s
            """,
            (category_id, tx_type, amount, description, tx_date, tx_id, user_id),
        )
        connection.commit()
        if cursor.rowcount == 0:
            return False, "Transaction not found or permission denied."
        return True, "Transaction updated successfully!"
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Update Transaction Error:", e)
        return False, "Unable to update transaction."
    finally:
        close_connection(connection, cursor)


def delete_transaction_by_id(user_id, tx_id):
    """Delete a transaction owned by the logged-in user."""
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM transactions WHERE id = %s AND user_id = %s",
            (tx_id, user_id),
        )
        connection.commit()
        if cursor.rowcount == 0:
            return False, "Transaction not found or permission denied."
        return True, "Transaction deleted successfully!"
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Delete Transaction Error:", e)
        return False, "Unable to delete transaction."
    finally:
        close_connection(connection, cursor)


def _period_date_condition(period):
    """Return a safe SQL date filter clause for fixed period presets."""
    if period == "This Month":
        return "AND YEAR(t.transaction_date) = YEAR(CURDATE()) AND MONTH(t.transaction_date) = MONTH(CURDATE())"
    if period == "Last 6 Months":
        return "AND t.transaction_date >= DATE_SUB(DATE_FORMAT(CURDATE(), '%Y-%m-01'), INTERVAL 5 MONTH)"
    if period == "This Year":
        return "AND YEAR(t.transaction_date) = YEAR(CURDATE())"
    return ""


def get_reports_data(user_id, period="All Time"):
    """Fetch aggregated financial reports, category breakdowns, trends, and export rows."""
    connection = get_connection()
    if connection is None:
        return False, "Unable to connect to MySQL."

    date_clause = _period_date_condition(period)
    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        # 1. Summary Totals
        cursor.execute(
            f"""
            SELECT
                COALESCE(SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN t.transaction_type = 'Expense' THEN t.amount ELSE 0 END), 0) AS total_expenses,
                SUM(CASE WHEN t.transaction_type = 'Income' THEN 1 ELSE 0 END) AS income_count,
                SUM(CASE WHEN t.transaction_type = 'Expense' THEN 1 ELSE 0 END) AS expense_count,
                COUNT(*) AS tx_count
            FROM transactions t
            WHERE t.user_id = %s {date_clause}
            """,
            (user_id,),
        )
        sum_row = cursor.fetchone() or {}
        total_income = float(sum_row.get("total_income") or 0)
        total_expenses = float(sum_row.get("total_expenses") or 0)
        net_savings = total_income - total_expenses
        savings_rate = (net_savings / total_income * 100.0) if total_income > 0 else 0.0

        # 2. Monthly Income & Expense Report
        cursor.execute(
            f"""
            SELECT
                YEAR(t.transaction_date) AS yr,
                MONTH(t.transaction_date) AS mo,
                DATE_FORMAT(t.transaction_date, '%b %Y') AS month_label,
                COALESCE(SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END), 0) AS income,
                COALESCE(SUM(CASE WHEN t.transaction_type = 'Expense' THEN t.amount ELSE 0 END), 0) AS expense,
                COUNT(*) AS tx_count
            FROM transactions t
            WHERE t.user_id = %s {date_clause}
            GROUP BY
                YEAR(t.transaction_date),
                MONTH(t.transaction_date),
                DATE_FORMAT(t.transaction_date, '%b %Y')
            ORDER BY yr ASC, mo ASC
            """,
            (user_id,),
        )
        monthly_breakdown = []
        for row in cursor.fetchall():
            inc = float(row["income"] or 0)
            exp = float(row["expense"] or 0)
            monthly_breakdown.append(
                {
                    "month": row["month_label"],
                    "income": inc,
                    "expense": exp,
                    "net": inc - exp,
                    "tx_count": int(row["tx_count"] or 0),
                }
            )

        active_months = len(monthly_breakdown)
        avg_monthly_income = (total_income / active_months) if active_months else 0.0
        avg_monthly_expense = (total_expenses / active_months) if active_months else 0.0

        # 3. Category-wise Expense Analysis (Highest Spending first)
        cursor.execute(
            f"""
            SELECT
                COALESCE(c.name, 'Uncategorized') AS category,
                COALESCE(SUM(t.amount), 0) AS total,
                COUNT(*) AS tx_count
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = %s
              AND t.transaction_type = 'Expense'
              {date_clause}
            GROUP BY COALESCE(c.name, 'Uncategorized')
            ORDER BY total DESC
            """,
            (user_id,),
        )
        category_expenses = []
        for row in cursor.fetchall():
            cat_total = float(row["total"] or 0)
            share_pct = (cat_total / total_expenses * 100.0) if total_expenses > 0 else 0.0
            category_expenses.append(
                {
                    "category": row["category"],
                    "total": cat_total,
                    "tx_count": int(row["tx_count"] or 0),
                    "share_pct": share_pct,
                }
            )

        top_category = category_expenses[0] if category_expenses else None

        # 4. Transactions for CSV Export
        cursor.execute(
            f"""
            SELECT
                t.transaction_date,
                t.transaction_type,
                COALESCE(c.name, 'Uncategorized') AS category,
                t.amount,
                COALESCE(t.description, '') AS description
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = %s {date_clause}
            ORDER BY t.transaction_date DESC, t.id DESC
            """,
            (user_id,),
        )
        export_rows = cursor.fetchall()

        return True, {
            "summary": {
                "total_income": total_income,
                "total_expenses": total_expenses,
                "net_savings": net_savings,
                "savings_rate": savings_rate,
                "avg_monthly_income": avg_monthly_income,
                "avg_monthly_expense": avg_monthly_expense,
                "active_months": active_months,
                "tx_count": int(sum_row.get("tx_count") or 0),
                "income_count": int(sum_row.get("income_count") or 0),
                "expense_count": int(sum_row.get("expense_count") or 0),
                "top_category": top_category,
            },
            "monthly_breakdown": monthly_breakdown,
            "category_expenses": category_expenses,
            "export_rows": export_rows,
        }

    except Exception as e:
        print("Reports Service Error:", e)
        return False, "Failed to load reports data from MySQL."
    finally:
        close_connection(connection, cursor)


def get_categories_with_stats(user_id, search=""):
    """Fetch all categories with the logged-in user's usage count and overall in-use flag."""
    connection = get_connection()
    if connection is None:
        return False, "Unable to connect to MySQL."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        params = [user_id]
        where_sql = ""
        clean_search = (search or "").strip()
        if clean_search:
            where_sql = "WHERE c.name LIKE %s"
            params.append(f"%{clean_search}%")

        query = f"""
            SELECT
                c.id,
                c.name,
                SUM(CASE WHEN t.user_id = %s THEN 1 ELSE 0 END) AS user_tx_count,
                CASE WHEN COUNT(t.id) > 0 THEN 1 ELSE 0 END AS is_in_use
            FROM categories c
            LEFT JOIN transactions t ON t.category_id = c.id
            {where_sql}
            GROUP BY c.id, c.name
            ORDER BY c.name ASC
        """
        cursor.execute(query, tuple(params))
        rows = [
            {
                "id": row["id"],
                "name": row["name"],
                "user_tx_count": int(row["user_tx_count"] or 0),
                "is_in_use": bool(row["is_in_use"]),
            }
            for row in cursor.fetchall()
        ]
        return True, rows
    except Exception as e:
        print("Category Stats Error:", e)
        return False, "Unable to load categories."
    finally:
        close_connection(connection, cursor)


def create_category(name):
    """Validate and insert a new category into the categories table."""
    clean_name = " ".join((name or "").strip().split())
    if not clean_name:
        return False, "Category name cannot be empty."
    if len(clean_name) > 100:
        return False, "Category name must be 100 characters or fewer."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s)",
            (clean_name,),
        )
        if cursor.fetchone():
            return False, f"Category '{clean_name}' already exists."

        cursor.execute(
            "INSERT INTO categories (name) VALUES (%s)",
            (clean_name,),
        )
        connection.commit()
        return True, {"id": cursor.lastrowid, "name": clean_name}
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Create Category Error:", e)
        return False, "Unable to create category."
    finally:
        close_connection(connection, cursor)


def update_category(category_id, name):
    """Rename an existing category after checking uniqueness."""
    clean_name = " ".join((name or "").strip().split())
    if not clean_name:
        return False, "Category name cannot be empty."
    if len(clean_name) > 100:
        return False, "Category name must be 100 characters or fewer."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s) AND id <> %s",
            (clean_name, category_id),
        )
        if cursor.fetchone():
            return False, f"Another category named '{clean_name}' already exists."

        cursor.execute(
            "UPDATE categories SET name = %s WHERE id = %s",
            (clean_name, category_id),
        )
        connection.commit()
        if cursor.rowcount == 0:
            return False, "Category not found."
        return True, f"Category renamed to '{clean_name}'."
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Update Category Error:", e)
        return False, "Unable to update category."
    finally:
        close_connection(connection, cursor)


def delete_category_by_id(category_id):
    """Delete a category only if no transactions reference it."""
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM transactions WHERE category_id = %s",
            (category_id,),
        )
        usage_count = cursor.fetchone()[0]
        if usage_count > 0:
            return (
                False,
                "Cannot delete this category because it is currently used by existing transactions.",
            )

        cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
        connection.commit()
        if cursor.rowcount == 0:
            return False, "Category not found."
        return True, "Category deleted successfully!"
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Delete Category Error:", e)
        return False, "Unable to delete category."
    finally:
        close_connection(connection, cursor)


# ==================================
# MONTHLY BUDGETS & SPENDING ALERTS
# ==================================

def _ensure_budgets_table(cursor):
    """Ensure the budgets table exists for seamless upgrades on existing databases."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS budgets (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            category_id INT NOT NULL,
            monthly_limit DECIMAL(12,2) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            UNIQUE KEY uq_user_category_budget (user_id, category_id)
        )
        """
    )


def get_budgets_with_spending(user_id, year=None, month=None):
    """Fetch user category budgets paired with actual monthly expenses."""
    now = datetime.now()
    target_year = int(year or now.year)
    target_month = int(month or now.month)

    connection = get_connection()
    if connection is None:
        return False, "Unable to connect to MySQL."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        _ensure_budgets_table(cursor)
        connection.commit()

        cursor.execute(
            """
            SELECT
                b.id,
                b.category_id,
                c.name AS category,
                b.monthly_limit,
                COALESCE(SUM(CASE
                    WHEN t.transaction_type = 'Expense'
                     AND YEAR(t.transaction_date) = %s
                     AND MONTH(t.transaction_date) = %s
                    THEN t.amount ELSE 0 END), 0) AS spent
            FROM budgets b
            INNER JOIN categories c ON b.category_id = c.id
            LEFT JOIN transactions t
                ON t.category_id = b.category_id AND t.user_id = b.user_id
            WHERE b.user_id = %s
            GROUP BY b.id, b.category_id, c.name, b.monthly_limit
            ORDER BY c.name ASC
            """,
            (target_year, target_month, user_id),
        )

        items = []
        total_budget = 0.0
        total_spent = 0.0
        warning_count = 0
        exceeded_count = 0

        for row in cursor.fetchall():
            limit_val = float(row["monthly_limit"] or 0)
            spent_val = float(row["spent"] or 0)
            remaining = limit_val - spent_val
            usage_pct = (spent_val / limit_val * 100.0) if limit_val > 0 else 0.0

            if usage_pct >= 100.0:
                status = "exceeded"
                exceeded_count += 1
            elif usage_pct >= 80.0:
                status = "warning"
                warning_count += 1
            else:
                status = "healthy"

            total_budget += limit_val
            total_spent += spent_val
            items.append(
                {
                    "id": row["id"],
                    "category_id": row["category_id"],
                    "category": row["category"],
                    "monthly_limit": limit_val,
                    "spent": spent_val,
                    "remaining": remaining,
                    "usage_pct": usage_pct,
                    "status": status,
                }
            )

        month_label = datetime(target_year, target_month, 1).strftime("%B %Y")
        return True, {
            "summary": {
                "month_label": month_label,
                "total_budget": total_budget,
                "total_spent": total_spent,
                "total_remaining": total_budget - total_spent,
                "budget_count": len(items),
                "warning_count": warning_count,
                "exceeded_count": exceeded_count,
            },
            "items": items,
        }
    except Exception as e:
        print("Budget Fetch Error:", e)
        return False, "Unable to load monthly budgets."
    finally:
        close_connection(connection, cursor)


def upsert_budget(user_id, category_id, monthly_limit):
    """Create or update a monthly spending budget for a category."""
    try:
        limit_val = round(float(monthly_limit), 2)
    except (TypeError, ValueError):
        return False, "Please enter a valid positive budget limit."

    if not math.isfinite(limit_val) or limit_val <= 0 or limit_val > 9999999999.99:
        return False, "Monthly limit must be between 0.01 and 9,999,999,999.99."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        _ensure_budgets_table(cursor)
        cursor.execute(
            """
            INSERT INTO budgets (user_id, category_id, monthly_limit)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE monthly_limit = VALUES(monthly_limit)
            """,
            (user_id, category_id, limit_val),
        )
        connection.commit()
        return True, "Monthly budget saved successfully!"
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Save Budget Error:", e)
        return False, "Unable to save monthly budget."
    finally:
        close_connection(connection, cursor)


def delete_budget_by_id(user_id, budget_id):
    """Delete a category budget owned by the logged-in user."""
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = None
    try:
        cursor = connection.cursor()
        _ensure_budgets_table(cursor)
        cursor.execute(
            "DELETE FROM budgets WHERE id = %s AND user_id = %s",
            (budget_id, user_id),
        )
        connection.commit()
        if cursor.rowcount == 0:
            return False, "Budget not found or permission denied."
        return True, "Budget removed successfully!"
    except Exception as e:
        if connection.is_connected():
            connection.rollback()
        print("Delete Budget Error:", e)
        return False, "Unable to delete budget."
    finally:
        close_connection(connection, cursor)
