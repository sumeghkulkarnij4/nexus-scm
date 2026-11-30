"""Deterministic Indian-context Demo Seeder for NEXUS SCM."""
from __future__ import annotations

import math
import random
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy.orm import Session

from backend.app.core.security import hash_password
from backend.app.database.session import Base, SessionLocal, engine
from backend.app.models.models import (
    AuditLog,
    Category,
    DemandForecast,
    Inventory,
    InventoryMovement,
    Notification,
    Organization,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Recommendation,
    RiskEvent,
    Route,
    Shipment,
    Supplier,
    User,
    Vehicle,
    Warehouse,
)
from backend.app.optimization.routing import optimize_delivery_route
from ml.forecasting.forecaster import run_demand_forecast
from ml.inventory.optimizer import compute_inventory_metrics
from ml.risk_prediction.risk_engine import evaluate_supply_chain_risks


CATEGORIES_SEED = [
    ("Electronics", "ELEC", "Consumer laptops, audio gear, monitors, networking, and peripherals", 0.22),
    ("Clothing", "CLTH", "Apparel, footwear, corporate uniforms, and seasonal garments", 0.18),
    ("Home Appliances", "APPL", "Air conditioners, refrigerators, purifiers, and kitchen appliances", 0.20),
    ("Grocery", "GROC", "Packaged staples, beverages, edible oils, and FMCG dry goods", 0.25),
    ("Industrial Supplies", "INDL", "MRO fasteners, safety gear, power tools, and warehouse equipment", 0.15),
]

WAREHOUSES_SEED = [
    {
        "code": "HYD-01",
        "name": "Hyderabad Central Warehouse",
        "city": "Hyderabad",
        "state": "Telangana",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "total_capacity_units": 22000,
        "manager_name": "Srinivas Rao",
        "contact_phone": "+91-40-4812-3100",
        "performance_score": 93.4,
        "operating_cost_per_day": 52000.0,
    },
    {
        "code": "BLR-01",
        "name": "Bengaluru Distribution Center",
        "city": "Bengaluru",
        "state": "Karnataka",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "total_capacity_units": 20000,
        "manager_name": "Kavitha Deshmukh",
        "contact_phone": "+91-80-4190-2210",
        "performance_score": 94.8,
        "operating_cost_per_day": 56000.0,
    },
    {
        "code": "MUM-01",
        "name": "Mumbai Logistics Hub",
        "city": "Mumbai",
        "state": "Maharashtra",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "total_capacity_units": 25000,
        "manager_name": "Vikramaditya Kulkarni",
        "contact_phone": "+91-22-6740-8800",
        "performance_score": 90.2,
        "operating_cost_per_day": 64000.0,
    },
    {
        "code": "CHN-01",
        "name": "Chennai Storage Facility",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "total_capacity_units": 16500,
        "manager_name": "Meenakshi Sundaram",
        "contact_phone": "+91-44-2815-4420",
        "performance_score": 88.7,
        "operating_cost_per_day": 44000.0,
    },
    {
        "code": "DEL-01",
        "name": "Delhi Regional Warehouse",
        "city": "Delhi",
        "state": "Delhi NCR",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "total_capacity_units": 21000,
        "manager_name": "Rajeshwar Sharma",
        "contact_phone": "+91-11-4502-7790",
        "performance_score": 91.5,
        "operating_cost_per_day": 58000.0,
    },
]

SUPPLIERS_SEED = [
    ("SUP-001", "Deccan MicroSystems Pvt Ltd", "Bengaluru", "Karnataka", "Anand Murthy", "Electronics", 3.8, 0.7, 96.4, 97.5, 4.7),
    ("SUP-002", "Sahyadri Precision Electronics", "Pune", "Maharashtra", "Neha Joshi", "Electronics", 4.5, 0.9, 94.8, 96.0, 4.6),
    ("SUP-003", "Noida Semiconductor & Peripherals", "Noida", "Uttar Pradesh", "Tarun Kapoor", "Electronics", 5.2, 1.4, 91.2, 93.4, 4.3),
    ("SUP-004", "Sriperumbudur Circuit Works", "Chennai", "Tamil Nadu", "Karthik Subramanian", "Electronics", 6.1, 2.2, 83.5, 88.0, 4.0),
    ("SUP-005", "Tiruppur Knitwear Exports", "Tiruppur", "Tamil Nadu", "Lakshmi Narayanan", "Clothing", 4.8, 0.8, 95.1, 96.8, 4.6),
    ("SUP-006", "Surat Textile & Apparel Mills", "Surat", "Gujarat", "Harshad Patel", "Clothing", 5.4, 1.1, 92.6, 94.5, 4.4),
    ("SUP-007", "Ludhiana Woollen & Denim Co.", "Ludhiana", "Punjab", "Gurpreet Singh", "Clothing", 6.5, 1.9, 86.4, 89.2, 4.1),
    ("SUP-008", "Bhiwandi Garment Distributors", "Mumbai", "Maharashtra", "Farhan Merchant", "Clothing", 3.9, 0.9, 94.0, 95.2, 4.5),
    ("SUP-009", "Godrej & Boyce Cooling Systems", "Mumbai", "Maharashtra", "Ritu Malhotra", "Home Appliances", 4.9, 1.0, 94.5, 95.8, 4.6),
    ("SUP-010", "Ranjangaon Appliance Manufacturing", "Pune", "Maharashtra", "Sandeep Chavan", "Home Appliances", 5.8, 1.6, 89.8, 92.1, 4.2),
    ("SUP-011", "Hosur Home Tech Industries", "Hosur", "Tamil Nadu", "Deepak Venkat", "Home Appliances", 4.3, 0.8, 95.6, 96.4, 4.7),
    ("SUP-012", "Faridabad Thermal & Kitchen Corp", "Faridabad", "Haryana", "Manoj Aggarwal", "Home Appliances", 6.8, 2.5, 81.2, 86.5, 3.9),
    ("SUP-013", "Kaveri Agro & Staples Ltd", "Coimbatore", "Tamil Nadu", "Revathi Balaji", "Grocery", 3.2, 0.6, 97.2, 98.1, 4.8),
    ("SUP-014", "Indore Grain & Pulses Collective", "Indore", "Madhya Pradesh", "Prashant Verma", "Grocery", 4.1, 0.9, 94.1, 95.7, 4.5),
    ("SUP-015", "Kochi Spice & Beverage Co.", "Kochi", "Kerala", "Joseph Mathew", "Grocery", 4.6, 1.1, 92.8, 94.0, 4.4),
    ("SUP-016", "Karnal Basmati & Foods Pvt Ltd", "Karnal", "Haryana", "Vikas Hooda", "Grocery", 5.5, 1.7, 88.5, 91.2, 4.2),
    ("SUP-017", "Peenya Industrial Hardware", "Bengaluru", "Karnataka", "Ramesh Gowda", "Industrial Supplies", 4.0, 0.7, 96.1, 97.0, 4.7),
    ("SUP-018", "Balanagar Heavy Tooling & MRO", "Hyderabad", "Telangana", "Mahesh Reddy", "Industrial Supplies", 7.2, 2.7, 79.4, 84.8, 3.8),
    ("SUP-019", "Vadodara Safety & Hydraulics", "Vadodara", "Gujarat", "Kiran Desai", "Industrial Supplies", 4.7, 1.0, 93.4, 94.9, 4.5),
    ("SUP-020", "Jamshedpur Steel Fasteners", "Jamshedpur", "Jharkhand", "Subhash Sinha", "Industrial Supplies", 5.9, 1.5, 90.3, 92.4, 4.3),
]

PRODUCT_CATALOG: Dict[str, List[tuple]] = {
    "Electronics": [
        ("EL-101", "ProBook Enterprise 14 Laptop", 46500, 58900, 3.1),
        ("EL-102", "UltraView 27 4K IPS Monitor", 18200, 24900, 5.4),
        ("EL-103", "KeyMaster Mechanical Pro Keyboard", 3100, 4699, 1.1),
        ("EL-104", "AeroSound Wireless ANC Headphones", 4200, 6499, 0.45),
        ("EL-105", "HyperLink Wi-Fi 6E Mesh Router", 5800, 8499, 0.9),
        ("EL-106", "VaultNVMe 1TB Enterprise SSD", 4900, 6999, 0.15),
        ("EL-107", "DockStation USB-C 12-Port Hub", 2800, 4299, 0.4),
        ("EL-108", "ClearCam 4K Conference Webcam", 3900, 5899, 0.35),
        ("EL-109", "PowerCore 20000mAh PD Powerbank", 1450, 2299, 0.42),
        ("EL-110", "LaserJet Duplex Network Printer", 14800, 19500, 8.6),
        ("EL-111", "TabSlate 11 Productivity Tablet", 21500, 28900, 0.55),
        ("EL-112", "SmartUPS 1100VA Line Interactive", 4600, 6450, 7.8),
        ("EL-113", "ErgoPrecision Wireless Mouse", 1100, 1799, 0.18),
        ("EL-114", "ThunderSwitch 24-Port PoE+", 12400, 16800, 4.2),
        ("EL-115", "BarCode Pro 2D Warehouse Scanner", 2950, 4450, 0.32),
        ("EL-116", "ThermalLabel 4x6 Shipping Printer", 6700, 9200, 2.4),
        ("EL-117", "StudioMic USB Podcast Condenser", 3200, 4999, 0.65),
        ("EL-118", "FiberOptic SFP+ Transceiver Pack", 2100, 3299, 0.2),
        ("EL-119", "SurgeGuard 8-Way Industrial PDU", 1850, 2799, 1.4),
        ("EL-120", "PixelCast 4K Wireless HDMI Kit", 3500, 5199, 0.38),
        ("EL-121", "NanoNAS 4-Bay Storage Enclosure", 24000, 31500, 4.9),
    ],
    "Clothing": [
        ("CL-201", "Combed Cotton Oxford Work Shirt", 680, 1299, 0.35),
        ("CL-202", "Stretch Chino Utility Trousers", 890, 1699, 0.52),
        ("CL-203", "DryFit Performance Polo Tee", 420, 849, 0.25),
        ("CL-204", "AllWeather Softshell Logistics Jacket", 1450, 2599, 0.78),
        ("CL-205", "Merino Blend Crewneck Pullover", 1120, 2099, 0.48),
        ("CL-206", "Selvedge Indigo Regular Denim", 1080, 1999, 0.68),
        ("CL-207", "HighVis Reflective Safety Vest", 240, 499, 0.22),
        ("CL-208", "Breathable Mesh Running Sneakers", 1320, 2499, 0.85),
        ("CL-209", "Cotton Terry Athletic Socks 6-Pack", 290, 599, 0.28),
        ("CL-210", "Linen Summer Mandarin Kurta", 760, 1499, 0.34),
        ("CL-211", "Waterproof Monsoon Hooded Parka", 1620, 2899, 0.88),
        ("CL-212", "Corporate Fleece Zip Hoodie", 850, 1599, 0.62),
        ("CL-213", "Cargo Multi-Pocket Field Shorts", 540, 1099, 0.38),
        ("CL-214", "Formal Tailored Blazer Navy", 2400, 4299, 0.95),
        ("CL-215", "Organic Cotton Loungewear Set", 690, 1349, 0.46),
        ("CL-216", "Thermal Base Layer Top & Bottom", 610, 1199, 0.41),
        ("CL-217", "Canvas Slip-On Casual Loafers", 790, 1499, 0.72),
        ("CL-218", "Twill Chino Shorts Olive", 480, 949, 0.31),
        ("CL-219", "Wrinkle-Free Formal Trousers", 960, 1799, 0.50),
        ("CL-220", "Microfiber Sports Track Pants", 620, 1199, 0.40),
        ("CL-221", "Heavyweight Cotton Crew Tee 3-Pack", 510, 999, 0.55),
    ],
    "Home Appliances": [
        ("HA-301", "FrostFree 320L Inverter Refrigerator", 23500, 31900, 54.0),
        ("HA-302", "AeroCool 1.5T 5-Star Split AC", 28900, 38500, 38.0),
        ("HA-303", "FrontLoad 8kg Steam Washing Machine", 24200, 32500, 62.0),
        ("HA-304", "PureFlow RO+UV Water Purifier", 7800, 11499, 8.2),
        ("HA-305", "HEPA-13 Smart Air Purifier", 8900, 12900, 6.4),
        ("HA-306", "Convection 28L Microwave Oven", 8400, 11990, 14.5),
        ("HA-307", "BLDC Silent Ceiling Fan 1200mm", 2150, 3299, 4.1),
        ("HA-308", "InstaHeat 25L Storage Water Geyser", 6400, 9200, 12.8),
        ("HA-309", "TurboGrind 750W Mixer Grinder", 2850, 4299, 4.6),
        ("HA-310", "CrispAir 5.5L Digital Air Fryer", 4400, 6499, 5.2),
        ("HA-311", "CycloneVac Cordless Stick Vacuum", 9200, 13499, 3.8),
        ("HA-312", "InductionCook 2100W Glass Cooktop", 2100, 3199, 2.7),
        ("HA-313", "AutoClean 90cm Kitchen Chimney", 11200, 15900, 19.5),
        ("HA-314", "SteamGlide 2200W Ceramic Iron", 1350, 2199, 1.5),
        ("HA-315", "ColdPress Slow Fruit Juicer", 6800, 9799, 5.9),
        ("HA-316", "DesertCool 65L Evaporative Cooler", 7600, 10999, 17.0),
        ("HA-317", "SmartKettle 1.7L Temperature Control", 1490, 2399, 1.3),
        ("HA-318", "DishWash Pro 14-Place Freestanding", 27500, 36900, 47.0),
        ("HA-319", "OilFin 11-Rib Room Radiator Heater", 5900, 8499, 11.4),
        ("HA-320", "EspressoBar 15-Bar Coffee Maker", 7400, 10899, 4.8),
        ("HA-321", "Dehumidify 20L Monsoon Dryer", 10400, 14900, 13.2),
    ],
    "Grocery": [
        ("GR-401", "Royal Aged Basmati Rice 25kg", 1950, 2650, 25.2),
        ("GR-402", "Cold-Pressed Groundnut Oil 15L Tin", 2380, 2990, 15.6),
        ("GR-403", "Chakki Fresh Whole Wheat Atta 10kg", 380, 495, 10.1),
        ("GR-404", "Arabica Filter Coffee Roast 1kg", 540, 799, 1.05),
        ("GR-405", "Assam Orthodox Leaf Tea 1kg", 410, 620, 1.05),
        ("GR-406", "Organic Toor Dal Unpolished 5kg", 670, 890, 5.1),
        ("GR-407", "Extra Virgin Olive Oil 5L Can", 3150, 4290, 5.3),
        ("GR-408", "Himalayan Wildflower Honey 1kg", 390, 599, 1.2),
        ("GR-409", "Rolled Oats High-Protein 2kg", 290, 449, 2.1),
        ("GR-410", "Almonds California Vacuum Pack 1kg", 720, 999, 1.05),
        ("GR-411", "Whole Cashew W240 Bulk 1kg", 780, 1090, 1.05),
        ("GR-412", "Pure Cow Ghee Clarified 5L Jar", 2890, 3690, 5.2),
        ("GR-413", "Guntur Red Chilli Powder 1kg", 260, 385, 1.05),
        ("GR-414", "Salem Curcumin Turmeric Powder 1kg", 230, 340, 1.05),
        ("GR-415", "UHT Toned Milk 1L Case of 12", 690, 864, 12.6),
        ("GR-416", "Sparkling Mineral Water 24x500ml", 480, 720, 12.8),
        ("GR-417", "Zero-Sugar Electrolyte Drink 24-Pack", 720, 1080, 12.4),
        ("GR-418", "Dark Roast Instant Espresso 500g", 610, 899, 0.7),
        ("GR-419", "Multigrain Breakfast Muesli 1.5kg", 420, 649, 1.55),
        ("GR-420", "Organic Jaggery Powder 5kg", 340, 495, 5.1),
        ("GR-421", "Chickpea Besan Fine Flour 10kg", 840, 1120, 10.1),
    ],
    "Industrial Supplies": [
        ("IS-501", "Hydraulic Hand Pallet Jack 2500kg", 17800, 23900, 68.0),
        ("IS-502", "Steel-Toe Kevlar Safety Boots", 1350, 2199, 1.4),
        ("IS-503", "Cordless 20V Brushless Impact Drill", 5400, 7899, 2.6),
        ("IS-504", "Heavy Duty BOPP Packaging Tape 72-Roll", 2650, 3690, 14.0),
        ("IS-505", "Stretch Pallet Wrap Film 23um (6-Roll)", 2180, 2990, 16.5),
        ("IS-506", "5-Tier Boltless Steel Warehouse Rack", 6200, 8900, 34.0),
        ("IS-507", "Cut-Resistant Level-5 Nitrile Gloves 12pk", 1120, 1680, 1.2),
        ("IS-508", "Digital Platform Weighing Scale 300kg", 4800, 6950, 13.5),
        ("IS-509", "Pneumatic Air Compressor 50L 2HP", 11400, 15600, 31.0),
        ("IS-510", "SS304 Hex Bolt & Nut M10 Assortment", 1890, 2750, 6.2),
        ("IS-511", "LED High-Bay Warehouse Luminaire 150W", 3400, 4950, 3.8),
        ("IS-512", "ABC Dry Powder Fire Extinguisher 6kg", 1650, 2499, 9.4),
        ("IS-513", "3-Step Anti-Slip Rolling Warehouse Ladder", 7900, 11200, 22.0),
        ("IS-514", "HDPE Stackable Logistics Crate 65L", 520, 790, 2.4),
        ("IS-515", "Industrial Floor Scrubber Brush Kit", 2900, 4250, 4.5),
        ("IS-516", "Polycarbonate Anti-Fog Safety Goggles 10pk", 980, 1490, 0.9),
        ("IS-517", "Angle Grinder 850W 100mm Pro", 2650, 3890, 2.3),
        ("IS-518", "Epoxy Anti-Skid Warehouse Floor Paint 20L", 4950, 6890, 26.0),
        ("IS-519", "Ratchet Cargo Lashing Strap 50mm (4-Pack)", 1540, 2290, 4.8),
        ("IS-520", "Thermal Barcode Wax-Resin Ribbon 12pk", 2240, 3190, 2.2),
        ("IS-521", "First Aid Industrial Trauma Station", 1780, 2650, 3.1),
    ],
}

DESTINATION_CITIES = [
    ("Pune", 18.5204, 73.8567),
    ("Vijayawada", 16.5062, 80.6480),
    ("Visakhapatnam", 17.6868, 83.2185),
    ("Nagpur", 21.1458, 79.0882),
    ("Ahmedabad", 23.0225, 72.5714),
    ("Coimbatore", 11.0168, 76.9558),
    ("Mysuru", 12.2958, 76.6394),
    ("Jaipur", 26.9124, 75.7873),
    ("Lucknow", 26.8467, 80.9462),
    ("Kochi", 9.9312, 76.2673),
    ("Surat", 21.1702, 72.8311),
    ("Indore", 22.7196, 75.8577),
]


def seed_database(force: bool = False) -> None:
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        existing_org = db.query(Organization).filter(Organization.code == "NEXUS-IN").first()
        if existing_org and not force:
            return

        if force:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)

        rng = random.Random(20261130)
        today = date.today()
        now_utc = datetime.now(timezone.utc)

        # 1. Organizations
        org_main = Organization(
            code="NEXUS-IN",
            name="Nexus Retail & Logistics India Pvt Ltd",
            industry="Omni-Channel Retail & Distribution",
            headquarters="Hyderabad, Telangana",
            currency="INR",
            service_level_target=0.95,
            is_demo=True,
        )
        org_sec = Organization(
            code="VANGUARD-DIST",
            name="Vanguard Consumer Distribution Co.",
            industry="B2B Wholesale & Cold Chain",
            headquarters="Bengaluru, Karnataka",
            currency="INR",
            service_level_target=0.96,
            is_demo=True,
        )
        db.add_all([org_main, org_sec])
        db.flush()

        # 2. Users (Demo Credentials)
        demo_hash = hash_password("NexusDemo@2026")
        admin_user = User(
            organization_id=org_main.id,
            email="admin@nexus-scm.in",
            full_name="Arjun Mehta",
            hashed_password=demo_hash,
            role="admin",
            job_title="VP Supply Chain & Analytics",
            phone="+91-98490-11223",
            is_active=True,
            last_login_at=now_utc - timedelta(hours=2),
        )
        manager_user = User(
            organization_id=org_main.id,
            email="manager@nexus-scm.in",
            full_name="Priya Nair",
            hashed_password=demo_hash,
            role="manager",
            job_title="Head of Inventory & Procurement",
            phone="+91-98801-44556",
            is_active=True,
        )
        analyst_user = User(
            organization_id=org_main.id,
            email="analyst@nexus-scm.in",
            full_name="Rohan Kulkarni",
            hashed_password=demo_hash,
            role="analyst",
            job_title="Lead Demand Planning ML Engineer",
            phone="+91-98204-77889",
            is_active=True,
        )
        db.add_all([admin_user, manager_user, analyst_user])
        db.flush()

        # 3. Categories
        cat_map: Dict[str, Category] = {}
        for name, code, desc, rate in CATEGORIES_SEED:
            c = Category(name=name, code=code, description=desc, holding_cost_rate=rate)
            db.add(c)
            cat_map[name] = c
        db.flush()

        # 4. Warehouses (5 Indian Hubs)
        warehouses: List[Warehouse] = []
        for w_data in WAREHOUSES_SEED:
            w = Warehouse(organization_id=org_main.id, is_demo=True, **w_data)
            db.add(w)
            warehouses.append(w)
        db.flush()

        # 5. Suppliers (20 Suppliers)
        suppliers_by_cat: Dict[str, List[Supplier]] = {k: [] for k in CATEGORIES_SEED[0][:1] if False}
        for name, *_ in CATEGORIES_SEED:
            suppliers_by_cat[name] = []
        suppliers: List[Supplier] = []
        for code, name, city, state, contact, cat_str, avg_d, std_d, otd, fulfill, qual in SUPPLIERS_SEED:
            risk = round(min(95.0, max(8.0, (100.0 - otd) * 2.1 + (100.0 - fulfill) * 1.4 + std_d * 5.0)), 1)
            sup = Supplier(
                organization_id=org_main.id,
                code=code,
                name=name,
                city=city,
                state=state,
                contact_name=contact,
                contact_email=f"orders@{code.lower()}.in",
                contact_phone=f"+91-{rng.randint(70, 99)}{rng.randint(10000000, 99999999)}",
                categories_supplied=cat_str,
                avg_delivery_days=avg_d,
                lead_time_std_days=std_d,
                on_time_delivery_rate=otd,
                order_fulfillment_rate=fulfill,
                quality_rating=qual,
                risk_score=risk,
                status="active" if otd >= 84 else "watch",
                is_demo=True,
            )
            db.add(sup)
            suppliers.append(sup)
            suppliers_by_cat[cat_str].append(sup)
        db.flush()

        # 6. Products (105 SKUs across 5 categories)
        products: List[Product] = []
        for cat_name, items in PRODUCT_CATALOG.items():
            cat_obj = cat_map[cat_name]
            cat_sups = suppliers_by_cat[cat_name]
            for idx, (sku, name, cost, price, weight) in enumerate(items):
                sup = cat_sups[idx % len(cat_sups)]
                abc = "A" if idx < 5 else ("B" if idx < 13 else "C")
                holding_unit = round(max(25.0, cost * cat_obj.holding_cost_rate / 12.0), 2)
                ordering_cost = 1800.0 if cost > 10000 else (1200.0 if cost > 2000 else 750.0)
                prod = Product(
                    organization_id=org_main.id,
                    sku=sku,
                    name=name,
                    category_id=cat_obj.id,
                    primary_supplier_id=sup.id,
                    unit_cost_inr=float(cost),
                    selling_price_inr=float(price),
                    ordering_cost_inr=ordering_cost,
                    holding_cost_per_unit_inr=holding_unit,
                    weight_kg=float(weight),
                    lead_time_days=max(2, int(round(sup.avg_delivery_days))),
                    abc_class=abc,
                    is_demo=True,
                )
                db.add(prod)
                products.append(prod)
        db.flush()

        # 7. Inventory Records (150 records across 5 warehouses) & 150-day Historical Movements
        # First assign each of the 105 products to a primary warehouse, plus 45 top SKUs to a secondary warehouse
        inventory_rows: List[Inventory] = []
        pairs: List[tuple] = []
        for i, prod in enumerate(products):
            wh1 = warehouses[i % len(warehouses)]
            pairs.append((prod, wh1, i))
        for i in range(45):
            prod = products[i]
            wh2 = warehouses[(i + 2) % len(warehouses)]
            pairs.append((prod, wh2, i + 200))

        # Keep total inventory value realistic around ~₹2.45-2.60 Crore
        for prod, wh, seed_idx in pairs:
            sup = next((s for s in suppliers if s.id == prod.primary_supplier_id), suppliers[0])
            # Base daily demand scaled by item price so high-value items have realistic volume
            if prod.unit_cost_inr >= 18000:
                base_demand = rng.uniform(2.5, 6.5)
            elif prod.unit_cost_inr >= 3000:
                base_demand = rng.uniform(7.0, 18.0)
            else:
                base_demand = rng.uniform(14.0, 42.0)

            demand_std = round(base_demand * rng.uniform(0.16, 0.28), 2)
            # Compute target policy metrics first
            probe = compute_inventory_metrics(
                available_stock=200,
                reserved_stock=10,
                avg_daily_demand=base_demand,
                demand_std_dev=demand_std,
                lead_time_days=prod.lead_time_days,
                ordering_cost_inr=prod.ordering_cost_inr,
                holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
                lead_time_std_days=sup.lead_time_std_days,
            )

            # Distribute realistic statuses across inventory
            mod_val = seed_idx % 17
            if mod_val in (1, 9):  # Critical
                avail = max(4, int(probe.safety_stock * rng.uniform(0.35, 0.85)))
                reserved = min(avail - 1, rng.randint(2, max(3, int(avail * 0.2))))
            elif mod_val in (3, 7, 13):  # Low Stock
                avail = int(probe.safety_stock + (probe.reorder_point - probe.safety_stock) * rng.uniform(0.25, 0.78))
                reserved = rng.randint(3, max(4, int(avail * 0.12)))
            elif mod_val in (11,):  # Overstocked
                avail = int(probe.max_stock_level * rng.uniform(1.12, 1.35))
                reserved = rng.randint(2, max(4, int(avail * 0.05)))
            else:  # Healthy In Stock
                avail = int(probe.reorder_point + (probe.max_stock_level - probe.reorder_point) * rng.uniform(0.22, 0.75))
                reserved = rng.randint(2, max(4, int(avail * 0.08)))

            final_metrics = compute_inventory_metrics(
                available_stock=avail,
                reserved_stock=reserved,
                avg_daily_demand=base_demand,
                demand_std_dev=demand_std,
                lead_time_days=prod.lead_time_days,
                ordering_cost_inr=prod.ordering_cost_inr,
                holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
                lead_time_std_days=sup.lead_time_std_days,
            )

            inv = Inventory(
                organization_id=org_main.id,
                product_id=prod.id,
                warehouse_id=wh.id,
                available_stock=avail,
                reserved_stock=reserved,
                avg_daily_demand=round(base_demand, 2),
                demand_std_dev=demand_std,
                safety_stock=final_metrics.safety_stock,
                reorder_point=final_metrics.reorder_point,
                eoq=final_metrics.eoq,
                max_stock_level=final_metrics.max_stock_level,
                status=final_metrics.status,
                last_restocked_at=now_utc - timedelta(days=rng.randint(2, 24)),
            )
            db.add(inv)
            inventory_rows.append(inv)
        db.flush()

        # Generate 140 days of chronological sales movements for rich time-series forecasting
        # Hero products (first 35) get full 140-day daily series; remaining products get 120-day daily series
        movements_batch: List[InventoryMovement] = []
        for idx, inv in enumerate(inventory_rows):
            prod = next(p for p in products if p.id == inv.product_id)
            days_back = 140 if idx < 45 else 110
            phase = rng.uniform(0, 2 * math.pi)
            trend_slope = rng.uniform(-0.0005, 0.0022)
            # Only generate detailed daily rows for first record per product + extra for top 45
            step_days = 1 if idx < 105 else 3
            for d_offset in range(days_back, 0, -step_days):
                mv_date = today - timedelta(days=d_offset)
                dow = mv_date.weekday()
                weekend_mult = 1.18 if dow in (4, 5) else (0.88 if dow == 6 else 1.0)
                seasonal_wave = 1.0 + 0.16 * math.sin((days_back - d_offset) / 14.0 + phase)
                trend_mult = 1.0 + trend_slope * (days_back - d_offset)
                noise = rng.gauss(1.0, 0.12)
                qty = max(1, int(round(inv.avg_daily_demand * weekend_mult * seasonal_wave * trend_mult * noise)))

                movements_batch.append(
                    InventoryMovement(
                        organization_id=org_main.id,
                        inventory_id=inv.id,
                        product_id=inv.product_id,
                        warehouse_id=inv.warehouse_id,
                        movement_type="OUTBOUND",
                        quantity=qty,
                        unit_price_inr=prod.selling_price_inr,
                        reference_code=f"SO-{mv_date.strftime('%y%m%d')}-{inv.id:03d}",
                        notes="Customer order fulfillment",
                        movement_date=mv_date,
                    )
                )
            # Add recent inbound replenishment movements
            for restock_ago in (45, 22, rng.randint(3, 12)):
                movements_batch.append(
                    InventoryMovement(
                        organization_id=org_main.id,
                        inventory_id=inv.id,
                        product_id=inv.product_id,
                        warehouse_id=inv.warehouse_id,
                        movement_type="INBOUND",
                        quantity=inv.eoq,
                        unit_price_inr=prod.unit_cost_inr,
                        reference_code=f"GRN-{(today - timedelta(days=restock_ago)).strftime('%y%m%d')}-{inv.id:03d}",
                        notes="PO stock receipt",
                        movement_date=today - timedelta(days=restock_ago),
                    )
                )
        db.bulk_save_objects(movements_batch)
        db.flush()

        # 8. Purchase Orders (48 POs across statuses)
        po_statuses = ["Ordered", "In Transit", "In Transit", "Ordered", "Received", "Received", "Delayed"]
        for po_idx in range(1, 49):
            sup = suppliers[(po_idx - 1) % len(suppliers)]
            wh = warehouses[(po_idx - 1) % len(warehouses)]
            status = po_statuses[po_idx % len(po_statuses)]
            order_dt = today - timedelta(days=rng.randint(2, 28))
            expected_dt = order_dt + timedelta(days=max(2, int(round(sup.avg_delivery_days))))
            actual_dt = None
            if status == "Received":
                delay = rng.choice([0, 0, 0, 1, -1])
                actual_dt = expected_dt + timedelta(days=delay)
            elif status == "Delayed":
                expected_dt = today - timedelta(days=rng.randint(1, 3))

            po = PurchaseOrder(
                organization_id=org_main.id,
                po_number=f"PO-2026-{1000 + po_idx}",
                supplier_id=sup.id,
                warehouse_id=wh.id,
                status=status,
                order_date=order_dt,
                expected_delivery_date=expected_dt,
                actual_delivery_date=actual_dt,
                total_amount_inr=0.0,
                notes=f"Scheduled EOQ replenishment for {wh.code}",
            )
            db.add(po)
            db.flush()

            # 2-3 items per PO
            cat_prods = [p for p in products if p.primary_supplier_id == sup.id]
            if not cat_prods:
                cat_prods = products[po_idx : po_idx + 3]
            po_total = 0.0
            for item_p in cat_prods[: rng.randint(1, min(3, len(cat_prods)))]:
                qty = rng.randint(25, 140)
                line_tot = round(qty * item_p.unit_cost_inr, 2)
                po_total += line_tot
                db.add(
                    PurchaseOrderItem(
                        purchase_order_id=po.id,
                        product_id=item_p.id,
                        quantity=qty,
                        unit_cost_inr=item_p.unit_cost_inr,
                        line_total_inr=line_tot,
                    )
                )
            po.total_amount_inr = round(po_total, 2)
        db.flush()

        # 9. Vehicles (8 Indian freight vehicles)
        vehicles: List[Vehicle] = []
        vehicle_specs = [
            ("TS-09-UB-4821", "Tata Prima 28T Container", 28000.0, 2400, 3.8, 38.0),
            ("KA-01-AG-7714", "BharatBenz 16T Reefer", 16000.0, 1500, 4.4, 34.0),
            ("MH-04-DK-3109", "Ashok Leyland 20T Ecomet", 20000.0, 1850, 4.2, 35.0),
            ("TN-11-CX-9023", "Eicher Pro 12T Express", 12000.0, 1100, 5.2, 29.0),
            ("DL-01-GC-5540", "Tata Ultra 14T Urban", 14000.0, 1300, 4.9, 31.0),
            ("TS-07-EQ-2198", "Eicher Pro 9T Last-Mile", 9000.0, 850, 6.1, 26.0),
            ("KA-05-MN-6632", "Mahindra Blazo 25T Haul", 25000.0, 2200, 3.9, 37.0),
            ("MH-43-TR-8410", "BharatBenz 12T City Cargo", 12000.0, 1150, 5.1, 30.0),
        ]
        for idx, (reg, vtype, cap_kg, cap_u, kmpl, cost_km) in enumerate(vehicle_specs):
            v = Vehicle(
                organization_id=org_main.id,
                registration_no=reg,
                vehicle_type=vtype,
                capacity_kg=cap_kg,
                capacity_units=cap_u,
                fuel_efficiency_kmpl=kmpl,
                cost_per_km_inr=cost_km,
                home_warehouse_id=warehouses[idx % len(warehouses)].id,
                status="In Transit" if idx < 3 else "Available",
            )
            db.add(v)
            vehicles.append(v)
        db.flush()

        # 10. Pre-optimized Routes (using real OR-Tools / graph optimizer)
        route_presets = [
            ("RT-SOUTH-01", "South Corridor Multi-Drop Express", warehouses[0], vehicles[0], [0, 1, 2, 5]),
            ("RT-WEST-02", "West Industrial Freight Loop", warehouses[2], vehicles[2], [0, 4, 10, 3]),
            ("RT-NORTH-03", "NCR-Rajasthan Trunk Distribution", warehouses[4], vehicles[4], [7, 8, 11]),
        ]
        saved_routes: List[Route] = []
        for rcode, rname, origin_wh, veh, city_idxs in route_presets:
            dests = []
            for ci in city_idxs:
                c_name, c_lat, c_lng = DESTINATION_CITIES[ci]
                dests.append(
                    {
                        "city": c_name,
                        "lat": c_lat,
                        "lng": c_lng,
                        "demand_kg": rng.randint(1200, 3400),
                        "priority": rng.choice(["High", "Standard", "Critical"]),
                    }
                )
            res = optimize_delivery_route(
                origin={
                    "code": origin_wh.code,
                    "city": origin_wh.city,
                    "latitude": origin_wh.latitude,
                    "longitude": origin_wh.longitude,
                },
                destinations=dests,
                vehicle_capacity_kg=veh.capacity_kg,
                fuel_efficiency_kmpl=veh.fuel_efficiency_kmpl,
                cost_per_km_inr=veh.cost_per_km_inr,
            )
            rt = Route(
                organization_id=org_main.id,
                route_code=rcode,
                name=rname,
                source_warehouse_id=origin_wh.id,
                vehicle_id=veh.id,
                stops_json=dests,
                initial_order_json=res["initial_order"],
                optimized_order_json=res["optimized_order"],
                initial_distance_km=res["initial_distance_km"],
                optimized_distance_km=res["optimized_distance_km"],
                estimated_time_hours=res["estimated_time_hours"],
                estimated_fuel_liters=res["estimated_fuel_liters"],
                estimated_cost_inr=res["estimated_cost_inr"],
                estimated_savings_inr=res["estimated_savings_inr"],
                solver_used=res["solver_used"],
                status="Active",
            )
            db.add(rt)
            saved_routes.append(rt)
        db.flush()

        # 11. Shipments (36 realistic shipments for delivery performance & tracking)
        for s_idx in range(1, 37):
            wh = warehouses[(s_idx - 1) % len(warehouses)]
            dest_city, d_lat, d_lng = DESTINATION_CITIES[(s_idx - 1) % len(DESTINATION_CITIES)]
            if s_idx <= 26:
                st = "Delivered"
                on_time = False if s_idx in (7, 19) else True
                disp = now_utc - timedelta(days=rng.randint(3, 25))
                exp = disp + timedelta(hours=rng.randint(16, 48))
                deliv = exp + timedelta(hours=8 if not on_time else -3)
            elif s_idx <= 33:
                st = "In Transit"
                on_time = None
                disp = now_utc - timedelta(hours=rng.randint(4, 20))
                exp = now_utc + timedelta(hours=rng.randint(6, 30))
                deliv = None
            else:
                st = "Delayed"
                on_time = False
                disp = now_utc - timedelta(hours=40)
                exp = now_utc - timedelta(hours=6)
                deliv = None

            dist = round(rng.uniform(210.0, 980.0), 1)
            db.add(
                Shipment(
                    organization_id=org_main.id,
                    shipment_code=f"SHP-2026-{4000 + s_idx}",
                    origin_warehouse_id=wh.id,
                    destination_city=dest_city,
                    destination_lat=d_lat,
                    destination_lng=d_lng,
                    route_id=saved_routes[s_idx % len(saved_routes)].id,
                    vehicle_id=vehicles[s_idx % len(vehicles)].id,
                    direction="OUTBOUND" if s_idx % 4 != 0 else "INBOUND",
                    priority="Critical" if s_idx % 6 == 0 else ("High" if s_idx % 3 == 0 else "Standard"),
                    weight_kg=round(rng.uniform(450.0, 5400.0), 1),
                    units_count=rng.randint(65, 540),
                    distance_km=dist,
                    estimated_cost_inr=round(dist * rng.uniform(28.0, 36.0), 0),
                    status=st,
                    dispatched_at=disp,
                    expected_arrival_at=exp,
                    delivered_at=deliv,
                    on_time=on_time,
                )
            )
        db.flush()

        # 12. Pre-computed ML Demand Forecasts for top 3 hero products
        for hero_sku in ("EL-101", "EL-104", "HA-302"):
            prod = next(p for p in products if p.sku == hero_sku)
            movs = (
                db.query(InventoryMovement)
                .filter(
                    InventoryMovement.product_id == prod.id,
                    InventoryMovement.movement_type == "OUTBOUND",
                )
                .all()
            )
            hist_records = [{"date": m.movement_date, "demand": m.quantity} for m in movs]
            res = run_demand_forecast(hist_records, horizon_days=30, preferred_model="auto")
            db.add(
                DemandForecast(
                    organization_id=org_main.id,
                    product_id=prod.id,
                    warehouse_id=None,
                    horizon_days=30,
                    model_used=res["model_used"],
                    mae=res["metrics"]["mae"],
                    rmse=res["metrics"]["rmse"],
                    mape=res["metrics"]["mape"],
                    total_predicted_units=res["total_predicted_units"],
                    forecast_series_json=res["forecast_series"],
                    validation_series_json=res["validation_series"],
                    model_comparison_json=res["model_comparison"],
                    forecast_date=today,
                    created_by_user_id=analyst_user.id,
                )
            )
        db.flush()

        # 13. Risk Events (from transparent rule-weighted risk engine)
        sup_dicts = [
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "on_time_delivery_rate": s.on_time_delivery_rate,
                "order_fulfillment_rate": s.order_fulfillment_rate,
                "lead_time_std_days": s.lead_time_std_days,
            }
            for s in suppliers
        ]
        wh_dicts = []
        for w in warehouses:
            used = sum(inv.available_stock + inv.reserved_stock for inv in inventory_rows if inv.warehouse_id == w.id)
            wh_dicts.append(
                {
                    "id": w.id,
                    "code": w.code,
                    "name": w.name,
                    "utilization_pct": round((used / max(1, w.total_capacity_units)) * 100.0, 1),
                }
            )
        inv_dicts = []
        for inv in inventory_rows:
            p = next(pr for pr in products if pr.id == inv.product_id)
            w = next(wh for wh in warehouses if wh.id == inv.warehouse_id)
            eff = max(0, inv.available_stock - inv.reserved_stock)
            inv_dicts.append(
                {
                    "warehouse_id": w.id,
                    "warehouse_code": w.code,
                    "warehouse_name": w.name,
                    "product_sku": p.sku,
                    "product_name": p.name,
                    "available_stock": inv.available_stock,
                    "safety_stock": inv.safety_stock,
                    "status": inv.status,
                    "days_of_supply": round(eff / max(0.1, inv.avg_daily_demand), 1),
                }
            )
        ship_dicts = [
            {
                "shipment_code": s.shipment_code,
                "destination_city": s.destination_city,
                "origin_warehouse_id": s.origin_warehouse_id,
                "status": s.status,
            }
            for s in db.query(Shipment).all()
        ]

        risk_list = evaluate_supply_chain_risks(sup_dicts, wh_dicts, inv_dicts, ship_dicts)
        for r_idx, rk in enumerate(risk_list[:12]):
            db.add(
                RiskEvent(
                    organization_id=org_main.id,
                    code=rk["code"],
                    title=rk["title"],
                    category=rk["category"],
                    severity=rk["severity"],
                    risk_score=rk["risk_score"],
                    affected_entity_type=rk["affected_entity_type"],
                    affected_entity_name=rk["affected_entity_name"],
                    warehouse_id=rk["warehouse_id"],
                    supplier_id=rk["supplier_id"],
                    predicted_impact=rk["predicted_impact"],
                    suggested_mitigation=rk["suggested_mitigation"],
                    scoring_method=rk["scoring_method"],
                    status="Open" if r_idx < 8 else "Monitoring",
                    detected_at=now_utc - timedelta(hours=r_idx * 9),
                )
            )
        db.flush()

        # 14. AI Recommendations (cross-module connected insights)
        crit_inv = [x for x in inv_dicts if x["status"] == "Critical"]
        rec_items = [
            (
                "REC-001",
                "Demand",
                "High",
                "Increase ProBook Enterprise 14 Laptop (EL-101) stock by 15% ahead of 30-day demand wave",
                "Chronological ML demand forecast detects an upward weekday & trend slope across enterprise laptop orders.",
                {"sku": "EL-101", "horizon_days": 30, "projected_lift_pct": 15.2},
                "Raise replenishment PO quantity by 15% above baseline EOQ at HYD-01 and BLR-01.",
                "Prevents ₹14.2L potential lost revenue during peak cycle",
                "Pending",
            ),
            (
                "REC-002",
                "Inventory",
                "Critical",
                f"Replenish {crit_inv[0]['product_sku']} at {crit_inv[0]['warehouse_code']} before safety stock breach" if crit_inv else "Replenish critical SKUs at HYD-01",
                f"{crit_inv[0]['product_name']} has {crit_inv[0]['days_of_supply']} days of supply remaining, below its reorder point." if crit_inv else "Inventory below reorder threshold.",
                {"warehouse": crit_inv[0]["warehouse_code"] if crit_inv else "HYD-01", "days_of_supply": crit_inv[0]["days_of_supply"] if crit_inv else 2.5},
                "Generate expedited EOQ Purchase Order immediately.",
                "Reduces stockout probability from 84% to <5%",
                "Pending",
            ),
            (
                "REC-003",
                "Supplier",
                "High",
                "Review SLA performance for Balanagar Heavy Tooling & MRO (SUP-018)",
                "On-time delivery dropped to 79.4% with ±2.7 day lead-time variance across recent POs.",
                {"supplier_code": "SUP-018", "otd_rate": 79.4, "lead_time_std": 2.7},
                "Reallocate 30% of industrial MRO spend to Peenya Industrial Hardware (SUP-017, 96.1% OTD).",
                "Improves category replenishment reliability by +11.4%",
                "In Progress",
            ),
            (
                "REC-004",
                "Transportation",
                "Medium",
                "Adopt OR-Tools consolidated South Corridor route (RT-SOUTH-01)",
                "Consolidating Hyderabad -> Bengaluru -> Mysuru -> Coimbatore drops eliminates backtracking legs.",
                {"route_code": "RT-SOUTH-01", "distance_saved_km": round(saved_routes[0].initial_distance_km - saved_routes[0].optimized_distance_km, 1)},
                "Dispatch single 28T container along optimized stop sequence.",
                f"Saves est. ₹{int(saved_routes[0].estimated_savings_inr):,} per dispatch cycle",
                "Pending",
            ),
            (
                "REC-005",
                "Risk",
                "High",
                "Mitigate Sriperumbudur Circuit Works (SUP-004) lead-time volatility",
                "Supplier lead-time standard deviation of 2.2 days exposes Chennai electronics stock to stockouts.",
                {"supplier_code": "SUP-004", "otd_rate": 83.5},
                "Increase safety stock Z-buffer to 97.5% service level for SUP-004 components.",
                "Eliminates production-line and fulfillment hold risks",
                "Pending",
            ),
            (
                "REC-006",
                "Inventory",
                "Medium",
                "Rebalance overstocked SKUs from Mumbai Logistics Hub (MUM-01)",
                "Overstocked items at MUM-01 exceed max stock thresholds, tying up working capital.",
                {"warehouse": "MUM-01", "action": "Inter-warehouse transfer"},
                "Transfer surplus stock to CHN-01 and HYD-01 instead of placing new external POs.",
                "Frees ₹6.8L working capital and lowers holding costs",
                "Completed",
            ),
        ]
        for code, mod, prio, title, exp, supp_data, act, imp, st in rec_items:
            db.add(
                Recommendation(
                    organization_id=org_main.id,
                    code=code,
                    module=mod,
                    priority=prio,
                    title=title,
                    explanation=exp,
                    supporting_data_json=supp_data,
                    recommended_action=act,
                    expected_impact=imp,
                    status=st,
                )
            )

        # 15. Notifications
        notif_seed = [
            ("Critical Stock Alert", "Multiple Class-A SKUs fell below safety stock at HYD-01 and BLR-01.", "critical", "Inventory"),
            ("Shipment Delay Warning", "SHP-2026-4034 and 2 other outbound freights are running behind ETA.", "warning", "Transportation"),
            ("ML Forecast Completed", "30-day demand forecast for EL-101, EL-104, HA-302 refreshed successfully.", "success", "Forecasting"),
            ("Supplier SLA Breach", "SUP-018 on-time delivery fell below 80% threshold this week.", "warning", "Suppliers"),
        ]
        for idx, (t, msg, sev, mod) in enumerate(notif_seed):
            db.add(
                Notification(
                    organization_id=org_main.id,
                    user_id=None,
                    title=t,
                    message=msg,
                    severity=sev,
                    module=mod,
                    is_read=idx >= 2,
                    created_at=now_utc - timedelta(hours=idx * 4),
                )
            )

        # 16. Audit Logs
        db.add(
            AuditLog(
                organization_id=org_main.id,
                user_id=admin_user.id,
                actor_email=admin_user.email,
                action="DEMO_SEED_INITIALIZED",
                entity_type="Organization",
                entity_id=str(org_main.id),
                details="Seeded 105 products, 5 warehouses, 20 suppliers, 150 inventory records, 140d history, and ML baselines (DEMO DATA).",
            )
        )

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database(force=True)
    print("NEXUS SCM demo database seeded successfully.")
