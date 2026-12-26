
import streamlit as st
import pandas as pd
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm

from database import get_connection, create_tables

st.set_page_config(
    page_title="NVS Database Report",
    page_icon="📊",
    layout="wide"
)

create_tables()

st.title("NEW VISION SCHOOL")
st.header("Database Report")

# Read all database tables
all_tables = {}

with get_connection() as conn:
    tables = pd.read_sql_query("""
        SELECT name FROM sqlite_master
        WHERE type='table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """, conn)

    st.metric("Total Database Tables", len(tables))

    for table_name in tables["name"]:
        data = pd.read_sql_query(
            f'SELECT * FROM "{table_name}"',
            conn
        )

        all_tables[table_name] = data

        st.divider()
        st.subheader(table_name.upper())
        st.metric("Total Records", len(data))
        st.dataframe(data, use_container_width=True)

# Generate PDF
def generate_pdf(data_tables):
    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("NEW VISION SCHOOL", styles["Title"])
    )
    elements.append(
        Paragraph("Database Report", styles["Heading2"])
    )
    elements.append(Spacer(1, 15))

    for table_name, dataframe in data_tables.items():

        elements.append(
            Paragraph(table_name.upper(), styles["Heading2"])
        )
        elements.append(Spacer(1, 8))

        if dataframe.empty:
            elements.append(
                Paragraph("No records available.", styles["Normal"])
            )
            elements.append(Spacer(1, 12))
            continue

        headers = [str(col) for col in dataframe.columns]

        rows = []
        for _, record in dataframe.iterrows():
            rows.append([
                str(value) if pd.notna(value) else ""
                for value in record
            ])

        table_data = [headers] + rows

        pdf_table = Table(
            table_data,
            repeatRows=1
        )

        pdf_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.whitesmoke, colors.lightgrey]),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]))

        elements.append(pdf_table)
        elements.append(Spacer(1, 18))

    document.build(elements)
    buffer.seek(0)

    return buffer.getvalue()


st.divider()

if st.button("Generate PDF Report"):
    pdf_data = generate_pdf(all_tables)

    st.download_button(
        label="Download PDF Report",
        data=pdf_data,
        file_name="NVS_Database_Report.pdf",
        mime="application/pdf"
    )

    st.success("PDF report generated successfully!")
