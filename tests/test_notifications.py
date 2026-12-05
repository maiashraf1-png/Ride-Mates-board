"""US-16 / US-17: in-app notifications (run with: python -m pytest tests -v)."""
import pytest

from src.app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "test.db"), "TESTING": True})


def make_client(app, name, role):
    """Register + log in a user, return (client, user_id)."""
    c = app.test_client()
    email = name.lower() + "@test.com"
    c.post("/api/register", json={
        "name": name, "email": email, "phone": "0100000000",
        "password": "secret1", "role": role})
    user = c.post("/api/login", json={"email": email, "password": "secret1"})
    return c, user.get_json()["id"]


@pytest.fixture
def world(app):
    driver, _ = make_client(app, "Driver", "driver")
    ali, _ = make_client(app, "Ali", "passenger")
    sara, _ = make_client(app, "Sara", "passenger")
    ride = driver.post("/api/rides", json={
        "area": "Maadi", "destination": "ECU Campus", "seats": 3,
        "departure_time": "2099-01-01T07:00",
        "arrival_time": "2099-01-01T08:00"}).get_json()["id"]
    return {"driver": driver, "ali": ali, "sara": sara, "ride": ride}


def notes(client):
    return client.get("/api/notifications").get_json()


def book(w, who):
    return w[who].post("/api/rides/%d/book" % w["ride"]).get_json()["id"]


# ---- driver notified on booking request ----
def test_driver_notified_on_booking_request(world):
    book(world, "ali")
    n = notes(world["driver"])
    assert len(n) == 1
    assert "Ali" in n[0]["message"] and "requested" in n[0]["message"]
    assert n[0]["is_read"] is False


# ---- passenger notified on confirm / reject (US-16) ----
def test_passenger_notified_on_confirm(world):
    b = book(world, "ali")
    world["driver"].post("/api/bookings/%d/confirm" % b)
    n = notes(world["ali"])
    assert len(n) == 1 and "confirmed" in n[0]["message"]
    assert "Maadi" in n[0]["message"]            # AC3: ride info included


def test_passenger_notified_on_reject(world):
    b = book(world, "ali")
    world["driver"].post("/api/bookings/%d/reject" % b)
    n = notes(world["ali"])
    assert len(n) == 1 and "rejected" in n[0]["message"]


# ---- driver notified when passenger cancels (US-17 AC2) ----
def test_driver_notified_when_passenger_cancels(world):
    b = book(world, "ali")
    world["ali"].post("/api/bookings/%d/cancel" % b)
    msgs = [n["message"] for n in notes(world["driver"])]
    assert any("cancelled" in m and "Ali" in m for m in msgs)


# ---- all passengers notified when ride cancelled (US-17 AC1) ----
def test_all_passengers_notified_when_ride_cancelled(world):
    book(world, "ali")
    b2 = book(world, "sara")
    world["driver"].post("/api/bookings/%d/confirm" % b2)
    r = world["driver"].post("/api/rides/%d/cancel" % world["ride"])
    assert r.get_json()["notified"] == 2
    for who in ("ali", "sara"):
        assert any("cancelled by the driver" in n["message"]
                   for n in notes(world[who]))


# ---- each user sees only their own notifications ----
def test_user_sees_only_own_notifications(world):
    book(world, "ali")
    assert len(notes(world["driver"])) == 1
    assert notes(world["ali"]) == []
    assert notes(world["sara"]) == []


def test_notifications_require_login(app):
    assert app.test_client().get("/api/notifications").status_code == 401
    assert app.test_client().post("/api/notifications/read").status_code == 401


# ---- mark all as read ----
def test_mark_all_read(world):
    book(world, "ali")
    book(world, "sara")
    assert all(not n["is_read"] for n in notes(world["driver"]))
    r = world["driver"].post("/api/notifications/read")
    assert r.status_code == 200
    assert all(n["is_read"] for n in notes(world["driver"]))


def test_mark_read_affects_only_current_user(world):
    b = book(world, "ali")
    world["driver"].post("/api/bookings/%d/confirm" % b)   # notifies Ali
    world["driver"].post("/api/notifications/read")
    assert all(not n["is_read"] for n in notes(world["ali"]))
