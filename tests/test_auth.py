import pytest

from src import db

VALID = {
    "name": "Mona",
    "email": "mona@x.com",
    "phone": "01012345678",
    "password": "secret1",
    "role": "passenger",
}


def register(client, **overrides):
    return client.post("/api/register", json={**VALID, **overrides})


def login(client, email=VALID["email"], password=VALID["password"]):
    return client.post("/api/login", json={"email": email, "password": password})


def test_register_success(client):
    res = register(client)
    assert res.status_code == 201


def test_register_duplicate_email(client):
    register(client)
    res = register(client)
    assert res.status_code == 409


@pytest.mark.parametrize("missing", ["name", "email", "phone", "password", "role"])
def test_register_missing_field(client, missing):
    data = {k: v for k, v in VALID.items() if k != missing}
    res = client.post("/api/register", json=data)
    assert res.status_code == 400


def test_login_success(client):
    register(client)
    res = login(client)
    assert res.status_code == 200
    assert res.get_json()["email"] == VALID["email"]


def test_login_wrong_password(client):
    register(client)
    res = login(client, password="wrong123")
    assert res.status_code == 401


def test_login_unknown_email(client):
    res = login(client, email="nobody@x.com")
    assert res.status_code == 401


def test_me_requires_login(client):
    res = client.get("/api/me")
    assert res.status_code == 401


def test_me_after_login(client):
    register(client)
    login(client)
    res = client.get("/api/me")
    assert res.status_code == 200
    assert res.get_json()["email"] == VALID["email"]


def test_logout(client):
    register(client)
    login(client)
    res = client.post("/api/logout")
    assert res.status_code == 200
    assert client.get("/api/me").status_code == 401


def test_password_not_stored_as_plain_text(app, client):
    register(client)
    with app.app_context():
        row = db.get_db().execute(
            "SELECT password_hash FROM users WHERE email = ?", (VALID["email"],)
        ).fetchone()
    assert row["password_hash"] != VALID["password"]
