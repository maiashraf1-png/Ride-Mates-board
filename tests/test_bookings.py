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