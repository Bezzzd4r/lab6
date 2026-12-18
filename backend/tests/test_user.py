import os
import importlib

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ.setdefault("DB_NAME", "test_db")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from user_backend.__main__ import app
from user_backend.models.base import Base
from user_backend.models.user import User

user_router = importlib.import_module("user_backend.routers.user")

client = TestClient(app)


@pytest.fixture(autouse=True)
def test_database(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    monkeypatch.setattr(
        user_router,
        "Database",
        lambda: TestingSession(),
    )

    yield

    Base.metadata.drop_all(engine)
    engine.dispose()


def test_get_users():
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_unexisted_user():
    response = client.get("/api/v1/users/999999")
    assert response.status_code == 404


def test_create_user():
    response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )

    assert response.status_code == 201
    assert isinstance(response.json(), int)


def test_get_existed_user():
    created = client.post(
        "/api/v1/users/",
        json={"name": "Petr", "age": 21, "male": True},
    )

    user_id = created.json()

    response = client.get(f"/api/v1/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Petr"


def test_update_user():
    created = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )

    user_id = created.json()

    response = client.put(
        f"/api/v1/users/{user_id}",
        json={"name": "Alex", "age": 22},
    )

    assert response.status_code == 204

    updated = client.get(f"/api/v1/users/{user_id}")

    assert updated.json()["name"] == "Alex"
    assert updated.json()["age"] == 22


def test_delete_user():
    created = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )

    user_id = created.json()

    response = client.delete(
        "/api/v1/users",
        params={"user_id": user_id},
    )

    assert response.status_code == 204

    deleted = client.get(f"/api/v1/users/{user_id}")

    assert deleted.status_code == 404
