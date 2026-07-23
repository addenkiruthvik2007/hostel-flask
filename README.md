# HostelOS — Hostel Management System (Flask edition)

A simple, self-contained hostel management web app. Python backend, server-rendered
pages, one database file. No build step, no separate frontend/backend to run.

**Stack:** Flask · Flask-SQLAlchemy (SQLite) · Flask-Login · Jinja2 templates · plain CSS.

## Features

- **Public**: landing page, enquiry form (no login needed)
- **Student portal**: dashboard, profile, room details, raise/track complaints, view fee dues, notices
- **Admin (warden) console**: dashboard, manage students + assign rooms, manage rooms, respond to complaints, respond to enquiries, add fee records, post notices

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`. A `hostel.db` SQLite file is created automatically
in an `instance/` folder the first time you run it — nothing else to set up.

## Create your first admin

Go to `/register`, choose **Warden / Admin**, and enter the invite code
`warden2026` (set in `routes/public.py` — change this before real use, or
remove self-serve admin signup entirely and promote a user by hand in the
database instead).

## Try the flow

1. Log in as admin → **Rooms** → add a few rooms.
2. Register a student account (or a few) at `/register`.
3. As admin, go to **Students** and assign a room from the dropdown.
4. Log in as that student → raise a complaint, check the room page.
5. As admin, go to **Complaints** to respond and change status, **Fees**
   to add a due amount and mark it paid, **Notices** to post an announcement.

## Project structure

```
app.py                  app factory, creates tables on first run
extensions.py            db + login manager instances
models.py                User, Student, Room, Complaint, Enquiry, Notice, Fee
helpers.py                admin_required / student_required decorators
routes/
  public.py               home, enquiry, login, register, logout
  student.py               student portal routes
  admin.py                 warden console routes
templates/
  base.html, partials/     shared layout (top nav / sidebar)
  public/, student/, admin/  page templates
  errors/error.html         403 / 404 pages
static/css/style.css     all styling, plain CSS, no build tools
```

## How access control works

- `Flask-Login` tracks the logged-in user via session cookie.
- `admin_required` / `student_required` decorators (in `helpers.py`) guard
  each blueprint via a `before_request` hook — a student can never reach an
  `/admin/...` route, and gets a 403 page if they try.
- Passwords are hashed with Werkzeug's `generate_password_hash` — never
  stored in plain text.

## Deploying

For anything beyond local use, set a real `SECRET_KEY` environment variable
and consider swapping SQLite for Postgres by changing
`SQLALCHEMY_DATABASE_URI` in `app.py`. Any host that runs a WSGI app (Render,
Railway, PythonAnywhere, a VPS with gunicorn) works.
