def test_passenger_can_request_a_seat(passenger, ride):
    response = passenger.post(f"/api/rides/{ride}/book")
    assert response.status_code == 201