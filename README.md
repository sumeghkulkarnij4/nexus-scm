# NEXUS SCM — AI-Powered Supply Chain Optimization System

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-ML-F7931E?style=flat-square&logo=scikit-learn&logoColor=white)
![OR-Tools](https://img.shields.io/badge/Google-OR--Tools-4285F4?style=flat-square)
![License](https://img.shields.io/badge/Status-Production--Style%20Platform-14B8A6?style=flat-square)

**NEXUS SCM** is an enterprise-grade, AI-powered supply chain optimization platform built to unify demand forecasting, mathematical inventory control, multi-stop transportation routing, supplier performance management, and transparent risk monitoring into a single operational workspace.

---

## 1. Project Overview

Modern distribution networks generate fragmented signals across ERP stock ledgers, warehouse capacity logs, vendor SLAs, and freight dispatches. NEXUS SCM connects these operational layers in a full-stack web platform:

- **Frontend:** React + TypeScript + Vite + Tailwind CSS + Recharts + Framer Motion + Leaflet/OpenStreetMap
- **Backend:** FastAPI + SQLAlchemy + Pydantic + JWT Authentication (`bcrypt`)
- **ML & Optimization:** Pandas, NumPy, Scikit-Learn, XGBoost, Google OR-Tools

---

## 2. Problem Statement

Mid-to-large regional distribution businesses frequently suffer from:
1. **Static forecasting spreadsheets** that ignore seasonality, weekday spikes, and lead-time variance, causing simultaneous stockouts and overstocking.
2. **Manual reorder rules** disconnected from Economic Order Quantity (EOQ) and dynamic Safety Stock math.
3. **Unoptimized multi-drop dispatch sequences** that inflate fuel consumption and transit hours.
4. **Siloed supplier and risk visibility**, where vendor delivery slippage is discovered only after customer SLAs are breached.

---

## 3. Proposed Solution

NEXUS SCM provides an integrated decision-intelligence platform backed by a normalized 18-table relational database:
- Trains **chronological, zero-leakage ML demand forecasting models** (Seasonal Baseline, Random Forest, XGBoost) on historical outbound movements.
- Calculates **EOQ, Safety Stock, and Reorder Points (ROP)** dynamically per SKU and warehouse.
- Solves **Capacitated Vehicle Routing (CVRP)** via **Google OR-Tools** (with 2-Opt fallback) and plots routes on interactive **OpenStreetMap** tiles.
- Scores operational vulnerabilities via a **Transparent Rule-Weighted Risk Engine** and synthesizes actionable cross-module recommendations.

---

## 4. Key Features

- **Executive Dashboard:** Live database-derived KPIs (Inventory Value in `₹`, Predicted Monthly Demand, Active POs, On-Time Delivery Rate, Stockout Risk %, Supply Chain Health Score), interactive daily/weekly/monthly Demand vs Actual Sales charts, Category Distribution donut, Hub Performance bars, Critical Alerts, and Recent Activity.
- **AI Demand Forecasting:** Category/product/warehouse selection, 7–90 day horizons, chronological holdout evaluation (`MAE`, `RMSE`, zero-safe `MAPE`), 90% confidence bands, and CSV/PDF forecast exports.
- **Inventory Optimization:** Full SKU-hub ledger with EOQ, ROP, Safety Stock, days of supply, movement logging, one-click EOQ Purchase Order generation, and CRUD.
- **Warehouse Management:** 5 regional Indian hubs (`HYD-01`, `BLR-01`, `MUM-01`, `CHN-01`, `DEL-01`), live capacity utilization, hub comparison charts, and per-hub SKU/shipment inspection.
- **Supplier Management:** 20 vendors with composite SLA scoring, 6-month delivery performance trends, PO history, risk indicators, and full CRUD with delete confirmation.
- **Transportation Optimization:** Multi-stop route planner with OR-Tools optimization, initial vs optimized distance/fuel/expense/savings comparison, and Leaflet + OpenStreetMap visualization. *(Distances are estimated via Haversine × 1.22 highway factor when no external routing API is configured.)*
- **Risk Monitoring & AI Insights:** Multi-signal risk scoring with mitigation workflows and a cross-module recommendation center (`Pending`, `In Progress`, `Completed`, `Dismissed`).
- **Reports & Analytics:** Filtered previews and live-queried **CSV** & **PDF** exports for Demand Forecast, Inventory Health, Supplier Performance, Transportation Cost, and Supply Chain Risk.
- **Settings & RBAC:** JWT auth, role-based access (`admin`, `manager`, `analyst`, `viewer`), profile/password updates, dark/light theme switcher, and audit logs.

---

## 5. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide React, Leaflet & React-Leaflet |
| **Backend** | Python, FastAPI, Pydantic, SQLAlchemy, Uvicorn, `bcrypt`, `python-jose`, `fpdf2` |
| **Database** | PostgreSQL (production DDL included) & SQLite (zero-config local evaluation) |
| **ML & Optimization** | Pandas, NumPy, Scikit-Learn, XGBoost, Google OR-Tools |
| **Testing** | Pytest, FastAPI TestClient |

---

## 6. System Architecture

```text
React + TypeScript SPA (Vite / Tailwind / Recharts / Leaflet)
        │  HTTPS / REST + JWT Bearer Token
        ▼
FastAPI Application (backend/app/main.py)
  ├── Auth & RBAC         ──► JWT + bcrypt + Audit Logs
  ├── Dashboard & Reports ──► Live SQLAlchemy Aggregations + CSV/PDF Streaming
  ├── ML Forecasting      ──► ml/forecasting/forecaster.py (Chronological Split)
  ├── Inventory Engine    ──► ml/inventory/optimizer.py (EOQ / ROP / Safety Stock)
  ├── Route Optimizer     ──► backend/app/optimization/routing.py (OR-Tools CVRP)
  └── Risk & Insights     ──► ml/risk_prediction/risk_engine.py
        │
        ▼
Normalized 18-Table Relational Database (PostgreSQL / SQLite)
```

For detailed architecture notes, see [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md).

---

## 7. Project Folder Structure

```text
NEXUS SCM/
├── frontend/                     # React + TypeScript + Vite SPA
│   ├── src/
│   │   ├── components/           # UI primitives, Motion wrappers, ChartTheme
│   │   ├── hooks/                # Auth & Theme providers
│   │   ├── layouts/              # Collapsible sidebar & top bar AppShell
│   │   ├── pages/                # All 11 application views
│   │   ├── services/             # Typed API client & file downloader
│   │   └── utils/                # INR, number, and DD MMM YYYY formatters
│   ├── package.json
│   └── vite.config.ts
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI REST routers (/api/*)
│   │   ├── core/                 # Settings, JWT security, RBAC
│   │   ├── database/             # SQLAlchemy engine & session
│   │   ├── models/               # 18 normalized ORM models
│   │   ├── optimization/         # OR-Tools CVRP route solver
│   │   ├── schemas/              # Pydantic validation schemas
│   │   └── services/             # Audit & notification helpers
│   └── tests/                    # Automated Pytest suite
├── ml/
│   ├── forecasting/              # Baseline, Random Forest & XGBoost pipelines
│   ├── inventory/                # EOQ, ROP, Safety Stock math
│   ├── risk_prediction/          # Transparent Rule-Weighted Risk Engine
│   └── evaluation/               # MAE, RMSE, zero-safe MAPE
├── database/
│   ├── migrations/               # PostgreSQL DDL (001_initial_schema.sql)
│   └── seed/                     # Deterministic Indian-context demo seeder
├── docs/                         # Architecture, API reference, setup guides
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 8. Installation Instructions

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and **npm**
- *(Optional)* **PostgreSQL 15+** for production database mode

### Clone the Repository
```bash
git clone https://github.com/sumeghkulkarnij4/nexus-scm.git
cd nexus-scm
```

---

## 9. Backend Setup

```powershell
# Create and activate virtual environment
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1

# Install Python & ML dependencies
pip install -r requirements.txt

# Configure environment variables
Copy-Item .env.example .env

# Seed realistic Indian-context demo data (105 SKUs, 5 hubs, 20 suppliers, 150 inventory records)
python -m database.seed.seed_data

# Start FastAPI server
uvicorn backend.app.main:app --reload --port 8000
```

Interactive OpenAPI documentation is available at `http://localhost:8000/docs`.

---

## 10. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

For a production bundle check:
```powershell
npm run build
```

---

## 11. Database Configuration

- **Zero-Config Local Evaluation (Default):** `.env.example` sets `DATABASE_URL=sqlite:///./nexus_scm.db`. On startup, FastAPI automatically initializes tables and seeds demo data if empty.
- **PostgreSQL Mode:**
  1. Create a PostgreSQL database `nexus_scm`.
  2. Apply [database/migrations/001_initial_schema.sql](database/migrations/001_initial_schema.sql).
  3. Update `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/nexus_scm` in `.env`.
  4. Run `python -m database.seed.seed_data`.

---

## 12. ML Model Execution & Testing

- **Interactive Execution:** Navigate to **Demand Forecasting** (`/forecasting`), select a SKU, warehouse, horizon (`7–90` days), and model (`Auto Best`, `Random Forest`, `XGBoost`, or `Baseline`), and click **Generate Forecast**.
- **Automated Verification Suite:**
  ```powershell
  .\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_nexus_scm.py -v
  ```
  Covers EOQ/ROP math, zero-safe MAPE, chronological ML forecasting without data leakage, OR-Tools route optimization, live DB-derived dashboard metrics, CRUD flows, and CSV/PDF exports.

---

## 13. API Documentation

See [docs/api/API_REFERENCE.md](docs/api/API_REFERENCE.md) for the complete endpoint table, or explore live Swagger UI at `http://localhost:8000/docs` while the backend is running.

---

## 14. Demo Login Instructions

All seeded records are clearly labeled **DEMO DATA**. Use the quick-fill buttons on the login page or enter any of the following credentials:

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@nexus-scm.in` | `NexusDemo@2026` |
| **Manager** | `manager@nexus-scm.in` | `NexusDemo@2026` |
| **Analyst** | `analyst@nexus-scm.in` | `NexusDemo@2026` |

---

## 15. Screenshots

> Screenshots can be captured locally after running `uvicorn backend.app.main:app --port 8000` and `npm run dev` on `http://localhost:5173`:
> - Executive Overview Dashboard (Dark & Light Themes)
> - AI Demand Forecasting Pipeline & Holdout Validation Charts
> - Inventory EOQ/ROP Optimization Console
> - Transportation Optimization & OpenStreetMap Route Visualizer

---

## 16. Future Enhancements

- Live GPS & traffic matrix API integration (OSRM / Google Maps Distance Matrix) for real-time ETA adjustments.
- Automated scheduled retraining jobs with drift detection alerts.
- Multi-echelon inventory transfer optimization across regional hubs.
- ERP / EDI webhook connectors for automated Purchase Order dispatch.

---

## 17. Contributors

- **Sumegh Kulkarni** — Project Author & Full-Stack / AI Systems Engineer ([@sumeghkulkarnij4](https://github.com/sumeghkulkarnij4))
