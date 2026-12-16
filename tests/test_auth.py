def test_registration(client, account):
    response = client.post("/auth/register", json=account)
    assert response.status_code == 201
    assert response.json()["is_teacher"] is True
    assert "password_hash" not in response.json()
    assert client.post("/auth/register", json=account).status_code == 409


def test_login(client, account):
    assert client.get("/students").status_code == 401
    client.post("/auth/register", json=account)
    data = {"login": "teacher", "password": "test-pass"}
    response = client.post("/auth/login", json=data)
    assert response.status_code == 200
    assert response.json()["access_token"] != response.json()["refresh_token"]

    data["password"] = "wrong-pass"
    assert client.post("/auth/login", json=data).status_code == 401


def test_refresh(client, account):
    client.post("/auth/register", json=account)
    data = {"login": "teacher", "password": "test-pass"}
    old = client.post("/auth/login", json=data).json()
    body = {"refresh_token": old["refresh_token"]}
    response = client.post("/auth/refresh", json=body)
    assert response.status_code == 200
    assert client.post("/auth/refresh", json=body).status_code == 401
    client.headers["Authorization"] = "Bearer " + old["access_token"]
    assert client.get("/me").status_code == 401
    client.headers["Authorization"] = (
        "Bearer " + response.json()["access_token"]
    )
    assert client.get("/me").status_code == 200


def test_change_password(teacher):
    data = {"old_password": "test-pass", "new_password": "test-pass2"}
    assert teacher.put("/auth/password", json=data).status_code == 204
    assert teacher.get("/me").status_code == 401
    credentials = {"login": "teacher", "password": "test-pass2"}
    assert teacher.post("/auth/login", json=credentials).status_code == 200
