"""Application and database configuration for ExpenseFlow."""

import os


def _load_dotenv(env_path):
    """Load simple KEY=VALUE pairs from a local .env file without overriding os.environ."""
    if not os.path.exists(env_path):
        return
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except OSError:
        pass


_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_load_dotenv(os.path.join(_BASE_DIR, ".env"))


def _get_int_env(key, default):
    try:
        return int(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default


DB_CONFIG = {
    "host": os.environ.get("EXPENSEFLOW_DB_HOST", "localhost"),
    "user": os.environ.get("EXPENSEFLOW_DB_USER", "root"),
    "password": os.environ.get("EXPENSEFLOW_DB_PASSWORD", "Khetesh@4521"),
    "database": os.environ.get("EXPENSEFLOW_DB_NAME", "expenseflow_db"),
    "port": _get_int_env("EXPENSEFLOW_DB_PORT", 3306),
}

APP_NAME = "ExpenseFlow"
APP_VERSION = "1.0.0"
