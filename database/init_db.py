"""Database initialization utility for ExpenseFlow."""

import os
import sys
import mysql.connector
from mysql.connector import Error

if __package__ is None:
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

from config import DB_CONFIG
from database.connection import close_connection


SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


def _split_sql_statements(sql_text):
    """Split SQL text into executable statements, ignoring line comments."""
    cleaned_lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        cleaned_lines.append(line)
    cleaned_sql = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in cleaned_sql.split(";") if stmt.strip()]


def initialize_database(schema_path=SCHEMA_PATH):
    """Create the configured MySQL database, tables, and default categories.

    Returns (True, message) on success or (False, error_message) on failure.
    """
    if not os.path.exists(schema_path):
        return False, f"Schema file not found: {schema_path}"

    with open(schema_path, "r", encoding="utf-8") as f:
        sql_text = f.read()

    db_name = DB_CONFIG.get("database", "expenseflow_db")
    server_config = {k: v for k, v in DB_CONFIG.items() if k != "database"}

    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**server_config)
        cursor = connection.cursor()

        statements = _split_sql_statements(sql_text)
        for stmt in statements:
            upper_stmt = stmt.upper()
            if upper_stmt.startswith("CREATE DATABASE"):
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            elif upper_stmt.startswith("USE "):
                cursor.execute(f"USE `{db_name}`")
            else:
                cursor.execute(stmt)

        connection.commit()
        return True, f"Database '{db_name}' initialized successfully!"
    except Error as e:
        if connection is not None and connection.is_connected():
            connection.rollback()
        return False, f"Database initialization failed: {e}"
    finally:
        close_connection(connection, cursor)


if __name__ == "__main__":
    ok, msg = initialize_database()
    print(msg)
    sys.exit(0 if ok else 1)
