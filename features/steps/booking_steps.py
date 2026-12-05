from behave import then, when


@when("the driver tries to book their own ride")
def step_driver_books(context):
    context.response = context.driver.post("/api/rides/1/book")


@when('the driver chooses to "{action}" the booking')
def step_driver_action(context, action):
    if action == "confirm":
        context.driver.post("/api/bookings/1/confirm")


@when("the passenger cancels the booking")
def step_cancel_booking(context):
    context.passenger.post("/api/bookings/1/cancel")


@when("the driver cancels the ride")
def step_cancel_ride(context):
    context.driver.post("/api/rides/1/cancel")


@then("the driver phone is hidden")
def step_phone_hidden(context):
    mine = context.passenger.get("/api/bookings/mine").get_json()
    assert mine[0]["driver_phone"] is None


@then("the driver phone is shown")
def step_phone_shown(context):
    mine = context.passenger.get("/api/bookings/mine").get_json()
    assert mine[0]["driver_phone"] == "01000000000"


@then("the ride has {count:d} free seats")
def step_free_seats(context, count):
    rides = context.driver.get("/api/rides/mine").get_json()
    assert rides[0]["free_seats"] == count


@then("the search shows no rides")
def step_no_rides(context):
    assert context.passenger.get("/api/rides").get_json() == []
