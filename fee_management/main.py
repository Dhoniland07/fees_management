
import streamlit as st
import pandas as pd
import html
import os
import base64
from datetime import date
from num2words import num2words

from database import (
    create_tables,
    get_connection,
    get_students,
    get_fee_structure,
    get_fee_summary
)

st.set_page_config(
    page_title="New Vision School Fee Management",
    page_icon="🧾",
    layout="wide"
)

LOGO_PATH = r"C:\Users\Hp\Downloads\logo.jpeg"

create_tables()

# LOGO
encoded_logo = ""

if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, "rb") as image_file:
        encoded_logo = base64.b64encode(
            image_file.read()
        ).decode()

    st.image(LOGO_PATH, width=150)
else:
    st.warning("Logo not found. Check the logo path.")

# HEADER
st.title("NEW VISION SCHOOL (N.V.S)")
st.subheader("School Fee Management System")

st.write("No. 8/17, 8th Main Road, Palace Guttahalli, Bangalore - 560003")
st.write("Recognised by Government of Karnataka")
st.write("NURSERY, PRIMARY & HIGH SCHOOL")
st.write("Vision To Promote Educational Excellence")

st.divider()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Register Student",
    "Record Fee Payment",
    "Payment History",
    "Pending Fees",
    "Clear History"
])

# ---------------- STUDENT REGISTRATION ----------------

with tab1:

    st.header("Register New Student")

    with st.form("student_form"):

        admission_no = st.text_input("Admission Number")
        student_name = st.text_input("Student Name")
        student_class = st.text_input("Class")

        register_button = st.form_submit_button(
            "Register Student"
        )

    if register_button:

        if not admission_no.strip() or not student_name.strip() or not student_class.strip():

            st.error("Please fill all student details.")

        else:

            try:
                with get_connection() as conn:

                    conn.execute("""
                        INSERT INTO students
                        (admission_no, student_name, student_class)
                        VALUES (?, ?, ?)
                    """, (
                        admission_no.strip(),
                        student_name.strip(),
                        student_class.strip()
                    ))

                st.success("Student registered successfully!")

            except Exception as error:

                if "UNIQUE constraint failed" in str(error):
                    st.error("This admission number already exists.")
                else:
                    st.error(str(error))


# ---------------- RECORD FEE PAYMENT ----------------

with tab2:

    st.header("Record Student Fee Payment")

    students = get_students()

    if students.empty:

        st.warning("Please register a student first.")

    else:

        student_options = {
            f"{row['admission_no']} - {row['student_name']} ({row['student_class']})":
            row["admission_no"]
            for _, row in students.iterrows()
        }

        selected_student = st.selectbox(
            "Select Student",
            list(student_options.keys()),
            key="payment_student"
        )

        selected_admission = student_options[selected_student]

        student_info = students[
            students["admission_no"] == selected_admission
        ].iloc[0]

        st.info(
            f"Student: {student_info['student_name']} | "
            f"Class: {student_info['student_class']} | "
            f"Admission No: {selected_admission}"
        )

        session = st.text_input(
            "Academic Session",
            "2026-27",
            key="payment_session"
        )

        fee_summary, total_due, total_concession, already_paid, remaining_before = (
            get_fee_summary(selected_admission, session)
        )

        if fee_summary.empty:

            st.warning(
                "Fee structure is not set for this student and academic session. "
                "Please open the Pending Fees tab and save the student's total fees first."
            )

        else:

            st.subheader("Fee Details")

            payment_fees = fee_summary[
                ["Description", "Due", "Concession"]
            ].copy()

            payment_fees["Paid"] = 0

            edited_fees = st.data_editor(
                payment_fees,
                use_container_width=True,
                hide_index=True,
                disabled=[
                    "Description",
                    "Due",
                    "Concession"
                ],
                column_config={
                    "Description": st.column_config.TextColumn("Description"),
                    "Due": st.column_config.NumberColumn(
                        "Total Fee (₹)", format="₹%d"
                    ),
                    "Concession": st.column_config.NumberColumn(
                        "Concession (₹)", format="₹%d"
                    ),
                    "Paid": st.column_config.NumberColumn(
                        "Pay Now (₹)",
                        min_value=0,
                        step=100,
                        format="₹%d"
                    )
                },
                key=f"payment_fee_editor_{selected_admission}_{session}"
            )

            edited_fees["Paid"] = pd.to_numeric(
                edited_fees["Paid"],
                errors="coerce"
            ).fillna(0).astype(int)

            payment_total = int(edited_fees["Paid"].sum())

            st.subheader("Fee Balance")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Fees", f"₹ {total_due:,}")
            col2.metric("Concession", f"₹ {total_concession:,}")
            col3.metric("Already Paid", f"₹ {already_paid:,}")
            col4.metric("Remaining Before Payment", f"₹ {remaining_before:,}")

            remaining_after = max(
                0,
                remaining_before - payment_total
            )

            st.metric(
                "Remaining After This Payment",
                f"₹ {remaining_after:,}"
            )

            st.subheader("Payment Information")

            col1, col2 = st.columns(2)

            with col1:

                receipt_date = st.date_input(
                    "Receipt Date",
                    date.today()
                )

                installment = st.text_input("Installment", "")
                counter_no = st.text_input("Counter Number", "1")

            with col2:

                pay_mode = st.selectbox(
                    "Payment Mode",
                    ["UPI", "Cash", "Cheque", "Debit Card", "Credit Card"]
                )

                bank = st.text_input("Bank Name", "")
                payment_number = st.text_input(
                    "Transaction / UPI Number",
                    ""
                )

            if st.button(
                "Save Payment and Generate Receipt",
                type="primary"
            ):

                outstanding = (
                    edited_fees["Due"]
                    - edited_fees["Concession"]
                    - fee_summary["Paid"]
                )

                if payment_total <= 0:

                    st.error("Please enter an amount greater than zero.")

                elif (edited_fees["Paid"] < 0).any():

                    st.error("Paid amounts cannot be negative.")

                elif (edited_fees["Paid"] > outstanding).any():

                    st.error(
                        "Payment cannot be greater than the remaining amount for a fee item."
                    )

                else:

                    receipt_fees = edited_fees.copy()

                    fee_json = receipt_fees.to_json(
                        orient="records"
                    )

                    with get_connection() as conn:

                        cursor = conn.cursor()

                        cursor.execute("""
                            INSERT INTO payments (
                                admission_no,
                                receipt_date,
                                session,
                                installment,
                                counter_no,
                                payment_mode,
                                bank,
                                payment_number,
                                total,
                                fee_details
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            selected_admission,
                            receipt_date.strftime("%d/%m/%Y"),
                            session.strip(),
                            installment,
                            counter_no,
                            pay_mode,
                            bank,
                            payment_number,
                            payment_total,
                            fee_json
                        ))

                        payment_id = cursor.lastrowid

                        receipt_no = f"NVS/26/{payment_id:04d}"

                        cursor.execute("""
                            UPDATE payments
                            SET receipt_no = ?
                            WHERE id = ?
                        """, (
                            receipt_no,
                            payment_id
                        ))

                    paid_after = already_paid + payment_total

                    remaining_after = max(
                        0,
                        total_due - total_concession - paid_after
                    )

                    safe = lambda value: html.escape(str(value))

                    logo_html = ""

                    if encoded_logo:

                        logo_html = f"""
                        <img src="data:image/jpeg;base64,{encoded_logo}"
                        style="width:110px; height:auto; margin-bottom:8px;">
                        """

                    fee_rows_html = ""

                    for index, row in receipt_fees.iterrows():

                        fee_rows_html += f"""
                        <tr>
                            <td>{index + 1}</td>
                            <td>{safe(row['Description'])}</td>
                            <td>{int(row['Due']):,}</td>
                            <td>{int(row['Concession']):,}</td>
                            <td>{int(row['Paid']):,}</td>
                        </tr>
                        """

                    amount_words = (
                        num2words(
                            payment_total,
                            lang="en_IN"
                        ).title() + " Only"
                    )

                    receipt_html = f"""
                    <!DOCTYPE html>
                    <html>
                    <head>
                    <meta charset="UTF-8">

                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            background: white;
                            color: #222;
                        }}

                        .receipt {{
                            max-width: 800px;
                            margin: 20px auto;
                            border: 3px solid #253746;
                            padding: 15px;
                        }}

                        .school {{
                            text-align: center;
                            border-bottom: 2px solid #253746;
                            padding: 10px;
                        }}

                        .school h1 {{
                            color: #07569B;
                            margin: 5px;
                        }}

                        .heading {{
                            text-align: center;
                            padding: 12px;
                            font-size: 22px;
                            font-weight: bold;
                            background: #eef2f8;
                        }}

                        .details {{
                            display: grid;
                            grid-template-columns: 1fr 1fr;
                            gap: 12px;
                            padding: 15px;
                        }}

                        table {{
                            width: 100%;
                            border-collapse: collapse;
                        }}

                        th, td {{
                            border: 1px solid #aaa;
                            padding: 10px;
                            text-align: left;
                        }}

                        th {{
                            background: #f2f2f2;
                        }}

                        .payment {{
                            padding: 15px;
                            border-top: 2px solid #253746;
                        }}

                        .total {{
                            text-align: right;
                            font-size: 22px;
                            font-weight: bold;
                            padding: 15px;
                        }}

                        .balance {{
                            padding: 12px;
                            background: #eef2f8;
                            font-size: 17px;
                            font-weight: bold;
                        }}

                        .footer {{
                            text-align: center;
                            padding: 20px;
                        }}

                        @media print {{
                            body {{ margin: 0; }}
                            .receipt {{ margin: 0 auto; }}
                        }}
                    </style>
                    </head>

                    <body>

                    <div class="receipt">

                        <div class="school">
                            {logo_html}

                            <h1>NEW VISION SCHOOL (N.V.S)</h1>

                            <p>No. 8/17, 8th Main Road, Palace Guttahalli, Bangalore - 560003</p>

                            <b>Recognised by Government of Karnataka</b>

                            <p>NURSERY, PRIMARY & HIGH SCHOOL</p>

                            <i>Vision To Promote Educational Excellence</i>
                        </div>

                        <div class="heading">FEE RECEIPT</div>

                        <div class="details">

                            <div>
                                <p><b>Receipt No:</b> {receipt_no}</p>
                                <p><b>Admission No:</b> {safe(selected_admission)}</p>
                                <p><b>Name:</b> {safe(student_info['student_name'])}</p>
                                <p><b>Installment:</b> {safe(installment)}</p>
                            </div>

                            <div>
                                <p><b>Date:</b> {receipt_date.strftime("%d/%m/%Y")}</p>
                                <p><b>Session:</b> {safe(session)}</p>
                                <p><b>Class:</b> {safe(student_info['student_class'])}</p>
                                <p><b>Counter No:</b> {safe(counter_no)}</p>
                            </div>

                        </div>

                        <table>
                            <tr>
                                <th>Sl.No</th>
                                <th>Description</th>
                                <th>Total Fee</th>
                                <th>Concession</th>
                                <th>Paid Now</th>
                            </tr>

                            {fee_rows_html}
                        </table>

                        <div class="heading">PAYMENT INFORMATION</div>

                        <div class="payment">
                            <p><b>Payment Mode:</b> {safe(pay_mode)}</p>
                            <p><b>Bank:</b> {safe(bank)}</p>
                            <p><b>Transaction Number:</b> {safe(payment_number)}</p>
                        </div>

                        <div class="total">
                            Paid This Receipt: ₹ {payment_total:,}
                        </div>

                        <div class="balance">
                            Total Fees: ₹ {total_due:,} |
                            Concession: ₹ {total_concession:,} |
                            Total Paid: ₹ {paid_after:,} |
                            Remaining Fees: ₹ {remaining_after:,}
                        </div>

                        <p><b>Total in Words:</b> {safe(amount_words)}</p>

                        <div class="footer">
                            This is a computer generated receipt.
                            <p>PARENT COPY</p>
                        </div>

                    </div>

                    </body>
                    </html>
                    """

                    st.session_state["receipt_html"] = receipt_html
                    st.session_state["receipt_no"] = receipt_no

                    st.success(
                        f"Payment saved! Receipt Number: {receipt_no}"
                    )

                    st.rerun()

            if "receipt_html" in st.session_state:

                st.subheader("Receipt Preview")

                st.components.v1.html(
                    st.session_state["receipt_html"],
                    height=1000,
                    scrolling=True
                )

                st.download_button(
                    "Download Fee Receipt",
                    data=st.session_state["receipt_html"],
                    file_name=f"{st.session_state['receipt_no']}.html",
                    mime="text/html"
                )

                st.info(
                    "Open the downloaded receipt in a browser. "
                    "Press Ctrl + P to print or save as PDF."
                )


# ---------------- PAYMENT HISTORY ----------------

with tab3:

    st.header("Student Payment History")

    with get_connection() as conn:

        history = pd.read_sql_query("""
            SELECT
                payments.receipt_no AS 'Receipt Number',
                payments.admission_no AS 'Admission Number',
                students.student_name AS 'Student Name',
                students.student_class AS 'Class',
                payments.receipt_date AS 'Date',
                payments.session AS 'Academic Session',
                payments.payment_mode AS 'Payment Mode',
                payments.total AS 'Amount Paid'
            FROM payments

            LEFT JOIN students
            ON payments.admission_no = students.admission_no

            ORDER BY payments.id DESC
        """, conn)

    if history.empty:

        st.info("No payment records available.")

    else:

        search = st.text_input(
            "Search by Admission Number or Student Name"
        )

        if search.strip():

            history = history[
                history["Admission Number"].astype(str).str.contains(
                    search, case=False, na=False
                )
                |
                history["Student Name"].astype(str).str.contains(
                    search, case=False, na=False
                )
            ]

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Total Payments Recorded",
            f"₹ {int(history['Amount Paid'].sum()):,}"
        )

        st.download_button(
            "Download Payment History CSV",
            data=history.to_csv(index=False).encode("utf-8"),
            file_name="school_payment_history.csv",
            mime="text/csv"
        )


# ---------------- PENDING FEES ----------------

with tab4:

    st.header("Pending Fees / Student Fee Balance")

    students = get_students()

    if students.empty:

        st.warning("Please register a student first.")

    else:

        student_options = {
            f"{row['admission_no']} - {row['student_name']} ({row['student_class']})":
            row["admission_no"]
            for _, row in students.iterrows()
        }

        pending_student = st.selectbox(
            "Select Student",
            list(student_options.keys()),
            key="pending_student"
        )

        pending_admission = student_options[pending_student]

        pending_session = st.text_input(
            "Academic Session",
            "2026-27",
            key="pending_session"
        )

        st.subheader("Set / Update Total Fee Structure")

        existing_fees = get_fee_structure(
            pending_admission,
            pending_session
        )

        if existing_fees.empty:

            fee_setup = pd.DataFrame({
                "Description": [
                    "Tuition Fee",
                    "Computer Fee",
                    "Transport Fee",
                    "Activity Fee"
                ],
                "Due": [0, 0, 0, 0],
                "Concession": [0, 0, 0, 0]
            })

        else:

            fee_setup = existing_fees.copy()

        edited_structure = st.data_editor(
            fee_setup,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Description": st.column_config.TextColumn(
                    "Fee Description",
                    required=True
                ),
                "Due": st.column_config.NumberColumn(
                    "Total Fee (₹)",
                    min_value=0,
                    step=100,
                    format="₹%d"
                ),
                "Concession": st.column_config.NumberColumn(
                    "Concession (₹)",
                    min_value=0,
                    step=100,
                    format="₹%d"
                )
            },
            key=f"fee_structure_editor_{pending_admission}_{pending_session}"
        )

        if st.button("Save Fee Structure", type="primary"):

            edited_structure["Due"] = pd.to_numeric(
                edited_structure["Due"],
                errors="coerce"
            ).fillna(0).astype(int)

            edited_structure["Concession"] = pd.to_numeric(
                edited_structure["Concession"],
                errors="coerce"
            ).fillna(0).astype(int)

            descriptions = (
                edited_structure["Description"]
                .fillna("")
                .astype(str)
                .str.strip()
            )

            if descriptions.eq("").any():

                st.error("Every fee row must have a description.")

            elif descriptions.duplicated().any():

                st.error("Fee descriptions must be unique.")

            elif (edited_structure[["Due", "Concession"]] < 0).any().any():

                st.error("Fee and concession amounts cannot be negative.")

            elif (
                edited_structure["Concession"] >
                edited_structure["Due"]
            ).any():

                st.error(
                    "Concession cannot be greater than the total fee."
                )

            else:

                with get_connection() as conn:

                    conn.execute("""
                        DELETE FROM fee_structure
                        WHERE admission_no = ?
                        AND session = ?
                    """, (
                        pending_admission,
                        pending_session.strip()
                    ))

                    for _, row in edited_structure.iterrows():

                        conn.execute("""
                            INSERT INTO fee_structure
                            (admission_no, session, description, due, concession)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            pending_admission,
                            pending_session.strip(),
                            str(row["Description"]).strip(),
                            int(row["Due"]),
                            int(row["Concession"])
                        ))

                st.success("Fee structure saved successfully.")

                st.rerun()

        st.divider()

        st.subheader("Current Fee Balance")

        balance, total_due, total_concession, total_paid, total_remaining = (
            get_fee_summary(
                pending_admission,
                pending_session
            )
        )

        if balance.empty:

            st.info(
                "Save the fee structure above to see the pending balance."
            )

        else:

            st.dataframe(
                balance[
                    ["Description", "Due", "Concession", "Paid", "Remaining"]
                ],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Due": st.column_config.NumberColumn(
                        "Total Fee (₹)", format="₹%d"
                    ),
                    "Concession": st.column_config.NumberColumn(
                        "Concession (₹)", format="₹%d"
                    ),
                    "Paid": st.column_config.NumberColumn(
                        "Total Paid (₹)", format="₹%d"
                    ),
                    "Remaining": st.column_config.NumberColumn(
                        "Remaining (₹)", format="₹%d"
                    )
                }
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Total Fees", f"₹ {total_due:,}")
            c2.metric("Concession", f"₹ {total_concession:,}")
            c3.metric("Total Paid", f"₹ {total_paid:,}")
            c4.metric("Remaining Fees", f"₹ {total_remaining:,}")

            if total_remaining == 0:

                st.success(
                    "All fees are paid for this academic session."
                )

            else:

                st.warning(
                    f"Pending amount: ₹ {total_remaining:,}"
                )


# ---------------- CLEAR PAYMENT HISTORY ----------------

with tab5:

    st.header("Clear Payment History")

    st.warning(
        "This action permanently deletes ALL payment and receipt records. "
        "Student details and fee structures will remain safe."
    )

    st.write("To confirm, type CLEAR in the box below.")

    clear_confirmation = st.text_input(
        "Confirmation",
        key="clear_payment_history_confirmation",
        placeholder="Type CLEAR"
    )

    if st.button(
        "Permanently Clear Payment History",
        type="primary",
        disabled=(clear_confirmation.strip().upper() != "CLEAR"),
        key="clear_payment_history_button"
    ):
        try:
            with get_connection() as conn:
                conn.execute("DELETE FROM payments")
                conn.commit()

            # Remove any old receipt preview from this browser session.
            st.session_state.pop("receipt_html", None)
            st.session_state.pop("receipt_no", None)

            st.success("All payment history and receipt records have been cleared.")
            st.rerun()

        except Exception as error:
            st.error(f"Unable to clear payment history: {error}")
