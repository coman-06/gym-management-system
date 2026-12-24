"""
setup_db.py - (re)create the gym database in PostgreSQL.

Steps:
  1. connect to the default "postgres" database;
  2. drop the gym database if it exists and create it again;
  3. run sql/01_DDL_postgres.sql, sql/02_DML_postgres.sql and
     sql/03_extra_data.sql in this order, in one transaction;
  4. print the number of rows in every table.

Usage:  python setup_db.py          (asks for confirmation)
        python setup_db.py --yes    (no question)
"""

import os
import sys

import psycopg2
from psycopg2 import sql

from db import BASE_DIR, get_connection, get_db_settings

SQL_FILES = ["01_DDL_postgres.sql", "02_DML_postgres.sql", "03_extra_data.sql"]
TABLES = ["Members", "MembershipTypes", "Subscriptions", "Payments", "Trainers",
          "Specializations", "TrainerSpecializations", "Classes",
          "ClassBookings", "Equipment"]


def recreate_database(db_name):
    """Drop and create the database (needs autocommit: not allowed in a transaction)."""
    conn = get_connection("postgres")
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)")
                        .format(sql.Identifier(db_name)))
            cur.execute(sql.SQL("CREATE DATABASE {}")
                        .format(sql.Identifier(db_name)))
    finally:
        conn.close()


def run_scripts():
    """Run the three SQL files; if one fails, nothing is kept (rollback)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            for file_name in SQL_FILES:
                path = os.path.join(BASE_DIR, "sql", file_name)
                with open(path, encoding="utf-8") as f:
                    cur.execute(f.read())
                print(f"  ran {file_name}")
        conn.commit()

        print("\nRows per table:")
        with conn.cursor() as cur:
            for table in TABLES:
                cur.execute(sql.SQL("SELECT COUNT(*) FROM {}")
                            .format(sql.Identifier(table.lower())))
                print(f"  {table:<24}{cur.fetchone()[0]:>5}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main():
    try:
        db_name = get_db_settings()["dbname"]
    except ValueError:
        print("DB_PORT in .env must be a number.")
        sys.exit(1)
    if "--yes" not in sys.argv:
        answer = input(f"This deletes and recreates the database '{db_name}'. "
                       "Continue? (y/n): ")
        if answer.strip().lower() != "y":
            print("Nothing was changed.")
            return

    try:
        print(f"Creating database '{db_name}'...")
        recreate_database(db_name)
        run_scripts()
        print("\nDone. Start the program with: python main.py")
    except psycopg2.OperationalError as e:
        print("Could not connect to PostgreSQL. Check that the server is "
              "running and that the settings in .env are correct.")
        print("  " + str(e).strip().splitlines()[0])
        sys.exit(1)
    except (psycopg2.Error, OSError) as e:
        print(f"Setup failed, nothing was kept: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
