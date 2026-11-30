from collections.abc import Generator
import logging
from threading import Lock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()
database_url = settings.database_url
engine_options: dict[str, object] = {"pool_pre_ping": True}
if database_url.startswith(("postgresql://", "postgresql+psycopg://")):
    engine_options["connect_args"] = {"connect_timeout": 3}
elif database_url.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False, "timeout": 30}
engine = create_engine(database_url, **engine_options)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
_demo_lock = Lock()
_demo_initialized = False
logger = logging.getLogger(__name__)


def initialize_demo_database() -> None:
    """Create real, explicitly temporary demo storage when DATABASE_URL is absent."""
    global _demo_initialized
    if settings.storage_mode != "ephemeral_demo" or _demo_initialized:
        return
    with _demo_lock:
        if _demo_initialized:
            return

        from datetime import datetime, timedelta, timezone
        from uuid import UUID

        from app.database.base import Base
        from app.models import Donation, Provider, Recipient, Volunteer

        Base.metadata.create_all(engine)
        now = datetime.now(timezone.utc)
        provider_id = UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01001")
        recipients = [
            ("6a99097a-9eb9-44a2-850b-229a9d4d0001", "Annai Illam Community Kitchen", "Demo Coordinator A", "annai-kitchen@mealrelay.local", "+91 90000 10001", "4 Teynampet Main Road, Chennai, Tamil Nadu 600018", 13.0401, 80.2402, ["cooked_meal", "rice_grains", "curry"], 40, 12),
            ("6a99097a-9eb9-44a2-850b-229a9d4d0002", "Thozhamai Food Collective", "Demo Coordinator B", "thozhamai@mealrelay.local", "+91 90000 10002", "18 Triplicane High Road, Chennai, Tamil Nadu 600005", 13.0588, 80.2750, ["cooked_meal", "bakery", "produce", "curry"], 60, 20),
            ("6a99097a-9eb9-44a2-850b-229a9d4d0003", "Little Plates Foundation", "Demo Coordinator C", "little-plates@mealrelay.local", "+91 90000 10003", "22 Gandhi Nagar, Adyar, Chennai, Tamil Nadu 600020", 13.0067, 80.2572, ["cooked_meal", "rice_grains"], 25, 10),
            ("6a99097a-9eb9-44a2-850b-229a9d4d0004", "Sunrise Neighbourhood Kitchen", "Demo Coordinator D", "sunrise-kitchen@mealrelay.local", "+91 90000 10004", "9 Saidapet West, Chennai, Tamil Nadu 600015", 13.0213, 80.2255, ["cooked_meal", "rice_grains", "curry", "bakery"], 50, 15),
        ]
        volunteers = [
            ("50000000-0000-4000-8000-000000000001", "Arun Kumar", "arun.volunteer@mealrelay.local", "+91 90000 55501", "Mylapore, Chennai", 13.0330, 80.2690, 18, 2),
            ("50000000-0000-4000-8000-000000000002", "Meera Ravi", "meera.volunteer@mealrelay.local", "+91 90000 55502", "T. Nagar, Chennai", 13.0418, 80.2341, 15, 1),
            ("50000000-0000-4000-8000-000000000003", "Karthik S", "karthik.volunteer@mealrelay.local", "+91 90000 55503", "Adyar, Chennai", 13.0067, 80.2570, 22, 2),
        ]

        with SessionLocal.begin() as db:
            if db.get(Provider, provider_id) is None:
                db.add(Provider(
                    id=provider_id, organization_name="Green Leaf Kitchen", contact_name="Demo Provider",
                    email="demo-provider@mealrelay.local", phone="+91 90000 00000",
                    pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018", demo_identity=True,
                ))
            if db.get(Donation, UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01011")) is None:
                db.add(Donation(
                    id=UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01011"), provider_id=provider_id,
                    food_name="Rice and sambar", food_category="cooked_meal", quantity=40, quantity_unit="meals",
                    preparation_at=now - timedelta(minutes=45), pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
                    latitude=13.0418, longitude=80.2341, collection_deadline=now + timedelta(hours=4),
                    input_method="manual", status="available",
                ))
            for row in recipients:
                recipient_id, name, contact, email, phone, address, latitude, longitude, categories, capacity, distance = row
                if db.get(Recipient, UUID(recipient_id)) is None:
                    db.add(Recipient(
                        id=UUID(recipient_id), organization_name=name, contact_name=contact, email=email, phone=phone,
                        address=address, latitude=latitude, longitude=longitude, accepted_food_categories=categories,
                        max_receiving_capacity_meals=capacity, max_pickup_distance_km=distance,
                        availability_status="accepting", is_active=True, demo_identity=True,
                    ))
            for row in volunteers:
                volunteer_id, name, email, phone, address, latitude, longitude, distance, limit = row
                if db.get(Volunteer, UUID(volunteer_id)) is None:
                    db.add(Volunteer(
                        id=UUID(volunteer_id), name=name, email=email, phone=phone, address=address,
                        latitude=latitude, longitude=longitude, max_pickup_distance_km=distance,
                        max_simultaneous_assignments=limit, availability_status="available", is_active=True,
                        demo_identity=True,
                    ))
        _demo_initialized = True
        logger.warning("MealRelay is using ephemeral SQLite demo storage; data may reset on cold start and is not shared between function instances")


def get_db() -> Generator[Session, None, None]:
    initialize_demo_database()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
