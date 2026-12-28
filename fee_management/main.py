
Logo not found. Check logo.jpeg in GitHub.
This means Streamlit Cloud cannot find logo.jpeg in your project folder.

Let's fix it.

Step 1: Check GitHub
Open your repository:

Open your GitHub repository
Check whether logo.jpeg is visible in the same folder as main.py.

Step 2: Tell me what you see
Is the logo file present in GitHub?

A: Yes, logo.jpeg is there.

B: No, logo is missing.

C: Logo is there, but inside another folder.

I'll give you the exact correction based on your answer.

This might also interest you.




Pasted text.txt
Document
logo is not comming update with logo  code
I checked your updated code. The problem is that your logo is still not being found in the Streamlit Cloud project directory.

Let's update the logo section so it can locate the image in either the project folder or an images folder.

Replace your logo section (lines 24–29) with this:

# LOGO
from pathlib import Path
import mimetypes

BASE_DIR = Path(__file__).resolve().parent

logo_files = [
    BASE_DIR / "logo.jpeg",
    BASE_DIR / "logo.jpg",
    BASE_DIR / "logo.png",
    BASE_DIR / "Logo.jpeg",
    BASE_DIR / "images" / "logo.jpeg",
    BASE_DIR / "images" / "logo.jpg",
    BASE_DIR / "images" / "logo.png"
]

logo_path = next(
    (p for p in logo_files if p.is_file()),
    None
)

encoded_logo = ""
logo_mime = "image/jpeg"

if logo_path:
    with open(logo_path, "rb") as image_file:
        logo_bytes = image_file.read()

    encoded_logo = base64.b64encode(
        logo_bytes

One more important change
In your receipt HTML, find this line:

<img src="data:image/jpeg;base64,{encoded_logo}"

Replace it with:

<img src="data:{logo_mime};base64,{encoded_logo}"

Final step
Your GitHub project must contain:

fees_management/

main.py

logo.jpeg

database.py

requirements.txt

Commit your changes and let Streamlit redeploy.

Tell me whether the logo appears after redeployment. We'll then continue with the Android app.

give full updated code
I updated your complete School Fee Management main.py code (913 lines).

Download the updated main.py

What I updated
Logo detection supports .jpeg, .jpg and .png.

Checks the project folder and an images folder.

Displays the logo in the Streamlit website.

Fixes the logo in the generated fee receipt.

Keeps your existing student registration, fee payment, payment history and pending fees features.

Next step
Download the updated main.py.

Replace the old main.py in your GitHub repository.

Make sure your logo image is also uploaded beside main.py.

Commit the changes.

Open your Streamlit website and check the logo.

Important: The logo image itself must be uploaded to GitHub. The code cannot display an image that isn't there.


main.py
Your file storage is full. Free up space or upgrade to upload more files.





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

# ---------------- SCHOOL LOGO ----------------
# Keep the logo file in the same GitHub folder as main.py.
from pathlib import Path
import mimetypes

BASE_DIR = Path(__file__).resolve().parent

logo_candidates = [
    BASE_DIR / "logo.jpeg",
    BASE_DIR / "logo.jpg",
    BASE_DIR / "logo.png",
    BASE_DIR / "Logo.jpeg",
    BASE_DIR / "Logo.jpg",
    BASE_DIR / "Logo.png",
    BASE_DIR / "logo.JPG",
    BASE_DIR / "logo.PNG",
    BASE_DIR / "images" / "logo.jpeg",
    BASE_DIR / "images" / "logo.jpg",
