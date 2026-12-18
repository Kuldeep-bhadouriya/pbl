# AI-Driven Wastage Reduction Model — Complete Project Report

**Department:** Department of Computer Science & Engineering  
**Project Title:** AI-Driven Wastage Reduction Model  
**Supervisor:** Mrs. Sonam Singh  

**Submitted By:**
- Khushi Saxena (`0905CS241137`)
- Khushi Vishwakarma (`0905CS241138`)
- Kuldeep Bhadauriya (`0905CS241148`)
- Manshi Tiwari (`0905CS241164`)
- Om Singh Tomar (`0905CS241184` / `0905CS241180`)

**Source Documents:**
- Synopsis: `project report 1(5th sem).docx`
- Software Requirements Specification (SRS): `Second Report.docx`

---

## 1. Abstract & Problem Statement

### 1.1 Abstract
Resource wastage is a major challenge across industries, agriculture, retail, food management, and households. The **AI-Driven Wastage Reduction Model** applies Machine Learning and Data Analytics to analyze historical consumption records, forecast future resource wastage, identify high-loss hotspots, and generate actionable optimization recommendations. By combining predictive modeling with an interactive web dashboard, the system helps organizations lower operational costs and adopt more sustainable resource management practices.

### 1.2 Problem Statement
Many organizations lack accessible, intelligent systems capable of studying consumption trends, detecting inefficiencies, and forecasting future wastage before losses occur. Excessive ordering, prolonged storage durations, and suboptimal environmental conditions (such as storage temperature drift) lead to avoidable financial loss and environmental waste.

### 1.3 Objectives
1. Develop an AI-based wastage prediction and reduction web application.
2. Analyze historical resource consumption and wastage patterns across sectors (`Food`, `Retail`, `Energy`, `Manufacturing`).
3. Train and compare multiple Machine Learning regression models (`Linear Regression`, `Decision Tree`, `Random Forest`) to predict future wastage accurately.
4. Generate actionable, sector-aware recommendations and estimated cost-savings metrics.
5. Provide role-based access (`Admin`, `Industry/User`, `Management`), interactive dashboard visualizations, CSV ingestion, and downloadable reports.

---

## 2. System Architecture & Technology Stack

The system is implemented as a unified Python Flask web application paired with a `scikit-learn` ML pipeline and a responsive Bootstrap 5 + Chart.js frontend.

```mermaid
flowchart LR
    U["Admin / Industry User / Management"] --> UI["Bootstrap 5 + Chart.js UI"]
    UI --> FLASK["Flask Web Server (app.py)"]
    FLASK --> AUTH["Flask-Login & Role RBAC (auth/)"]
    FLASK --> SVC["Ingestion & Analytics Service (services/)"]
    SVC --> DB[("SQLite / PostgreSQL via SQLAlchemy")]
    FLASK --> ML["Scikit-Learn Pipeline (ml/saved_model.pkl)"]
    ML --> REC["Recommendation Engine (ml/recommender.py)"]
    REC --> FLASK
```

### Technology Stack
| Layer | Technologies Used |
| :--- | :--- |
| **Language & Runtime** | Python (`3.14.3` verified in `.venv`) |
| **Web Framework** | Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug Security |
| **Machine Learning & Data** | `scikit-learn`, `pandas`, `numpy`, `joblib` |
| **Database** | SQLite (`wastage.db` locally) with `DATABASE_URL` support for PostgreSQL in cloud hosting |
| **Frontend UI & Charts** | HTML5, CSS3, Bootstrap `5.3.3` (CDN), Chart.js `4.4.4` (CDN) |
| **Testing & Server** | `pytest`, `gunicorn` |

---

## 3. Project Directory Structure

```text
d:\PBL\
├── app.py                          # Flask app factory, error handlers (403/404/500), /health, /dashboard
├── config.py                       # Environment config & DATABASE_URL normalization
├── requirements.txt                # Python dependencies
├── wastage.db                      # Local SQLite database (auto-created & seeded on startup)
├── auth/
│   ├── decorators.py               # @role_required(...) RBAC decorator
│   └── routes.py                   # /login, /register, /logout, /admin/users
├── data/
│   ├── generate_sample_data.py     # Reproducible multi-sector dataset generator
│   ├── sample_wastage.csv          # 800-row training & seed dataset
│   └── demo_upload.csv             # 10-row CSV ready for live demo uploads
├── ml/
│   ├── features.py                 # Shared feature validation & preparation (training + inference)
│   ├── train_model.py              # Trains & compares LR, Decision Tree, Random Forest
│   ├── recommender.py              # Inference, risk classification, savings & optimization tips
│   ├── saved_model.pkl             # Persisted winning scikit-learn Pipeline
│   └── model_metrics.json          # Saved evaluation metrics (MAE, RMSE, R²)
├── models/
│   └── db_models.py                # SQLAlchemy models (User, WastageRecord, PredictionHistory) & seeding
├── routes/
│   └── wastage.py                  # /upload, /download-template, /predict, /api/predict, /api/summary, /reports, /export/csv
├── services/
│   └── wastage_service.py          # CSV ingestion, record validation, analytics aggregation, CSV export
├── static/
│   ├── css/style.css               # KPI card styling, chart wrappers, print-friendly report rules
│   └── js/charts.js                # Live sector/day filtering & Chart.js rendering
├── templates/
│   ├── base.html                   # Shared responsive navbar & layout
│   ├── login.html                  # Sign-in form + demo account reference
│   ├── register.html               # Account registration (user / management)
│   ├── admin_users.html            # Admin role management table
│   ├── dashboard.html              # KPIs, 3 Chart.js charts, hotspot table, ML comparison table
│   ├── upload.html                 # Bulk CSV uploader & single-entry form
│   ├── predict.html                # AI forecast simulator, scenario presets & mini split chart
│   ├── reports.html                # Searchable records & AI prediction reports + CSV/Print export
│   └── errors/                     # Custom 403, 404, and 500 HTML error pages
└── tests/
    ├── test_ml_pipeline.py         # Training & prediction pipeline tests
    ├── test_auth_and_db.py         # Seeding, password hashing, login/register & RBAC tests
    ├── test_api_and_ingestion.py   # CSV upload, manual logging, /api/predict, /api/summary & export tests
    ├── test_ui_and_dashboard.py    # Dashboard charts, static assets, predictor & error page tests
    └── test_e2e_phase5.py          # Full viva walkthrough & edge-case validation tests
```

---

## 4. Machine Learning Pipeline & Model Evaluation

### 4.1 Dataset & Features
The dataset generator (`data/generate_sample_data.py`) produces `800` records across 4 sectors (`Food`, `Retail`, `Energy`, `Manufacturing`) and 10 resource items:
- **Food:** `Fresh Vegetables`, `Dairy Products`, `Bakery Items`
- **Retail:** `Packaged Snacks`, `Apparel Stock`, `Personal Care`
- **Energy:** `HVAC Electricity (kWh)`, `Lighting Power (kWh)`
- **Manufacturing:** `Raw Steel Sheets`, `Packaging Film`

**Input Features (`ml/features.py`):**
- **Categorical (`OneHotEncoder(handle_unknown="ignore")`):** `sector`, `item_name`, `day_of_week` (extracted from `date`)
- **Numeric (`StandardScaler()`):** `quantity_supplied`, `storage_days`, `temperature_c`, `unit_cost`
- **Target Variable:** `quantity_wasted`

### 4.2 Model Comparison Results
Using an 80/20 train-test split (`640` training rows / `160` test rows, `random_state=42`), `ml/train_model.py` evaluated all three candidate algorithms:

| Algorithm | MAE | RMSE | R² Score | Status |
| :--- | :---: | :---: | :---: | :--- |
| Linear Regression | `14.651` | `18.521` | `0.8854` | Evaluated |
| Decision Tree (`max_depth=8`) | `11.988` | `17.811` | `0.8940` | Evaluated |
| **Random Forest (`n_estimators=120`)** | **`10.861`** | **`16.031`** | **`0.9141`** | **Selected Best Model** |

The winning `Pipeline` (`ColumnTransformer` + `RandomForestRegressor`) is serialized to `ml/saved_model.pkl`, and metrics are stored in `ml/model_metrics.json`.

### 4.3 Recommendation & Risk Engine (`ml/recommender.py`)
For each prediction request, `predict_wastage()` computes:
- `predicted_waste` (clamped between `0` and `quantity_supplied`) and `predicted_used`
- `wastage_pct = (predicted_waste / quantity_supplied) * 100`
- `risk_level`:
  - **Low:** `< 10%`
  - **Medium:** `10%` to `< 18%`
  - **High:** `>= 18%`
- `estimated_cost_loss = predicted_waste * unit_cost`
- `potential_savings = estimated_cost_loss * 0.65`
- **Actionable Tips:** Suggests batch size reductions when `wastage_pct >= 10%`, enforces FIFO rotation when `storage_days` exceeds sector guidelines (`Food`: 3 days, `Retail`: 21 days, `Manufacturing`: 14 days), checks cold-chain temperature for perishable `Food` (`> 10.0°C`), HVAC load optimization for `Energy` (`> 28.0°C`), calibration checks for `Manufacturing` (`>= 12%`), and flags high financial losses (`> 500`).

---

## 5. Database Design & Role-Based Access Control

### 5.1 Database Tables (`models/db_models.py`)
1. **`users` (`User`):** `id`, `name`, `email` (unique), `password_hash` (Werkzeug), `role` (`admin`, `user`, `management`), `created_at`.
2. **`wastage_records` (`WastageRecord`):** `id`, `user_id`, `record_date`, `sector`, `item_name`, `quantity_supplied`, `quantity_used`, `quantity_wasted`, `storage_days`, `temperature_c`, `unit_cost`, `wastage_pct`, `cost_loss`, `created_at`.
3. **`prediction_history` (`PredictionHistory`):** `id`, `user_id`, `created_at`, `sector`, `item_name`, `quantity_supplied`, `storage_days`, `temperature_c`, `unit_cost`, `predicted_waste`, `wastage_pct`, `risk_level`, `estimated_cost_loss`, `potential_savings`, `recommendations_json`.

### 5.2 Seeded Demo Accounts
On startup, `seed_demo_data()` idempotently populates 3 role accounts, 200 historical records, and 3 sample AI predictions:

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@wastage.local` | `Admin@123` | Full access + User Role Management (`/admin/users`) |
| **Industry / User** | `user@wastage.local` | `User@123` | Upload CSV, log records, run AI predictions, view & export reports |
| **Management** | `management@wastage.local` | `Manage@123` | Read-only access to Dashboard, `/api/summary`, Reports, and CSV export |

---

## 6. Routes & API Reference

| Route | Methods | Access | Description |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | Public | Redirects to `/dashboard` (authenticated) or `/login` |
| `/health` | `GET` | Public | Health check returning `{"status": "ok"}` |
| `/login`, `/register`, `/logout` | `GET`, `POST` | Public / Auth | Session authentication and account registration |
| `/admin/users` | `GET`, `POST` | `admin` | View registered users and update user roles |
| `/dashboard` | `GET` | Authenticated | Interactive KPI & Chart.js dashboard + ML metrics table |
| `/upload` | `GET`, `POST` | `admin`, `user` | Bulk CSV ingestion and manual single-record form |
| `/download-template` | `GET` | Authenticated | Downloads `wastage_template.csv` |
| `/predict` | `GET`, `POST` | `admin`, `user` | Interactive forecast simulator with 1-click presets |
| `/api/predict` | `POST` | `admin`, `user` | JSON prediction endpoint persisting to `PredictionHistory` |
| `/api/summary` | `GET` | Authenticated | JSON KPIs, trend, sector breakdown, and top items (`?sector=&days=`) |
| `/reports` | `GET` | Authenticated | Filterable, searchable historical & prediction tables + Print view |
| `/export/csv` | `GET` | Authenticated | Downloads filtered wastage records as CSV |

---

## 7. Verification & Test Results

All automated tests were run using the project virtual environment:

```powershell
d:\PBL\.venv\Scripts\python.exe -m pytest -v
```

**Observed Result:** **`11 passed in 13.72s`** across 5 test modules:
- `tests/test_ml_pipeline.py` (1 test): Model training, `R² > 0.7` validation, `saved_model.pkl` persistence, and bounded prediction output.
- `tests/test_auth_and_db.py` (3 tests): Idempotent seeding, registration/login/logout & password hashing, and RBAC enforcement (`403` for unauthorized roles).
- `tests/test_api_and_ingestion.py` (3 tests): Valid/invalid CSV uploads, manual record entry, `/api/predict`, `/api/summary` filtering, `/reports`, `/export/csv`, and `management` read-only enforcement.
- `tests/test_ui_and_dashboard.py` (2 tests): Chart.js canvases, static CSS/JS assets, model comparison table rendering, `/predict` HTML output, and custom `403`/`404` pages.
- `tests/test_e2e_phase5.py` (2 tests): Full end-to-end viva flow using `data/demo_upload.csv`, `/health`, invalid quantity guards (`quantity_used > quantity_supplied`), empty CSV rejection, and unseen category prediction handling.

---

## 8. Setup, Run & Deployment Guide

### 8.1 Run Locally (Windows)
```powershell
cd d:\PBL
.\.venv\Scripts\python.exe app.py
```
Open **`http://127.0.0.1:5000`** in a browser.

*(Optional)* Re-generate sample data or retrain the ML model:
```powershell
.\.venv\Scripts\python.exe -m data.generate_sample_data
.\.venv\Scripts\python.exe -m ml.train_model
```

### 8.2 Live Viva Demo Flow
1. Log in as **`user@wastage.local`** (`User@123`).
2. Open **Dashboard** to demonstrate live Sector/Window filtering, Chart.js graphs, and ML model accuracy (`Random Forest`, `R² = 0.9141`).
3. Open **Upload / Log** and upload `data/demo_upload.csv` (`10` records) to show live KPI updates.
4. Open **AI Predictor**, click **High-Risk Food** (or enter custom numbers), and run **Predict Wastage & Generate Tips**.
5. Open **Reports** to search records, inspect recommendations, download CSV, or Print/Save as PDF.
6. Log in as **`admin@wastage.local`** (`Admin@123`) to show **Users** role management, or **`management@wastage.local`** (`Manage@123`) to show read-only analytics access.

### 8.3 Easy Cloud Deployment Options
- **PythonAnywhere (Simplest):** Clone the GitHub repo, create a virtualenv, install `requirements.txt`, run `python -m ml.train_model` once, and point the Web App WSGI config to `app.py` (`app`). SQLite (`wastage.db`) persists directly on disk.
- **Render.com + Neon PostgreSQL:** Set `SECRET_KEY` and `DATABASE_URL` (PostgreSQL connection string) in Render environment variables, and use `gunicorn app:app` as the start command.
