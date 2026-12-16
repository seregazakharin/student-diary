"""Сквозной тест с Uvicorn, настоящим Redis и отдельным файлом SQLite"""

import os
import subprocess
import sys

import httpx
import pytest


@pytest.fixture
def api(tmp_path, free_tcp_port):
    env = os.environ.copy()
    env["DB_PATH"] = str(tmp_path / "e2e.db")
    redis_url = env.get("REDIS_URL", "redis://localhost:6379/0")
    env["REDIS_URL"] = redis_url.rsplit("/", 1)[0] + "/1"
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        check=True,
    )

    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--port",
            str(free_tcp_port),
        ],
        env=env,
    )
    try:
        # Пока сервер запускается, httpx повторяет попытку подключения
        url = f"http://127.0.0.1:{free_tcp_port}"
        transport = httpx.HTTPTransport(retries=5)
        with httpx.Client(base_url=url, transport=transport) as client:
            yield client
    finally:
        server.terminate()
        server.wait(timeout=10)


def test_diary(api):
    login = {"login": "teacher", "password": "test-pass"}
    user = login | {"first_name": "Иван", "last_name": "Петров"}
    assert api.post("/auth/register", json=user).status_code == 201
    token = api.post("/auth/login", json=login).json()["access_token"]
    api.headers["Authorization"] = "Bearer " + token

    def create(path, data):
        response = api.post(path, json=data)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    faculty = create("/faculties", {"name": "ФПМИ"})
    group = create(
        "/groups", {"number": "101", "faculty_id": faculty, "year": 1}
    )
    student = create(
        "/students",
        {"first_name": "Пётр", "last_name": "Ким", "group_id": group},
    )
    subject = create(
        "/subjects",
        {"name": "Алгебра", "passing_score": 60, "total_lessons": 10},
    )
    grade_url = f"/students/{student}/grades/{subject}"
    grade = {"score": 28, "lessons_left": 5}
    assert api.put(grade_url, json=grade).status_code == 200
    url = f"/students/{student}/forecast"
    assert api.get(url).json()["at_risk"] == ["Алгебра"]

    grade["score"] = 30
    assert api.put(grade_url, json=grade).status_code == 200
    assert api.get(url).json()["at_risk"] == []

    ranking = api.get("/ranking", params={"group_id": group}).json()
    assert ranking[0]["student_id"] == student
    assert ranking[0]["average"] == 30
