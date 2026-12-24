"""
db.py - connection to the PostgreSQL database and small reusable helpers.

All the other modules talk to the database through the functions in this
file, so the connection settings and the error messages live in one place.
"""

import os

import pandas as pd
import psycopg2
import psycopg2.errors
from dotenv import load_dotenv

# Read the connection settings from the .env file next to this script.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def get_db_settings(dbname=None):
    """Return the connection settings taken from .env (or the defaults)."""
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": dbname or os.getenv("DB_NAME", "gymmanagementdb"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", ""),
        "connect_timeout": 5,
    }


def get_connection(dbname=None):
    """
    Open and return a new connection to the gym database.

    Raises psycopg2.OperationalError if the server is not running or the
    settings in .env are wrong; the caller decides how to report it.
    """
    return psycopg2.connect(**get_db_settings(dbname))


def fetch_all(conn, sql, params=None):
    """
    Run a SELECT and return (column_names, rows).

    The values are always sent separately from the SQL text (params), so
    user input is never concatenated into the statement.
    """
    try:
        with conn.cursor() as cur:  # the cursor is closed when the block ends
            cur.execute(sql, params)
            columns = [col[0] for col in cur.description]
            rows = cur.fetchall()
        conn.commit()  # end the read-only transaction
        return columns, rows
    except psycopg2.Error:
        if not conn.closed:  # nothing to roll back if the connection is gone
            conn.rollback()
        raise


def fetch_one(conn, sql, params=None):
    """Run a SELECT and return only the first row (or None)."""
    _, rows = fetch_all(conn, sql, params)
    return rows[0] if rows else None


def fetch_df(conn, sql, params=None):
    """Run a SELECT and return the result as a pandas DataFrame."""
    columns, rows = fetch_all(conn, sql, params)
    return pd.DataFrame(rows, columns=columns)


def execute(conn, sql, params=None):
    """
    Run one INSERT / UPDATE / DELETE as its own transaction.

    Returns (rowcount, first_row_of_RETURNING_or_None).
    commit() on success, rollback() on any database error.
    """
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            returned = cur.fetchone() if cur.description else None
            count = cur.rowcount
        conn.commit()
        return count, returned
    except psycopg2.Error:
        if not conn.closed:  # nothing to roll back if the connection is gone
            conn.rollback()
        raise


def describe_db_error(error):
    """Turn a psycopg2 error into a short message for the user."""
    diag = getattr(error, "diag", None)
    constraint = diag.constraint_name if diag else None
    detail = diag.message_detail if diag else None

    if isinstance(error, psycopg2.errors.UniqueViolation):
        message = "This value already exists in the database"
    elif isinstance(error, psycopg2.errors.ForeignKeyViolation):
        message = ("The operation breaks a link between tables (the referenced "
                   "record does not exist, or other records still use this one)")
    elif isinstance(error, psycopg2.errors.CheckViolation):
        message = "A value breaks a CHECK rule of the database"
    elif isinstance(error, psycopg2.errors.NotNullViolation):
        message = "A required value is missing"
    elif isinstance(error, psycopg2.errors.UndefinedTable):
        message = "A table is missing. Run setup_db.py to create the database"
    elif isinstance(error, (psycopg2.OperationalError, psycopg2.InterfaceError)):
        message = "Lost the connection to the database server"
    else:
        message = "Database error: " + str(error).strip().splitlines()[0]

    if constraint:
        message += f" [constraint: {constraint}]"
    if detail:
        message += f"\n  Details: {detail}"
    return message
