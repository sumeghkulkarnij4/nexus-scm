# NEXUS SCM — System Architecture

## 1. Overview
NEXUS SCM is an enterprise supply chain optimization platform combining a React/TypeScript SPA, a FastAPI REST API, a normalized relational database, a Python ML demand forecasting pipeline, mathematical inventory optimization, OR-Tools/graph vehicle routing, and a transparent supply chain risk engine.

## 2. Directory Layout
```text
NEXUS SCM/
├── frontend/                 # React 18 + TypeScript + Vite + Tailwind CSS + Recharts + Leaflet
│   └── src/
│       ├── components/       # Reusable UI primitives, modals, tables, drawers
│       ├── pages/            # 11 full-featured application views
│       ├── layouts/          # AppShell with collapsible sidebar & top bar
│       ├── hooks/            # Auth, theme, debounced search, pagination hooks
│       ├── services/         # Typed API client & auth token management
│       ├── charts/           # Recharts visualizations
│       ├── types/            # TypeScript domain interfaces
│       └── utils/            # INR formatting, DD MMM YYYY dates, CSV helpers
├── backend/
│   └── app/
│       ├── api/              # Versioned REST endpoints (/api/*)
│       ├── core/             # Config, JWT security, RBAC, password hashing
│       ├── database/         # SQLAlchemy engine, session, declarative Base
│       ├── models/           # 18 normalized ORM tables
│       ├── schemas/          # Pydantic request/response contracts
│       ├── services/         # Business logic, dashboard aggregation, report generation
│       ├── ml/               # Integration wrappers for ml/ pipelines
│       └── optimization/     # Integration wrappers for routing & inventory math
├── ml/
│   ├── forecasting/          # Time-series baseline, Random Forest, XGBoost pipelines
│   ├── inventory/            # EOQ, ROP, Safety Stock, health & ABC-risk calculations
│   ├── risk_prediction/      # Transparent weighted & feature-scored risk engine
│   └── evaluation/           # Time-based split, MAE, RMSE, masked MAPE
├── database/
│   ├── migrations/           # PostgreSQL DDL & schema migration scripts
│   └── seed/                 # Deterministic realistic Indian-context demo seeder
└── docs/
    ├── architecture/         # Architecture & data flow specs
    ├── api/                  # API endpoint reference
    └── setup/                # Setup, PostgreSQL & evaluation guide
```

## 3. Data & Execution Flow
1. **Authentication & RBAC**: JWT bearer tokens signed with HS256; passwords hashed with `pbkdf2_sha256` / `bcrypt`. Organization-scoped queries isolate tenant context.
2. **ML Demand Forecasting**: Extracts historical daily `inventory_movements` (`OUTBOUND` sales) + synthetic seasonal baseline per SKU/warehouse, constructs lag and rolling features strictly from past timestamps (time-ordered train/test split), trains Baseline + Random Forest (+ XGBoost when available), evaluates MAE/RMSE/MAPE, and persists results to `demand_forecasts`.
3. **Inventory Optimization**: Computes `EOQ = sqrt((2 * D * S) / H)`, `Safety Stock`, and `ROP = d_avg * L + SS` dynamically from product demand, lead time, and cost parameters.
4. **Transportation Optimization**: Solves multi-stop vehicle routing using Google OR-Tools CVRP/TSP solver (with nearest-neighbor + 2-opt fallback), computes Haversine road-adjusted distance estimates, fuel consumption, INR cost, and baseline savings, and plots waypoints on OpenStreetMap via Leaflet.
5. **Reporting**: Streams dynamically compiled CSV and PDF reports directly from persisted database records.
