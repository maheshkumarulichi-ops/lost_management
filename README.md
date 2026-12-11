Smart Campus Lost & Found

A web platform for reporting and recovering lost belongings on campus.

Product Design and Analysis Project (PDAP)
U. Mahesh, CSE AIML, Vignan University

Features

• Student registration and login, plus an admin account
• Lost and found item reports with optional photo
• Search and filter
• Possible match suggestions
• Claim requests, admin approval or rejection, and return tracking
• Admin can remove reports

Tech stack

HTML, CSS, JavaScript, Python Flask, SQLite. Photos are stored in a local folder.

Project structure

app.py             API routes, login and uploads
database.py        SQLite tables and connection
matching.py        Matching engine
requirements.txt   Dependencies
static/            index.html, style.css, script.js
tests/             Backend tests
.github/workflows/ GitHub Actions CI

Setup

pip install -r requirements.txt
export ADMIN_PASSWORD="choose-a-password"      # Mac/Linux
$env:ADMIN_PASSWORD="choose-a-password"        # Windows PowerShell
python app.py

Open http://127.0.0.1:5000. Admin logs in as admin.

How it works

Register or log in, report an item, review possible matches, claim a found item,
admin verifies the claim, item is returned.

Matching

Items must share a category, plus at least two of: colour, brand, location,
description keywords. A match is a suggestion, not proof of ownership.

Tests

python -m unittest discover -s tests -v

Limitations

Local demonstration only. No college identity check, login rate limiting,
HTTPS or production server.

Future scope (not implemented)

AI image similarity, QR-code identification, mobile app, campus map,
real-time notifications.
