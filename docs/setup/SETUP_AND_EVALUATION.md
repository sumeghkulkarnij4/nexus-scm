# Database Setup & ML Model Evaluation Guide

## 1. PostgreSQL Setup (Optional Production Mode)
By default, `.env.example` configures `DATABASE_URL=sqlite:///./nexus_scm.db` so evaluators can run NEXUS SCM immediately with zero external DB setup.

To run against **PostgreSQL**:
1. Create database `nexus_scm`:
   ```sql
   CREATE DATABASE nexus_scm;
   ```
2. Apply schema DDL:
   ```bash
   psql -U postgres -d nexus_scm -f database/migrations/001_initial_schema.sql
   ```
3. Set `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/nexus_scm` in `.env`.
4. Seed demo data:
   ```bash
   python -m database.seed.seed_data
   ```

## 2. Demand Forecasting Evaluation Methodology
Implemented in `ml/forecasting/forecaster.py` and `ml/evaluation/metrics.py`:
- **Chronological Split**: Missing calendar dates are filled continuously; lag (`1, 2, 3, 7, 14`) and rolling (`mean_7, std_7, mean_14`) features are computed strictly from past observations. The final 20% (14–30 days) is held out chronologically without random shuffling to prevent temporal data leakage.
- **Models Evaluated**:
  1. Seasonal Moving-Average Baseline (walk-forward 1-step)
  2. Random Forest Regressor (`n_estimators=160`, `max_depth=10`, tree-quantile 90% prediction intervals)
  3. XGBoost Regressor (`n_estimators=180`, `learning_rate=0.06`, residual 90% intervals)
- **Metrics**:
  - `MAE`: Mean Absolute Error
  - `RMSE`: Root Mean Squared Error
  - `MAPE`: Masked on non-zero actuals (`|actual| > 1e-6`), with symmetric MAPE (sMAPE) fallback when all actuals are zero.

## 3. Inventory Optimization Formulas
Implemented in `ml/inventory/optimizer.py`:
- `EOQ = sqrt((2 * Annual Demand * Ordering Cost) / Holding Cost per Unit)`
- `Safety Stock = Z * sqrt(L * sigma_d^2 + d_avg^2 * sigma_L^2)` (default `Z = 1.65` for 95% service level)
- `ROP = (Average Daily Demand * Lead Time) + Safety Stock`
