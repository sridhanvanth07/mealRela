from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.database import session as database
from app.database.base import Base
from app.models import Donation, Provider, Recipient, Volunteer


def _clear_runtime_settings(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("HANDOVER_CODE_SECRET", raising=False)


def test_missing_database_config_selects_explicit_ephemeral_mode(monkeypatch):
    _clear_runtime_settings(monkeypatch)
    settings = Settings(_env_file=None)

    assert settings.storage_mode == "ephemeral_demo"
    assert settings.database_url.startswith("sqlite+pysqlite:///")
    assert settings.handover_code_secret is not None
    assert len(settings.handover_code_secret) >= 32


def test_persistent_database_requires_explicit_handover_secret(monkeypatch):
    _clear_runtime_settings(monkeypatch)
    with pytest.raises(ValidationError, match="HANDOVER_CODE_SECRET is required"):
        Settings(_env_file=None, database_url="postgresql+psycopg://db.example/mealrelay")


def test_ephemeral_database_bootstraps_real_seeded_records(monkeypatch):
    _clear_runtime_settings(monkeypatch)
    settings = Settings(_env_file=None)
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    test_sessions = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(database, "settings", settings)
    monkeypatch.setattr(database, "engine", test_engine)
    monkeypatch.setattr(database, "SessionLocal", test_sessions)
    monkeypatch.setattr(database, "_demo_initialized", False)

    database.initialize_demo_database()
    database.initialize_demo_database()

    with test_sessions() as db:
        assert db.scalar(select(func.count()).select_from(Provider)) == 1
        assert db.scalar(select(func.count()).select_from(Donation)) == 1
        assert db.scalar(select(func.count()).select_from(Recipient)) == 4
        assert db.scalar(select(func.count()).select_from(Volunteer)) == 3

    test_engine.dispose()
