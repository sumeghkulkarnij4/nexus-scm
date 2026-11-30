# NEXUS SCM — API Reference

Base URL: `http://localhost:8000/api` (Interactive OpenAPI docs available at `/docs`)

| Module | Method & Endpoint | Description |
|---|---|---|
| Health | `GET /api/health` | Service health check |
| Auth | `POST /api/auth/login` | Authenticate & issue JWT bearer token |
| Auth | `POST /api/auth/register` | Register new analyst user |
| Auth | `GET /api/auth/me` | Current user profile & organization |
| Auth | `PUT /api/auth/profile` | Update profile or change password |
| Auth | `GET /api/auth/audit-logs` | Recent security & operational audit events |
| Dashboard | `GET /api/dashboard/summary` | Live KPIs, charts, alerts, and recommendations |
| Dashboard | `GET /api/dashboard/search` | Global search across SKUs, warehouses, suppliers, shipments |
| Forecasting | `GET /api/forecasting/options` | Categories, products, and warehouses |
| Forecasting | `POST /api/forecasting/run` | Execute ML forecasting pipeline & persist result |
| Forecasting | `GET /api/forecasting/history` | List persisted forecasts |
| Forecasting | `GET /api/forecasting/{id}/export` | Download CSV or PDF forecast report |
| Inventory | `GET /api/inventory` | Paginated, filtered, sortable inventory records |
| Inventory | `POST /api/inventory` | Create inventory record with EOQ/ROP calculation |
| Inventory | `PUT /api/inventory/{id}` | Update stock/demand/lead-time & recalculate policies |
| Inventory | `POST /api/inventory/{id}/movements` | Record INBOUND / OUTBOUND / ADJUSTMENT |
| Inventory | `POST /api/inventory/{id}/reorder` | Generate EOQ Purchase Order |
| Warehouses | `GET /api/warehouses` | List hubs with live utilization & valuation |
| Warehouses | `GET /api/warehouses/{id}` | Detailed hub inventory & shipments |
| Suppliers | `GET /api/suppliers` | Filterable supplier scorecard |
| Suppliers | `GET /api/suppliers/{id}` | Supplier detail, 6-month trend, PO history |
| Suppliers | `POST/PUT/DELETE /api/suppliers` | Create, update, or remove supplier |
| Transportation | `GET /api/transportation/overview` | Hubs, fleet vehicles, saved routes, shipments |
| Transportation | `POST /api/transportation/optimize` | Run OR-Tools CVRP route optimization |
| Risks | `GET /api/risks` | List risk events & severity/category summary |
| Risks | `POST /api/risks/recalculate` | Re-run transparent risk scoring engine |
| Insights | `GET /api/insights` | Cross-module AI recommendations |
| Insights | `POST /api/insights/refresh` | Synthesize fresh insights from live DB |
| Reports | `GET /api/reports/preview` | Filtered report table preview |
| Reports | `GET /api/reports/export` | Download CSV or PDF report |
