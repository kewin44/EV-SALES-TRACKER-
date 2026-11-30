# VoltTrack — Electric Vehicle Sales Tracker

A database-driven Full Stack Django web application for tracking electric vehicle sales across manufacturers, segments, and Indian sales regions, built for the Combined DBMS + Full Stack Web Development project.

## Tech Stack
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Fetch API)
- **Backend:** Python 3.12, Django 6.1.2 (Models, ModelForms, Views, Templates, Context Processors)
- **Database:** SQLite (`db.sqlite3`) with 7 normalized application tables and CHECK/UNIQUE/FK constraints
- **SQL Practice Tool:** DB Browser for SQLite (`docs/sql_queries.sql`)

## Key Features
1. **7 Normalized Application Tables**: `Manufacturer`, `VehicleSegment`, `SalesRegion`, `EVModel`, `QuarterlySalesRecord` (M2M junction), `VehicleReview`, and `EVDocument`.
2. **Full CRUD Operations**: Create, Read, Update, and Delete EV models, regional quarterly sales records, and uploaded documents.
3. **Role-Based Access Control (RBAC)**: `viewer`, `editor`, and `admin` roles enforced server-side via `@role_required`.
4. **AJAX / Fetch API Interactions**:
   - Live debounced search & segment filtering on `/sales-data/` (`GET /api/sales-search/`).
   - Asynchronous vehicle review & rating submission on `/sales-data/<id>/` (`POST /api/sales-data/<id>/reviews/`) with CSRF protection.
5. **File Upload & Download**: Upload PDF/CSV/Excel/DOCX reports with extension and size validation (`EVDocument`), plus download tracking.
6. **Session & Cookie Management**: Tracks session visit counters, recently viewed EV models, and custom browser cookies (`/session-info/`).

## Local Setup Instructions

1. **Activate virtual environment:**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
2. **Apply database migrations:**
   ```powershell
   .\venv\Scripts\python.exe manage.py migrate
   ```
3. **Run the automated test suite:**
   ```powershell
   .\venv\Scripts\python.exe manage.py test tracker
   ```
4. **Start the development server:**
   ```powershell
   .\venv\Scripts\python.exe manage.py runserver
   ```
5. **Open in browser:** `http://127.0.0.1:8000/`

## Project Documentation & SQL Evidence
- **Project Report, ER Diagram, Schema & 1NF–3NF Normalization:** `docs/PROJECT_REPORT.md`
- **12 DBMS SQL Queries for DB Browser for SQLite:** `docs/sql_queries.sql`
