# Resume-Job Match Analyzer

A web app that compares a resume with a job description.

## Features
- Email and password login (hashed passwords)
- PDF and DOCX resume upload (max 2 MB)
- Match score, matched and missing skills
- Resume checklist
- Check history for each user

## Tech Stack
Python, Flask, SQLite, scikit-learn (TF-IDF), pdfplumber, python-docx

## Run Locally
    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000

## Note
The score is an estimate, not an official ATS result.