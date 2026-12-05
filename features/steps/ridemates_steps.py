import tempfile
from pathlib import Path

from behave import given, when, then

from src.app import create_app

RIDE = {
    "area": "Nasr City",
    "destination": "ECU Campus",
    "seats": 2,
    "departure_time": "2099-01-01T08:00",
    "arrival_time": "2099-01-01T08:45",
}


def _login_new_user(context, name, email, role, phone):
    client = context.app.test_client()
    client.post("/api/register", json={
        "name": name, "email": email, "phone": phone,
        "password": "secret1", "role": role,
    })
    client.post("/api/login", json={"email": email, "password": "secret1"})
    return client


@given("the RideMates app is running")
def step_app_running(context):
    context.tmp = tempfile.TemporaryDirectory()
    context.app = create_app({
        "TESTING": True,
        "DATABASE": str(Path(context.tmp.name) / "behave.db"),
    })
    context.client = context.app.test_client()


@given("a logged-in passenger")
def step_passenger(context):
    context.passenger = _login_new_user(
        context, "Sara", "sara@x.com", "passenger", "01111111111")


@given("a logged-in driver")
def step_driver(context):
    context.driver = _login_new_user(
        context, "Ali", "ali@x.com", "driver", "01000000000")


@given("the driver has published a ride")
def step_driver_published(context):
    context.driver.post("/api/rides", json=RIDE)


@when("the passenger opens the areas list")
def step_open_areas(context):
    context.response = context.client.get("/api/areas")


@when("the passenger tries to publish a ride")
def step_passenger_publish(context):
    context.response = context.passenger.post("/api/rides", json=RIDE)


@when("the driver publishes a ride")
def step_driver_publish(context):
    context.response = context.driver.post("/api/rides", json=RIDE)


@when("the passenger books the ride")
def step_book(context):
    context.response = context.passenger.post("/api/rides/1/book")


@when("the driver confirms the booking")
def step_confirm(context):
    context.response = context.driver.post("/api/bookings/1/confirm")


@then('the list contains "{area}"')
def step_list_contains(context, area):
    assert area in context.response.get_json()


@then("the response status is {code:d}")
def step_status(context, code):
    assert context.response.status_code == code


@then('the passenger sees the booking as "{status}"')
def step_booking_status(context, status):
    mine = context.passenger.get("/api/bookings/mine").get_json()
    assert mine[0]["status"] == status
