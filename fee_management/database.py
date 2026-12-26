
import os
import sqlite3
import json
import pandas as pd

DB_NAME = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "school_fees.db"
)


def get_connection():
    return sqlite3.connect(DB_NAME)


def create_tables():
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


def get_students():
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM students ORDER BY student_name",
            conn
        )


def get_fee_structure(admission_no, session):
    with get_connection() as conn:
        return pd.read_sql_query("""
            SELECT description AS Description,
                   due AS Due,
                   concession AS Concession
            FROM fee_structure
            WHERE TRIM(admission_no) = ?
            AND TRIM(session) = ?
            ORDER BY id
        """, conn, params=(
            str(admission_no).strip(),
            str(session).strip()
        ))


def get_paid_by_description(admission_no, session):

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT fee_details
            FROM payments
            WHERE admission_no = ?
            AND session = ?
        """, (
            str(admission_no).strip(),
            str(session).strip()
        )).fetchall()

    paid_totals = {}

    for (fee_json,) in rows:

        if not fee_json:
            continue

        try:
            fee_rows = json.loads(fee_json)
        except (TypeError, json.JSONDecodeError):
            continue

        for row in fee_rows:

            description = str(
                row.get("Description", "Other")
            )

            amount = int(
                float(row.get("Paid", 0) or 0)
            )

            paid_totals[description] = (
                paid_totals.get(description, 0) + amount
            )

    return paid_totals


def get_fee_summary(admission_no, session):

    fees = get_fee_structure(admission_no, session)

    paid_by_description = get_paid_by_description(
        admission_no, session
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
        fees["Due"] -
        fees["Concession"] -
        fees["Paid"]
    ).clip(lower=0)

    return (
        fees,
        int(fees["Due"].sum()),
        int(fees["Concession"].sum()),
        int(fees["Paid"].sum()),
        int(fees["Remaining"].sum())
    )
