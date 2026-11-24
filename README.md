# Duplicate-Safe Incremental Merge Diagnostics and Repair Platform

> **College Project — Phase 1 Complete**  
> A full-stack web application for detecting, diagnosing, and safely repairing duplicate order records.

---

## 🏗️ Technology Stack

| Layer      | Technology                              |
|------------|-----------------------------------------|
| Frontend   | React 18 · Vite 6 · Tailwind CSS 3     |
| Backend    | Python 3.13 · FastAPI · Uvicorn        |
| ORM        | SQLAlchemy 2                           |
| Database   | PostgreSQL 14+ (Local Dev & Testing)    |
| Migrations | Alembic                                 |
| Charts     | Recharts                               |
| Icons      | Lucide React                           |
| HTTP       | Axios                                  |

---

## 📁 Project Structure

```
duplicate-safe-merge-platform/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI route handlers
│   │   │   ├── health.py        # GET /api/v1/health
│   │   │   ├── dashboard.py     # GET /api/v1/dashboard/stats
│   │   │   ├── upload.py        # POST /api/v1/upload
│   │   │   ├── records.py       # GET /api/v1/records
│   │   │   ├── duplicates.py    # Detect + Repair endpoints
│   │   │   └── reports.py       # Reports + CSV export
│   │   ├── core/
│   │   │   ├── config.py        # Pydantic settings (env vars)
│   │   │   └── database.py      # SQLAlchemy engine + session
│   │   ├── models/              # SQLAlchemy table models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── ingestion.py     # CSV parsing + idempotent upsert
│   │   │   ├── detection.py     # Duplicate detection + diagnosis
│   │   │   └── repair.py        # Safe repair with preview
│   │   └── main.py              # FastAPI app factory
│   ├── data/
│   │   ├── samples/orders_sample.csv  # 110-row sample with duplicates
│   │   └── uploads/             # Uploaded CSV files
│   ├── requirements.txt
│   ├── .env.example
│   └── run.py                   # Uvicorn dev entry point
└── frontend/
    ├── src/
    │   ├── api/client.js         # Axios API client
    │   ├── components/
    │   │   ├── Layout.jsx        # Sidebar navigation
    │   │   └── ui/              # StatCard, StatusBadge, LoadingSpinner
    │   ├── pages/
    │   │   ├── DashboardPage.jsx
    │   │   ├── UploadPage.jsx
    │   │   ├── RecordsPage.jsx
    │   │   ├── DuplicatesPage.jsx
    │   │   ├── ReportsPage.jsx
    │   │   └── LineagePage.jsx
    │   ├── App.jsx
    │   └── main.jsx
    ├── package.json
    ├── vite.config.js
    └── tailwind.config.js
```

---

## 🚀 Quick Start (Local Development)

### Prerequisites

- Python 3.10+ and pip
- Node.js 18+ and npm

### 1. Clone / Open the Project

```bash
cd d:\duplicate-safe-merge-platform
```

### 2. Backend Setup

```bash
cd backend

# Copy env file
copy .env.example .env

# Install Python dependencies
pip install -r requirements.txt

# Start the backend server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend is now live at: **http://localhost:8000**  
Swagger docs: **http://localhost:8000/api/docs**

### 3. Frontend Setup

Open a **second terminal**:

```bash
cd frontend

# Install Node dependencies
npm install

# Start the dev server
npm run dev
```

Frontend is now live at: **http://localhost:5173**

---

## ✅ Verification Checklist

| Test                        | URL / Command                                    | Expected          |
|-----------------------------|--------------------------------------------------|-------------------|
| Backend health              | `GET http://localhost:8000/api/v1/health`        | `{"status":"ok"}` |
| Dashboard stats             | `GET http://localhost:8000/api/v1/dashboard/stats` | JSON stats      |
| Swagger UI                  | http://localhost:8000/api/docs                   | Interactive docs  |
| Frontend loads              | http://localhost:5173                            | Dashboard UI      |
| Frontend → Backend (proxy)  | Frontend calls `/api/*` → proxied to :8000       | Works via Vite    |

---

## 🗄️ Database

### Local (default) — SQLite

No setup needed. The database file is created automatically at:
```
backend/data/merge_platform.db
```

### Production — PostgreSQL

1. Create a PostgreSQL database
2. Update `backend/.env`:
   ```env
   DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
   ```
3. The app uses SQLAlchemy's `create_all()` for auto migration in dev; use Alembic for production.

---

## 📋 API Endpoints

| Method | Endpoint                            | Description                        |
|--------|-------------------------------------|------------------------------------|
| GET    | `/api/v1/health`                    | Health check                       |
| GET    | `/api/v1/dashboard/stats`           | Aggregate statistics               |
| POST   | `/api/v1/upload`                    | Upload CSV file                    |
| GET    | `/api/v1/uploads`                   | List upload sessions               |
| GET    | `/api/v1/records`                   | Paginated records list             |
| POST   | `/api/v1/duplicates/detect`         | Run duplicate detection            |
| GET    | `/api/v1/duplicates`                | List duplicate groups              |
| GET    | `/api/v1/duplicates/{id}/preview`   | Preview repair for a group         |
| POST   | `/api/v1/duplicates/repair`         | Repair specific groups             |
| POST   | `/api/v1/duplicates/repair/all`     | Repair all pending groups          |
| GET    | `/api/v1/reports/summary`           | Summary report with charts data    |
| GET    | `/api/v1/reports/lineage`           | Data lineage events                |
| GET    | `/api/v1/reports/export/records`    | Export records as CSV              |

---

## 🌐 Deployment

### Vercel (Frontend)

1. Push project to GitHub
2. Import repository in [vercel.com](https://vercel.com)
3. Set **Root Directory** to `frontend`
4. Set environment variable:
   ```
   VITE_API_BASE_URL=https://your-render-backend.onrender.com
   ```
5. Deploy

### Render (Backend)

1. Create a new **Web Service** on [render.com](https://render.com)
2. Set **Root Directory** to `backend`
3. **Build Command**: `pip install -r requirements.txt`
4. **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Set environment variables:
   ```
   DATABASE_URL=postgresql://...  (from your Render PostgreSQL)
   ALLOWED_ORIGINS=https://your-vercel-app.vercel.app
   DEBUG=false
   ```

### Render PostgreSQL

1. Create a **PostgreSQL** database on Render
2. Copy the **Internal Database URL** into your backend service's `DATABASE_URL` env var

---

## 📊 Sample CSV

A 110-row sample with intentional duplicates is included at:
```
backend/data/samples/orders_sample.csv
```

**Duplicate patterns included:**
- `ORD-001` — appears 3×: exact duplicate + field conflict (total_amount differs)
- `ORD-005` — field conflict (unit_price differs)
- `ORD-042` — field conflict (unit_price differs)
- `ORD-052` — field conflict (payment_method differs)
- `ORD-072` — field conflict (total_amount differs)
- And more...

---

## 🔑 Key Features (Phase 1)

1. **Professional dashboard** with 7 stat cards + health banner
2. **CSV upload** with drag-and-drop, idempotent ingestion, error reporting
3. **Duplicate detection** — groups by `order_id`, deterministic survivor selection
4. **Evidence-based diagnosis** — classifies as: `exact_duplicate`, `field_conflict`, `stale_duplicate`, `business_reorder`
5. **Data lineage** — every mutation logged (ingest → detect → repair)
6. **Safe repair** — preview before confirm, idempotent execution
7. **Reports** — pie/bar charts, region/category breakdowns
8. **CSV export** of any record status

---

## ⚙️ Environment Variables

| Variable               | Default                              | Description                        |
|------------------------|--------------------------------------|------------------------------------|
| `DATABASE_URL`         | `sqlite:///./data/merge_platform.db` | DB connection string               |
| `ALLOWED_ORIGINS`      | `http://localhost:5173,...`          | CORS allowed origins               |
| `DEBUG`                | `true`                               | Enable SQLAlchemy echo             |
| `MAX_UPLOAD_SIZE_MB`   | `50`                                 | Max CSV file size                  |
| `UPLOAD_DIR`           | `data/uploads`                       | Upload storage path                |

---

## 🛠️ Development Commands Reference

```bash
# Backend
pip install -r requirements.txt          # Install deps
python -m uvicorn app.main:app --reload  # Dev server (port 8000)
python run.py                            # Alternative entry point

# Frontend
npm install                              # Install deps
npm run dev                              # Dev server (port 5173)
npm run build                            # Production build → dist/
npm run preview                          # Preview production build
```
