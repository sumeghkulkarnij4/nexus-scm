-- NEXUS SCM Initial PostgreSQL Schema Migration (001)
-- Normalized 18-table relational schema with indexes and foreign keys

CREATE TABLE IF NOT EXISTS organizations (
    id SERIAL PRIMARY KEY,
    code VARCHAR(32) UNIQUE NOT NULL,
    name VARCHAR(160) NOT NULL,
    industry VARCHAR(80) NOT NULL DEFAULT 'Omni-Channel Retail & Distribution',
    headquarters VARCHAR(120) NOT NULL DEFAULT 'Hyderabad, Telangana',
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    service_level_target DOUBLE PRECISION NOT NULL DEFAULT 0.95,
    is_demo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(160) UNIQUE NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'manager',
    job_title VARCHAR(100) NOT NULL DEFAULT 'Supply Chain Manager',
    phone VARCHAR(30),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) UNIQUE NOT NULL,
    code VARCHAR(20) UNIQUE NOT NULL,
    description TEXT,
    holding_cost_rate DOUBLE PRECISION NOT NULL DEFAULT 0.18,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS warehouses (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(32) UNIQUE NOT NULL,
    name VARCHAR(160) NOT NULL,
    city VARCHAR(80) NOT NULL,
    state VARCHAR(80) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    total_capacity_units INTEGER NOT NULL,
    manager_name VARCHAR(120) NOT NULL,
    contact_phone VARCHAR(30) NOT NULL,
    performance_score DOUBLE PRECISION NOT NULL DEFAULT 91.0,
    operating_cost_per_day DOUBLE PRECISION NOT NULL DEFAULT 45000.0,
    is_demo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS suppliers (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(32) UNIQUE NOT NULL,
    name VARCHAR(160) NOT NULL,
    city VARCHAR(80) NOT NULL,
    state VARCHAR(80) NOT NULL,
    contact_name VARCHAR(120) NOT NULL,
    contact_email VARCHAR(160) NOT NULL,
    contact_phone VARCHAR(30) NOT NULL,
    categories_supplied VARCHAR(255) NOT NULL,
    avg_delivery_days DOUBLE PRECISION NOT NULL DEFAULT 5.0,
    lead_time_std_days DOUBLE PRECISION NOT NULL DEFAULT 1.2,
    on_time_delivery_rate DOUBLE PRECISION NOT NULL DEFAULT 93.5,
    order_fulfillment_rate DOUBLE PRECISION NOT NULL DEFAULT 95.0,
    quality_rating DOUBLE PRECISION NOT NULL DEFAULT 4.4,
    risk_score DOUBLE PRECISION NOT NULL DEFAULT 22.0,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    is_demo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    sku VARCHAR(40) UNIQUE NOT NULL,
    name VARCHAR(180) NOT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    primary_supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    unit_cost_inr DOUBLE PRECISION NOT NULL,
    selling_price_inr DOUBLE PRECISION NOT NULL,
    ordering_cost_inr DOUBLE PRECISION NOT NULL DEFAULT 1200.0,
    holding_cost_per_unit_inr DOUBLE PRECISION NOT NULL DEFAULT 120.0,
    weight_kg DOUBLE PRECISION NOT NULL DEFAULT 1.5,
    lead_time_days INTEGER NOT NULL DEFAULT 5,
    abc_class VARCHAR(4) NOT NULL DEFAULT 'B',
    is_demo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS inventory (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    warehouse_id INTEGER NOT NULL REFERENCES warehouses(id) ON DELETE CASCADE,
    available_stock INTEGER NOT NULL DEFAULT 0,
    reserved_stock INTEGER NOT NULL DEFAULT 0,
    avg_daily_demand DOUBLE PRECISION NOT NULL DEFAULT 10.0,
    demand_std_dev DOUBLE PRECISION NOT NULL DEFAULT 2.5,
    safety_stock INTEGER NOT NULL DEFAULT 20,
    reorder_point INTEGER NOT NULL DEFAULT 70,
    eoq INTEGER NOT NULL DEFAULT 150,
    max_stock_level INTEGER NOT NULL DEFAULT 500,
    status VARCHAR(32) NOT NULL DEFAULT 'In Stock',
    last_restocked_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_inventory_product_warehouse UNIQUE (product_id, warehouse_id)
);

CREATE TABLE IF NOT EXISTS inventory_movements (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    inventory_id INTEGER NOT NULL REFERENCES inventory(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    warehouse_id INTEGER NOT NULL REFERENCES warehouses(id) ON DELETE CASCADE,
    movement_type VARCHAR(24) NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price_inr DOUBLE PRECISION,
    reference_code VARCHAR(64),
    notes VARCHAR(255),
    movement_date DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    po_number VARCHAR(40) UNIQUE NOT NULL,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE RESTRICT,
    warehouse_id INTEGER NOT NULL REFERENCES warehouses(id) ON DELETE RESTRICT,
    status VARCHAR(32) NOT NULL DEFAULT 'Ordered',
    order_date DATE NOT NULL,
    expected_delivery_date DATE NOT NULL,
    actual_delivery_date DATE,
    total_amount_inr DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS purchase_order_items (
    id SERIAL PRIMARY KEY,
    purchase_order_id INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL,
    unit_cost_inr DOUBLE PRECISION NOT NULL,
    line_total_inr DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS vehicles (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    registration_no VARCHAR(32) UNIQUE NOT NULL,
    vehicle_type VARCHAR(64) NOT NULL,
    capacity_kg DOUBLE PRECISION NOT NULL,
    capacity_units INTEGER NOT NULL,
    fuel_efficiency_kmpl DOUBLE PRECISION NOT NULL DEFAULT 4.5,
    cost_per_km_inr DOUBLE PRECISION NOT NULL DEFAULT 32.0,
    home_warehouse_id INTEGER REFERENCES warehouses(id) ON DELETE SET NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'Available',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS routes (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    route_code VARCHAR(40) UNIQUE NOT NULL,
    name VARCHAR(160) NOT NULL,
    source_warehouse_id INTEGER NOT NULL REFERENCES warehouses(id) ON DELETE RESTRICT,
    vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
    stops_json JSONB NOT NULL,
    initial_order_json JSONB NOT NULL,
    optimized_order_json JSONB NOT NULL,
    initial_distance_km DOUBLE PRECISION NOT NULL,
    optimized_distance_km DOUBLE PRECISION NOT NULL,
    estimated_time_hours DOUBLE PRECISION NOT NULL,
    estimated_fuel_liters DOUBLE PRECISION NOT NULL,
    estimated_cost_inr DOUBLE PRECISION NOT NULL,
    estimated_savings_inr DOUBLE PRECISION NOT NULL,
    solver_used VARCHAR(80) NOT NULL DEFAULT 'OR-Tools VRP',
    status VARCHAR(32) NOT NULL DEFAULT 'Planned',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS shipments (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    shipment_code VARCHAR(40) UNIQUE NOT NULL,
    origin_warehouse_id INTEGER NOT NULL REFERENCES warehouses(id) ON DELETE RESTRICT,
    destination_city VARCHAR(100) NOT NULL,
    destination_lat DOUBLE PRECISION NOT NULL,
    destination_lng DOUBLE PRECISION NOT NULL,
    route_id INTEGER REFERENCES routes(id) ON DELETE SET NULL,
    vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
    direction VARCHAR(20) NOT NULL DEFAULT 'OUTBOUND',
    priority VARCHAR(20) NOT NULL DEFAULT 'Standard',
    weight_kg DOUBLE PRECISION NOT NULL DEFAULT 500.0,
    units_count INTEGER NOT NULL DEFAULT 120,
    distance_km DOUBLE PRECISION NOT NULL DEFAULT 420.0,
    estimated_cost_inr DOUBLE PRECISION NOT NULL DEFAULT 14500.0,
    status VARCHAR(32) NOT NULL DEFAULT 'In Transit',
    dispatched_at TIMESTAMPTZ,
    expected_arrival_at TIMESTAMPTZ,
    delivered_at TIMESTAMPTZ,
    on_time BOOLEAN,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS demand_forecasts (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    warehouse_id INTEGER REFERENCES warehouses(id) ON DELETE SET NULL,
    horizon_days INTEGER NOT NULL,
    model_used VARCHAR(80) NOT NULL,
    mae DOUBLE PRECISION NOT NULL,
    rmse DOUBLE PRECISION NOT NULL,
    mape DOUBLE PRECISION NOT NULL,
    total_predicted_units DOUBLE PRECISION NOT NULL,
    forecast_series_json JSONB NOT NULL,
    validation_series_json JSONB NOT NULL,
    model_comparison_json JSONB NOT NULL,
    forecast_date DATE NOT NULL,
    created_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS risk_events (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(40) UNIQUE NOT NULL,
    title VARCHAR(180) NOT NULL,
    category VARCHAR(64) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    risk_score DOUBLE PRECISION NOT NULL,
    affected_entity_type VARCHAR(40) NOT NULL,
    affected_entity_name VARCHAR(160) NOT NULL,
    warehouse_id INTEGER REFERENCES warehouses(id) ON DELETE SET NULL,
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    predicted_impact TEXT NOT NULL,
    suggested_mitigation TEXT NOT NULL,
    scoring_method VARCHAR(80) NOT NULL DEFAULT 'Transparent Rule-Weighted Risk Engine',
    status VARCHAR(24) NOT NULL DEFAULT 'Open',
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS recommendations (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(40) UNIQUE NOT NULL,
    module VARCHAR(40) NOT NULL,
    priority VARCHAR(20) NOT NULL,
    title VARCHAR(200) NOT NULL,
    explanation TEXT NOT NULL,
    supporting_data_json JSONB NOT NULL,
    recommended_action TEXT NOT NULL,
    expected_impact VARCHAR(200) NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'info',
    module VARCHAR(40) NOT NULL DEFAULT 'System',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    actor_email VARCHAR(160) NOT NULL,
    action VARCHAR(80) NOT NULL,
    entity_type VARCHAR(64) NOT NULL,
    entity_id VARCHAR(64),
    details TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_inv_mov_prod_date ON inventory_movements(product_id, warehouse_id, movement_date);
CREATE INDEX IF NOT EXISTS ix_inventory_wh_prod ON inventory(warehouse_id, product_id);
CREATE INDEX IF NOT EXISTS ix_forecasts_prod_date ON demand_forecasts(product_id, forecast_date);
CREATE INDEX IF NOT EXISTS ix_risk_detected ON risk_events(detected_at);
CREATE INDEX IF NOT EXISTS ix_audit_created ON audit_logs(created_at);
