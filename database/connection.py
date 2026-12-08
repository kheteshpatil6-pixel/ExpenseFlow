
# ExpenseFlow - MySQL Connection

import os
import sys
import mysql.connector
from mysql.connector import Error

if __package__ is None:
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

from config import DB_CONFIG


def get_connection():
    """Create and return an active MySQL connection, or None on failure."""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if connection.is_connected():
            return connection
    except Error as e:
        print("Database Error:", e)

    return None


def close_connection(connection, cursor=None):
    """Safely close a MySQL cursor and connection if still open."""
    if cursor is not None:
        try:
            cursor.close()
        except Error:
            pass

    if connection is not None:
        try:
            if connection.is_connected():
                connection.close()
        except Error:
            pass


# Test Database Connection
if __name__ == "__main__":

    db = get_connection()

    if db:
        print("MySQL Connected Successfully!")
        close_connection(db)
        print("Database connection closed.")

    else:
        print("MySQL Connection Failed!")
