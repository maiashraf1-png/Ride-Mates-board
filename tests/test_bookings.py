from tests.conftest import make_user


def test_passenger_can_request_a_seat(passenger, ride):
    response = passenger.post(f"/api/rides/{ride}/book")
    assert response.status_code == 201


def seats(driver):
    return driver.get("/api/rides/mine").get_json()[0]["free_seats"]


def test_request_is_pending_and_keeps_seats(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    booking = passenger.get("/api/bookings/mine").get_json()[0]
    assert booking["status"] == "pending"
    assert seats(driver) == 2


def test_cannot_book_the_same_ride_twice(passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    second = passenger.post(f"/api/rides/{ride}/book")
    assert second.status_code == 409


def test_driver_cannot_book_own_ride(driver, ride):
    response = driver.post(f"/api/rides/{ride}/book")
    assert response.status_code == 403


def test_confirm_takes_one_seat_and_shows_phones(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    response = driver.post("/api/bookings/1/confirm")
    booking = passenger.get("/api/bookings/mine").get_json()[0]
    request = driver.get("/api/bookings/requests").get_json()[0]
    assert response.status_code == 200
    assert seats(driver) == 1
    assert booking["driver_phone"] == "01000000000"
    assert request["passenger_phone"] == "01111111111"


def test_seats_never_go_below_zero(app, driver, passenger):
    driver.post("/api/rides", json={
        "area": "Nasr City", "seats": 1,
        "departure_time": "2099-01-01T08:00",
        "arrival_time": "2099-01-01T08:45",
    })
    other = app.test_client()
    make_user(other, "Mona", "mona@x.com", "passenger")
    passenger.post("/api/rides/1/book")
    other.post("/api/rides/1/book")
    first = driver.post("/api/bookings/1/confirm")
    second = driver.post("/api/bookings/2/confirm")
    assert first.status_code == 200
    assert second.status_code == 409
    assert seats(driver) == 0


def test_reject_keeps_seats(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    response = driver.post("/api/bookings/1/reject")
    assert response.status_code == 200
    assert seats(driver) == 2


def test_cancel_confirmed_booking_returns_seat(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    driver.post("/api/bookings/1/confirm")
    response = passenger.post("/api/bookings/1/cancel")
    assert response.status_code == 200
    assert seats(driver) == 2


def test_cancel_pending_booking_keeps_seats(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    response = passenger.post("/api/bookings/1/cancel")
    assert response.status_code == 200
    assert seats(driver) == 2


def test_cannot_touch_someone_elses_booking(app, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    other_passenger = app.test_client()
    make_user(other_passenger, "Mona", "mona@x.com", "passenger")
    other_driver = app.test_client()
    make_user(other_driver, "Omar", "omar@x.com", "driver")
    cancel = other_passenger.post("/api/bookings/1/cancel")
    confirm = other_driver.post("/api/bookings/1/confirm")
    assert cancel.status_code == 404
    assert confirm.status_code == 404


def test_cancel_ride_cancels_bookings_and_hides_ride(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    response = driver.post(f"/api/rides/{ride}/cancel")
    booking = passenger.get("/api/bookings/mine").get_json()[0]
    search = passenger.get("/api/rides").get_json()
    assert response.status_code == 200
    assert booking["status"] == "cancelled"
    assert search == []
