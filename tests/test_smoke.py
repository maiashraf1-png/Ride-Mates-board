def test_areas_endpoint(client):
    response = client.get("/api/areas")
    assert response.status_code == 200
    assert "Nasr City" in response.get_json()


def test_booking_flow_with_helpers(driver, passenger, ride):
    booked = passenger.post(f"/api/rides/{ride}/book")
    assert booked.status_code == 201

    confirmed = driver.post("/api/bookings/1/confirm")
    assert confirmed.status_code == 200

    mine = passenger.get("/api/bookings/mine").get_json()
    assert mine[0]["status"] == "confirmed"
    assert mine[0]["driver_phone"] == "01000000000"
