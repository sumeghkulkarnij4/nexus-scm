from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    organization_id: int
    organization_name: str
    organization_code: str
    email: str
    full_name: str
    role: str
    job_title: str
    phone: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)
    job_title: str = "Supply Chain Analyst"
    role: str = "analyst"


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    job_title: Optional[str] = None
    phone: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=6)


class OrganizationUpdateRequest(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    headquarters: Optional[str] = None
    service_level_target: Optional[float] = Field(default=None, ge=0.8, le=0.999)


class InventoryCreateRequest(BaseModel):
    product_id: Optional[int] = None
    # Allow creating a new product inline if product_id is omitted
    sku: Optional[str] = None
    product_name: Optional[str] = None
    category_id: Optional[int] = None
    primary_supplier_id: Optional[int] = None
    unit_cost_inr: Optional[float] = Field(default=None, gt=0)
    selling_price_inr: Optional[float] = Field(default=None, gt=0)
    ordering_cost_inr: float = Field(default=1200.0, gt=0)
    holding_cost_per_unit_inr: float = Field(default=120.0, gt=0)
    lead_time_days: int = Field(default=5, ge=1, le=90)
    warehouse_id: int
    available_stock: int = Field(ge=0)
    reserved_stock: int = Field(default=0, ge=0)
    avg_daily_demand: float = Field(gt=0)
    demand_std_dev: float = Field(default=2.5, ge=0)


class InventoryUpdateRequest(BaseModel):
    available_stock: Optional[int] = Field(default=None, ge=0)
    reserved_stock: Optional[int] = Field(default=None, ge=0)
    avg_daily_demand: Optional[float] = Field(default=None, gt=0)
    demand_std_dev: Optional[float] = Field(default=None, ge=0)
    lead_time_days: Optional[int] = Field(default=None, ge=1, le=90)
    ordering_cost_inr: Optional[float] = Field(default=None, gt=0)
    holding_cost_per_unit_inr: Optional[float] = Field(default=None, gt=0)


class MovementCreateRequest(BaseModel):
    movement_type: str = Field(pattern="^(INBOUND|OUTBOUND|ADJUSTMENT)$")
    quantity: int = Field(gt=0)
    notes: Optional[str] = None


class WarehouseCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=3, max_length=160)
    city: str
    state: str
    latitude: float
    longitude: float
    total_capacity_units: int = Field(gt=0)
    manager_name: str
    contact_phone: str
    operating_cost_per_day: float = Field(default=45000.0, gt=0)


class SupplierCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=160)
    city: str
    state: str
    contact_name: str
    contact_email: EmailStr
    contact_phone: str
    categories_supplied: str
    avg_delivery_days: float = Field(default=5.0, gt=0)
    lead_time_std_days: float = Field(default=1.0, ge=0)
    on_time_delivery_rate: float = Field(default=92.0, ge=0, le=100)
    order_fulfillment_rate: float = Field(default=94.0, ge=0, le=100)
    quality_rating: float = Field(default=4.3, ge=1, le=5)
    status: str = "active"


class SupplierUpdateRequest(BaseModel):
    name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None
    categories_supplied: Optional[str] = None
    avg_delivery_days: Optional[float] = Field(default=None, gt=0)
    lead_time_std_days: Optional[float] = Field(default=None, ge=0)
    on_time_delivery_rate: Optional[float] = Field(default=None, ge=0, le=100)
    order_fulfillment_rate: Optional[float] = Field(default=None, ge=0, le=100)
    quality_rating: Optional[float] = Field(default=None, ge=1, le=5)
    status: Optional[str] = None


class ForecastRunRequest(BaseModel):
    product_id: int
    warehouse_id: Optional[int] = None
    horizon_days: int = Field(default=30, ge=7, le=90)
    model_preference: str = Field(default="auto", pattern="^(auto|random_forest|xgboost|baseline)$")


class RouteStopInput(BaseModel):
    city: str
    lat: float
    lng: float
    demand_kg: float = Field(default=1000.0, gt=0)
    priority: str = Field(default="Standard", pattern="^(Critical|High|Standard)$")


class RouteOptimizeRequest(BaseModel):
    name: str = Field(default="Custom Optimized Dispatch", min_length=3, max_length=160)
    source_warehouse_id: int
    vehicle_id: Optional[int] = None
    vehicle_capacity_kg: Optional[float] = Field(default=None, gt=0)
    destinations: List[RouteStopInput] = Field(min_length=1)
    save_route: bool = True


class ShipmentCreateRequest(BaseModel):
    origin_warehouse_id: int
    destination_city: str
    destination_lat: float
    destination_lng: float
    vehicle_id: Optional[int] = None
    direction: str = Field(default="OUTBOUND", pattern="^(INBOUND|OUTBOUND)$")
    priority: str = Field(default="Standard", pattern="^(Critical|High|Standard)$")
    weight_kg: float = Field(default=800.0, gt=0)
    units_count: int = Field(default=120, gt=0)


class RiskStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(Open|Monitoring|Mitigated|Resolved)$")


class RecommendationStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(Pending|In Progress|Completed|Dismissed)$")
