
import streamlit as st
import pandas as pd
import html
import os
import base64
import mimetypes
from pathlib import Path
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

# Find the logo inside the deployed project folder.
# Upload the image file to GitHub in the same folder as main.py.
BASE_DIR = Path(__file__).resolve().parent

LOGO_CANDIDATES = [
    BASE_DIR / "logo.jpeg",
    BASE_DIR / "logo.jpg",
    BASE_DIR / "logo.png",
    BASE_DIR / "Logo.jpeg",
    BASE_DIR / "Logo.jpg",
    BASE_DIR / "Logo.png",
    BASE_DIR / "images" / "logo.jpeg",
    BASE_DIR / "images" / "logo.jpg",
    BASE_DIR / "images" / "logo.png",
]
