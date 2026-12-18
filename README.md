# AI-Driven Wastage Reduction Model

A Flask + `scikit-learn` web application that analyzes historical resource consumption, predicts future wastage across multiple sectors, classifies risk levels, and generates actionable cost-saving recommendations through an interactive dashboard.

---

## Key Features

- **Interactive Analytics Dashboard (`/dashboard`):** Live KPI summary cards, Chart.js visualizations (wastage trends, sector breakdowns, top wastage items), and an ML model comparison table with dynamic sector and time-window filtering via `/api/summary`.
- **AI Wastage Predictor (`/predict` & `/api/predict`):** Forecasts `predicted_waste`, `wastage_pct`, `risk_level` (`Low`, `Medium`, `High`), `estimated_cost_loss`, and `potential_savings`, along with sector-specific optimization tips (`ml/recommender.py`).
- **Bulk CSV Ingestion & Manual Logging (`/upload`):** Upload CSV datasets (with a downloadable schema template at `/download-template` or sample `data/demo_upload.csv`) or log individual consumption records manually.
- **Filterable Reports & Exports (`/reports` & `/export/csv`):** Searchable historical records and AI prediction logs with CSV download and print-friendly styling.
- **Role-Based Access Control (`auth/`):** Session-based authentication using `Flask-Login` with three roles (`admin`, `user`, `management`) and an admin user-management panel (`/admin/users`).

---

## Tech Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug
- **Machine Learning:** `scikit-learn`, `pandas`, `numpy`, `joblib`
- **Database:** SQLite (`wastage.db` locally) with `DATABASE_URL` support for PostgreSQL (`postgres://` normalized to `postgresql://`)
- **Frontend:** HTML5, CSS3, Bootstrap 5, Chart.js
- **Testing & Deployment:** `pytest`, `gunicorn`

---

## Project Structure

```text
.
├── app.py                      # Flask app factory, error handlers (403/404/500), /health, /dashboard
├── config.py                   # Environment config & DATABASE_URL normalization
├── requirements.txt            # Python dependencies
├── auth/
│   ├── decorators.py           # @role_required(...) RBAC decorator
│   └── routes.py               # /login, /register, /logout, /admin/users
├── data/
│   ├── generate_sample_data.py # Multi-sector synthetic dataset generator (800 rows)
│   ├── sample_wastage.csv      # Training and startup seed dataset
│   └── demo_upload.csv         # 10-row sample CSV for demo uploads
├── ml/
│   ├── features.py             # Shared feature engineering & validation
│   ├── train_model.py          # Trains & compares Linear Regression, Decision Tree, Random Forest
│   ├── recommender.py          # Inference, risk classification, savings & optimization tips
│   ├── saved_model.pkl         # Serialized best scikit-learn pipeline
│   └── model_metrics.json      # Evaluation metrics (MAE, RMSE, R²)
├── models/
│   └── db_models.py            # SQLAlchemy models (User, WastageRecord, PredictionHistory) & seeding
├── routes/
│   └── wastage.py              # Upload, template download, predict, API, reports & CSV export routes
├── services/
│   └── wastage_service.py      # CSV ingestion, validation, analytics aggregation & CSV export
├── static/
│   ├── css/style.css           # Custom dashboard & print styles
│   └── js/charts.js            # Chart.js rendering and live filter handlers
├── templates/                  # Jinja2 HTML templates (dashboard, upload, predict, reports, auth, errors)
└── tests/                      # pytest test suite (ML, auth/DB, API/ingestion, UI, E2E)
```

---

## Machine Learning Pipeline

The pipeline (`ml/train_model.py`) trains and evaluates three regression models on an 80/20 split of `data/sample_wastage.csv` (`800` total rows: `640` train / `160` test) across four sectors (`Food`, `Retail`, `Energy`, `Manufacturing`):

| Model | MAE | RMSE | R² Score | Status |
| :--- | :---: | :---: | :---: | :--- |
| Linear Regression | `14.651` | `18.521` | `0.8854` | Evaluated |
| Decision Tree | `11.988` | `17.811` | `0.8940` | Evaluated |
| **Random Forest** | **`10.861`** | **`16.031`** | **`0.9141`** | **Best Model (`saved_model.pkl`)** |

---

## Getting Started

### 1. Create a Virtual Environment & Install Dependencies

```bash
python -m venv .venv
```

Activate the environment and install dependencies:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

### 2. Run the Application

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser. On first startup, `wastage.db` is created and seeded automatically with sample records, predictions, and demo accounts.

*(Optional)* Regenerate sample data or retrain the ML model:

```bash
python -m data.generate_sample_data
python -m ml.train_model
```

---

## Demo Accounts

| Role | Email | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@wastage.local` | `Admin@123` | Full access + user role management (`/admin/users`) |
| **Industry / User** | `user@wastage.local` | `User@123` | Upload CSV, log records, run predictions, view & export reports |
| **Management** | `management@wastage.local` | `Manage@123` | Read-only access to dashboard, `/api/summary`, reports & CSV export |

---

## Routes & API Overview

| Route | Methods | Access | Description |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | Public | Redirects to `/dashboard` (if signed in) or `/login` |
| `/health` | `GET` | Public | Health check (`{"status": "ok"}`) |
| `/login`, `/register`, `/logout` | `GET`, `POST` | Public / Auth | Authentication & account registration (`user` / `management`) |
| `/admin/users` | `GET`, `POST` | `admin` | Manage registered user roles |
| `/dashboard` | `GET` | Authenticated | Interactive KPIs, charts & ML metrics table |
| `/upload` | `GET`, `POST` | `admin`, `user` | Bulk CSV upload & manual record entry |
| `/download-template` | `GET` | Authenticated | Download `wastage_template.csv` |
| `/predict` | `GET`, `POST` | `admin`, `user` | Interactive AI wastage predictor |
| `/api/predict` | `POST` | `admin`, `user` | JSON prediction endpoint (saves to `PredictionHistory`) |
| `/api/summary` | `GET` | Authenticated | JSON analytics summary (`?sector=&days=`) |
| `/reports` | `GET` | Authenticated | Historical records & prediction logs |
| `/export/csv` | `GET` | Authenticated | Download filtered wastage records as CSV |

---

## Running Tests

```bash
python -m pytest -v
```

---

## Configuration & Deployment

- `SECRET_KEY`: Flask session secret key (set in production; defaults to a development key in `config.py`).
- `DATABASE_URL`: SQLAlchemy database URI (defaults to local `sqlite:///wastage.db`).
- For production WSGI servers (e.g., Render), run with `gunicorn app:app`.

---

## Project Report

For full academic documentation, system diagrams, and viva walkthrough notes, see [PROJECT_REPORT.md](PROJECT_REPORT.md).
