import pytest

from src.app import create_app


@pytest.fixture
def app(tmp_path):
    """A fresh app with its own empty database for every test."""
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
    })
    return app


@pytest.fixture
def client(app):
    """A test client (acts like one browser)."""
    return app.test_client()


def make_user(client, name, email, role, phone="01000000000"):
    """Register a user and log them in on the given client."""
    client.post("/api/register", json={
        "name": name, "email": email, "phone": phone,
        "password": "secret1", "role": role,
    })
    client.post("/api/login", json={"email": email, "password": "secret1"})


@pytest.fixture
def driver(app):
    """A logged-in driver (Ali, phone 01000000000)."""
    c = app.test_client()
    make_user(c, "Ali", "ali@x.com", "driver", "01000000000")
    return c


@pytest.fixture
def passenger(app):
    """A logged-in passenger (Sara, phone 01111111111)."""
    c = app.test_client()
    make_user(c, "Sara", "sara@x.com", "passenger", "01111111111")
    return c


@pytest.fixture
def ride(driver):
    """A published ride with 2 free seats; returns its id (always 1)."""
    driver.post("/api/rides", json={
        "area": "Nasr City", "destination": "ECU Campus", "seats": 2,
        "departure_time": "2099-01-01T08:00",
        "arrival_time": "2099-01-01T08:45",
    })
    return 1
