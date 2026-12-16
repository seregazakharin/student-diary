import pytest
from alembic.config import Config
from fakeredis.aioredis import FakeRedis
from fastapi.testclient import TestClient

from alembic import command
from app.core import cache, config
from app.db import database
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Для каждого теста создаём отдельный дневник
    path = tmp_path / "test.db"
    monkeypatch.setattr(config, "DB_PATH", path)
    command.upgrade(Config("alembic.ini"), "head")
    monkeypatch.setattr(database, "engine", database.make_engine(path))
    monkeypatch.setattr(cache, "redis", FakeRedis(decode_responses=True))
    with TestClient(app) as client:
        yield client


@pytest.fixture
def account():
    return {
        "login": "teacher",
        "password": "test-pass",
        "first_name": "Иван",
        "last_name": "Петров",
    }


@pytest.fixture
def teacher(client, account):
    assert client.post("/auth/register", json=account).status_code == 201
    credentials = {"login": account["login"], "password": account["password"]}
    tokens = client.post("/auth/login", json=credentials).json()
    client.headers["Authorization"] = "Bearer " + tokens["access_token"]
    return client


@pytest.fixture
def diary(teacher):
    data = {
        "/faculties": {"name": "ФКН"},
        "/groups": {"number": "101", "faculty_id": 1, "year": 1},
        "/students": {"first_name": "Анна", "last_name": "Ли", "group_id": 1},
        "/subjects": {
            "name": "Алгебра",
            "passing_score": 100,
            "total_lessons": 10,
        },
    }
    for path, body in data.items():
        response = teacher.post(path, json=body)
        assert response.status_code == 201, response.text
    return teacher
