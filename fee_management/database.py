
import os
import sqlite3
import json
import pandas as pd

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_NAME = os.path.join(BASE_DIR, "school_fees.db")


# Database connection
def get_connection():
    try:
        conn = sqlite3.connect(DB_NAME, timeout=30)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    except sqlite3.Error as e:
        raise RuntimeError(f"Database connection error: {e}")


# Create database tables
def create_tables():

    os.makedirs(BASE_DIR, exist_ok=True)

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admission_no TEXT UNIQUE NOT NULL,
                student_name TEXT NOT NULL,
                student_class TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_no TEXT UNIQUE,
                admission_no TEXT NOT NULL,
                receipt_date TEXT,
                session TEXT,
                installment TEXT,
                counter_no TEXT,
                payment_mode TEXT,
                bank TEXT,
                payment_number TEXT,
                total INTEGER,
                fee_details TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS fee_structure (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admission_no TEXT NOT NULL,
                session TEXT NOT NULL,
                description TEXT NOT NULL,
                due INTEGER NOT NULL DEFAULT 0,
                concession INTEGER NOT NULL DEFAULT 0,
                UNIQUE(admission_no, session, description)
            )
        """)


# Get all students
def get_students():

    with get_connection() as conn:

        return pd.read_sql_query(
            """
            SELECT *
            FROM students
            ORDER BY student_name
            """,
            conn
        )


# Get fee structure
def get_fee_structure(admission_no, session):

    with get_connection() as conn:

        return pd.read_sql_query(
            """
            SELECT
                description AS Description,
                due AS Due,
                concession AS Concession
            FROM fee_structure
            WHERE TRIM(admission_no) = ?
            AND TRIM(session) = ?
            ORDER BY id
            """,
            conn,
            params=(
                str(admission_no).strip(),
                str(session).strip()
            )
        )


# Get paid amount by fee description
def get_paid_by_description(admission_no, session):

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT fee_details
            FROM payments
            WHERE TRIM(admission_no) = ?
            AND TRIM(session) = ?
            """,
            (
                str(admission_no).strip(),
                str(session).strip()
            )
        ).fetchall()

    paid_totals = {}

    for (fee_json,) in rows:

        if not fee_json:
            continue

        try:
            fee_rows = json.loads(fee_json)

            if not isinstance(fee_rows, list):
                continue

        except (TypeError, json.JSONDecodeError):
            continue

        for row in fee_rows:

            if not isinstance(row, dict):
                continue

            description = str(
                row.get("Description", "Other")
            ).strip()

            try:
                amount = int(
                    float(row.get("Paid", 0) or 0)
                )
            except (ValueError, TypeError):
                amount = 0

            paid_totals[description] = (
                paid_totals.get(description, 0) + amount
            )

    return paid_totals


# Calculate fee summary
def get_fee_summary(admission_no, session):

    fees = get_fee_structure(
        admission_no,
        session
    )

    paid_by_description = get_paid_by_description(
        admission_no,
        session
    )

    if fees.empty:

        return fees, 0, 0, 0, 0

    fees["Paid"] = (
        fees["Description"]
        .map(paid_by_description)
        .fillna(0)
        .astype(int)
    )

    fees["Remaining"] = (
        fees["Due"]
        - fees["Concession"]
        - fees["Paid"]
    ).clip(lower=0)

    total_due = int(fees["Due"].sum())

    total_concession = int(
        fees["Concession"].sum()
    )

    total_paid = int(
        fees["Paid"].sum()
    )

    total_remaining = int(
        fees["Remaining"].sum()
    )

    return (
        fees,
        total_due,
        total_concession,
        total_paid,
        total_remaining
    )


# Automatically create tables when database.py is imported
create_tables()
