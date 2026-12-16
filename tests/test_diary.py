def test_crud(diary):
    # Фикстура diary создаёт записи через API
    changes = {
        "/faculties": {"name": "ФПМИ"},
        "/groups": {"year": 2},
        "/students": {"last_name": "Ким"},
    }
    for path, fields in changes.items():
        original = diary.get(path).json()[0]
        record_id = original.pop("id")
        updated = original | fields
        response = diary.put(f"{path}/{record_id}", json=updated)
        assert response.status_code == 200
        assert diary.get(path).json() == [updated | {"id": record_id}]

    for path in reversed(changes):
        assert diary.delete(path + "/1").status_code == 204
        assert diary.get(path).json() == []


def test_filters_and_pagination(diary):
    diary.post("/faculties", json={"name": "ФПМИ"})
    page = diary.get("/faculties?limit=1&offset=1").json()
    assert page == [{"id": 2, "name": "ФПМИ"}]
    # Повторный запрос возвращает ту же страницу из кеша
    assert diary.get("/faculties?limit=1&offset=1").json() == page
    assert diary.get("/groups?faculty_id=2").json() == []
    assert diary.get("/students?group_id=1").json()[0]["last_name"] == "Ли"
    assert diary.get("/subjects").json()[0]["name"] == "Алгебра"
    assert diary.get("/students?limit=0").status_code == 422


def test_student_access(diary, account):
    account["login"] = "student"
    user = diary.post("/auth/register", json=account).json()
    student = {
        "first_name": "Анна",
        "last_name": "Ли",
        "group_id": 1,
        "user_id": user["id"],
    }
    assert diary.put("/students/1", json=student).status_code == 200
    credentials = {"login": "student", "password": "test-pass"}
    token = diary.post("/auth/login", json=credentials).json()["access_token"]
    diary.headers["Authorization"] = "Bearer " + token
    assert diary.get("/me").json()["student"]["id"] == 1
    assert diary.delete("/students/1").status_code == 403
