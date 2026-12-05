RIDE = {
    "area": "Nasr City", "destination": "ECU Campus", "seats": 2,
    "departure_time": "2099-01-01T08:00",
    "arrival_time": "2099-01-01T08:45",
}


def publish(driver, **changes):
    data = dict(RIDE)
    data.update(changes)
    return driver.post("/api/rides", json=data)


# ---------- US-02: publish a ride ----------

def test_driver_can_publish_ride(driver):
    r = publish(driver)
    assert r.status_code == 201
    assert r.get_json()["id"] == 1


def test_passenger_cannot_publish_ride(passenger):
    assert publish(passenger).status_code == 403


def test_publish_requires_login(client):
    assert publish(client).status_code == 401


def test_publish_rejects_bad_data(driver):
    assert publish(driver, area="Mars").status_code == 400
    assert publish(driver, destination="Mars").status_code == 400
    assert publish(driver, destination="Nasr City").status_code == 400
    assert publish(driver, seats=0).status_code == 400
    assert publish(driver, seats="abc").status_code == 400
    assert publish(driver, departure_time="2000-01-01T08:00").status_code == 400
    assert publish(driver, arrival_time="2099-01-01T07:00").status_code == 400
    assert publish(driver, departure_time="bad").status_code == 400


# ---------- US-03: my rides ----------

def test_my_rides_returns_only_my_rides(app, driver, ride):
    other = app.test_client()
    other.post("/api/register", json={
        "name": "Omar", "email": "omar@x.com", "phone": "01222222222",
        "password": "secret1", "role": "driver"})
    other.post("/api/login", json={"email": "omar@x.com", "password": "secret1"})
    publish(other, area="Maadi")
    mine = driver.get("/api/rides/mine").get_json()
    assert len(mine) == 1
    assert mine[0]["area"] == "Nasr City"


def test_my_rides_is_for_drivers_only(passenger):
    assert passenger.get("/api/rides/mine").status_code == 403


# ---------- US-06 / US-07 / US-08: search ----------

def test_search_without_filters_returns_ride(passenger, ride):
    results = passenger.get("/api/rides").get_json()
    assert len(results) == 1


def test_search_by_area(passenger, ride):
    assert len(passenger.get("/api/rides?area=Nasr City").get_json()) == 1
    assert passenger.get("/api/rides?area=Maadi").get_json() == []


def test_search_by_destination(passenger, ride):
    url = "/api/rides?destination=ECU Campus"
    assert len(passenger.get(url).get_json()) == 1
    assert passenger.get("/api/rides?destination=GUC").get_json() == []


def test_search_by_date(passenger, ride):
    assert len(passenger.get("/api/rides?date=2099-01-01").get_json()) == 1
    assert passenger.get("/api/rides?date=2099-02-02").get_json() == []


def test_search_by_arrive_before(passenger, ride):
    assert len(passenger.get("/api/rides?arrive_before=09:00").get_json()) == 1
    assert passenger.get("/api/rides?arrive_before=08:00").get_json() == []


def test_search_rejects_bad_filters(passenger):
    assert passenger.get("/api/rides?area=Mars").status_code == 400
    assert passenger.get("/api/rides?destination=Mars").status_code == 400
    assert passenger.get("/api/rides?date=nope").status_code == 400
    assert passenger.get("/api/rides?arrive_before=nope").status_code == 400


def test_search_hides_driver_phone(passenger, ride):
    results = passenger.get("/api/rides").get_json()
    assert len(results) >= 1
    assert all("phone" not in item for item in results)   # BR-3


def test_full_ride_is_not_listed(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    driver.post("/api/bookings/1/confirm")
    assert len(driver.get("/api/rides/mine").get_json()) == 1
    # one seat left, so still listed for others; book + confirm the second
    publish(driver, seats=1, area="Maadi")
    passenger_2 = passenger.application.test_client()
    passenger_2.post("/api/register", json={
        "name": "Nour", "email": "nour@x.com", "phone": "01333333333",
        "password": "secret1", "role": "passenger"})
    passenger_2.post("/api/login", json={"email": "nour@x.com", "password": "secret1"})
    passenger_2.post("/api/rides/2/book")
    driver.post("/api/bookings/2/confirm")
    assert passenger_2.get("/api/rides?area=Maadi").get_json() == []


def test_booked_ride_disappears_and_returns_after_cancel(passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    assert passenger.get("/api/rides").get_json() == []
    passenger.post("/api/bookings/1/cancel")
    assert len(passenger.get("/api/rides").get_json()) == 1


# ---------- extra coverage: auth, bookings, notifications ----------

def test_login_wrong_password_and_unknown_email(client, driver):
    bad = client.post("/api/login", json={"email": "ali@x.com", "password": "wrong"})
    assert bad.status_code == 401
    unknown = client.post("/api/login", json={"email": "no@x.com", "password": "x"})
    assert unknown.status_code == 401


def test_me_and_logout(driver):
    assert driver.get("/api/me").get_json()["name"] == "Ali"
    assert driver.post("/api/logout").status_code == 200
    assert driver.get("/api/me").status_code == 401


def test_duplicate_registration_is_rejected(client, driver):
    r = client.post("/api/register", json={
        "name": "Ali", "email": "ali@x.com", "phone": "01000000000",
        "password": "secret1", "role": "driver"})
    assert r.status_code == 409


def test_registration_validation(client):
    assert client.post("/api/register", json={}).status_code == 400
    bad_email = client.post("/api/register", json={
        "name": "A", "email": "bad", "phone": "1",
        "password": "secret1", "role": "driver"})
    assert bad_email.status_code == 400


def test_driver_rejects_booking(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    assert driver.post("/api/bookings/1/reject").status_code == 200
    mine = passenger.get("/api/bookings/mine").get_json()
    assert mine[0]["status"] == "rejected"
    assert mine[0]["driver_phone"] is None


def test_driver_sees_booking_requests(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    reqs = driver.get("/api/bookings/requests").get_json()
    assert len(reqs) == 1
    assert reqs[0]["passenger_phone"] is None   # BR-3: hidden until confirmed


def test_cannot_book_own_ride_or_twice(driver, passenger, ride):
    assert driver.post(f"/api/rides/{ride}/book").status_code == 403
    assert passenger.post(f"/api/rides/{ride}/book").status_code == 201
    assert passenger.post(f"/api/rides/{ride}/book").status_code == 409
    assert passenger.post("/api/rides/99/book").status_code == 404


def test_driver_cancels_ride_and_notifies_passenger(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    r = driver.post(f"/api/rides/{ride}/cancel")
    assert r.status_code == 200
    assert r.get_json()["notified"] == 1
    assert driver.post(f"/api/rides/{ride}/cancel").status_code == 409
    assert passenger.get("/api/rides").get_json() == []


def test_notifications_list_and_mark_read(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    notes = driver.get("/api/notifications").get_json()
    assert len(notes) == 1
    assert notes[0]["is_read"] is False
    assert driver.post("/api/notifications/read").status_code == 200
    assert driver.get("/api/notifications").get_json()[0]["is_read"] is True


def test_cancel_confirmed_booking_frees_seat(driver, passenger, ride):
    passenger.post(f"/api/rides/{ride}/book")
    driver.post("/api/bookings/1/confirm")
    assert passenger.post("/api/bookings/1/cancel").status_code == 200
    assert driver.get("/api/rides/mine").get_json()[0]["free_seats"] == 2
