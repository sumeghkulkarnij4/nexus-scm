from datetime import datetime, date, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from backend.app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False)
    industry = Column(String(80), nullable=False, default="Omni-Channel Retail & Distribution")
    headquarters = Column(String(120), nullable=False, default="Hyderabad, Telangana")
    currency = Column(String(10), nullable=False, default="INR")
    service_level_target = Column(Float, nullable=False, default=0.95)
    is_demo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    users = relationship("User", back_populates="organization")
    warehouses = relationship("Warehouse", back_populates="organization")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(160), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="manager")  # admin, manager, analyst, viewer
    job_title = Column(String(100), nullable=False, default="Supply Chain Manager")
    phone = Column(String(30), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="users")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    holding_cost_rate = Column(Float, nullable=False, default=0.18)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    products = relationship("Product", back_populates="category")


class Warehouse(Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False)
    city = Column(String(80), nullable=False)
    state = Column(String(80), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    total_capacity_units = Column(Integer, nullable=False)
    manager_name = Column(String(120), nullable=False)
    contact_phone = Column(String(30), nullable=False)
    performance_score = Column(Float, nullable=False, default=91.0)
    operating_cost_per_day = Column(Float, nullable=False, default=45000.0)
    is_demo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="warehouses")
    inventory_items = relationship("Inventory", back_populates="warehouse")


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False)
    city = Column(String(80), nullable=False)
    state = Column(String(80), nullable=False)
    contact_name = Column(String(120), nullable=False)
    contact_email = Column(String(160), nullable=False)
    contact_phone = Column(String(30), nullable=False)
    categories_supplied = Column(String(255), nullable=False)
    avg_delivery_days = Column(Float, nullable=False, default=5.0)
    lead_time_std_days = Column(Float, nullable=False, default=1.2)
    on_time_delivery_rate = Column(Float, nullable=False, default=93.5)
    order_fulfillment_rate = Column(Float, nullable=False, default=95.0)
    quality_rating = Column(Float, nullable=False, default=4.4)
    risk_score = Column(Float, nullable=False, default=22.0)
    status = Column(String(32), nullable=False, default="active")
    is_demo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    products = relationship("Product", back_populates="primary_supplier")
    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    sku = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(180), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    primary_supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True, index=True)
    unit_cost_inr = Column(Float, nullable=False)
    selling_price_inr = Column(Float, nullable=False)
    ordering_cost_inr = Column(Float, nullable=False, default=1200.0)
    holding_cost_per_unit_inr = Column(Float, nullable=False, default=120.0)
    weight_kg = Column(Float, nullable=False, default=1.5)
    lead_time_days = Column(Integer, nullable=False, default=5)
    abc_class = Column(String(4), nullable=False, default="B")
    is_demo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    category = relationship("Category", back_populates="products")
    primary_supplier = relationship("Supplier", back_populates="products")
    inventory_items = relationship("Inventory", back_populates="product")


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = (
        UniqueConstraint("product_id", "warehouse_id", name="uq_inventory_product_warehouse"),
        Index("ix_inventory_wh_prod", "warehouse_id", "product_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True)
    available_stock = Column(Integer, nullable=False, default=0)
    reserved_stock = Column(Integer, nullable=False, default=0)
    avg_daily_demand = Column(Float, nullable=False, default=10.0)
    demand_std_dev = Column(Float, nullable=False, default=2.5)
    safety_stock = Column(Integer, nullable=False, default=20)
    reorder_point = Column(Integer, nullable=False, default=70)
    eoq = Column(Integer, nullable=False, default=150)
    max_stock_level = Column(Integer, nullable=False, default=500)
    status = Column(String(32), nullable=False, default="In Stock")  # In Stock, Low Stock, Critical, Overstocked
    last_restocked_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    product = relationship("Product", back_populates="inventory_items")
    warehouse = relationship("Warehouse", back_populates="inventory_items")
    movements = relationship("InventoryMovement", back_populates="inventory")


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        Index("ix_inv_mov_prod_date", "product_id", "warehouse_id", "movement_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True)
    movement_type = Column(String(24), nullable=False)  # INBOUND, OUTBOUND, ADJUSTMENT, TRANSFER
    quantity = Column(Integer, nullable=False)
    unit_price_inr = Column(Float, nullable=True)
    reference_code = Column(String(64), nullable=True)
    notes = Column(String(255), nullable=True)
    movement_date = Column(Date, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    inventory = relationship("Inventory", back_populates="movements")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    po_number = Column(String(40), unique=True, nullable=False, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="Ordered")  # Draft, Ordered, In Transit, Received, Delayed, Cancelled
    order_date = Column(Date, nullable=False, index=True)
    expected_delivery_date = Column(Date, nullable=False)
    actual_delivery_date = Column(Date, nullable=True)
    total_amount_inr = Column(Float, nullable=False, default=0.0)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    supplier = relationship("Supplier", back_populates="purchase_orders")
    items = relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"

    id = Column(Integer, primary_key=True, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_cost_inr = Column(Float, nullable=False)
    line_total_inr = Column(Float, nullable=False)

    purchase_order = relationship("PurchaseOrder", back_populates="items")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    registration_no = Column(String(32), unique=True, nullable=False, index=True)
    vehicle_type = Column(String(64), nullable=False)
    capacity_kg = Column(Float, nullable=False)
    capacity_units = Column(Integer, nullable=False)
    fuel_efficiency_kmpl = Column(Float, nullable=False, default=4.5)
    cost_per_km_inr = Column(Float, nullable=False, default=32.0)
    home_warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(32), nullable=False, default="Available")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    route_code = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False)
    source_warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    stops_json = Column(JSON, nullable=False)
    initial_order_json = Column(JSON, nullable=False)
    optimized_order_json = Column(JSON, nullable=False)
    initial_distance_km = Column(Float, nullable=False)
    optimized_distance_km = Column(Float, nullable=False)
    estimated_time_hours = Column(Float, nullable=False)
    estimated_fuel_liters = Column(Float, nullable=False)
    estimated_cost_inr = Column(Float, nullable=False)
    estimated_savings_inr = Column(Float, nullable=False)
    solver_used = Column(String(80), nullable=False, default="OR-Tools VRP")
    status = Column(String(32), nullable=False, default="Planned")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_code = Column(String(40), unique=True, nullable=False, index=True)
    origin_warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False, index=True)
    destination_city = Column(String(100), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    route_id = Column(Integer, ForeignKey("routes.id", ondelete="SET NULL"), nullable=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    direction = Column(String(20), nullable=False, default="OUTBOUND")  # INBOUND, OUTBOUND
    priority = Column(String(20), nullable=False, default="Standard")  # Critical, High, Standard
    weight_kg = Column(Float, nullable=False, default=500.0)
    units_count = Column(Integer, nullable=False, default=120)
    distance_km = Column(Float, nullable=False, default=420.0)
    estimated_cost_inr = Column(Float, nullable=False, default=14500.0)
    status = Column(String(32), nullable=False, default="In Transit")  # Scheduled, In Transit, Delivered, Delayed
    dispatched_at = Column(DateTime(timezone=True), nullable=True)
    expected_arrival_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    on_time = Column(Boolean, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="SET NULL"), nullable=True, index=True)
    horizon_days = Column(Integer, nullable=False)
    model_used = Column(String(80), nullable=False)
    mae = Column(Float, nullable=False)
    rmse = Column(Float, nullable=False)
    mape = Column(Float, nullable=False)
    total_predicted_units = Column(Float, nullable=False)
    forecast_series_json = Column(JSON, nullable=False)
    validation_series_json = Column(JSON, nullable=False)
    model_comparison_json = Column(JSON, nullable=False)
    forecast_date = Column(Date, nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RiskEvent(Base):
    __tablename__ = "risk_events"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(40), unique=True, nullable=False, index=True)
    title = Column(String(180), nullable=False)
    category = Column(String(64), nullable=False)  # Supplier Delay, Inventory Shortage, Warehouse Capacity, Transportation Disruption, Demand Spike
    severity = Column(String(20), nullable=False)  # Low, Medium, High, Critical
    risk_score = Column(Float, nullable=False)
    affected_entity_type = Column(String(40), nullable=False)  # supplier, warehouse, product, shipment
    affected_entity_name = Column(String(160), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="SET NULL"), nullable=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True)
    predicted_impact = Column(Text, nullable=False)
    suggested_mitigation = Column(Text, nullable=False)
    scoring_method = Column(String(80), nullable=False, default="Transparent Rule-Weighted Risk Engine")
    status = Column(String(24), nullable=False, default="Open")  # Open, Monitoring, Mitigated, Resolved
    detected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(40), unique=True, nullable=False, index=True)
    module = Column(String(40), nullable=False)  # Demand, Inventory, Supplier, Transportation, Risk
    priority = Column(String(20), nullable=False)  # Low, Medium, High, Critical
    title = Column(String(200), nullable=False)
    explanation = Column(Text, nullable=False)
    supporting_data_json = Column(JSON, nullable=False)
    recommended_action = Column(Text, nullable=False)
    expected_impact = Column(String(200), nullable=False)
    status = Column(String(24), nullable=False, default="Pending")  # Pending, In Progress, Completed, Dismissed
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False, default="info")  # info, warning, critical, success
    module = Column(String(40), nullable=False, default="System")
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_email = Column(String(160), nullable=False)
    action = Column(String(80), nullable=False)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
