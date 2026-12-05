import re
from datetime import datetime

AREAS = [
    "Nasr City", "Heliopolis", "New Cairo", "Maadi", "Zamalek",
    "6th of October", "Sheikh Zayed", "Shorouk", "Madinaty", "Downtown",
]
DESTINATIONS = [
    "ECU Campus", "Cairo University", "Ain Shams University",
    "AUC New Cairo", "GUC",
]
DATETIME_FMT = "%Y-%m-%dT%H:%M"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RuleError(Exception):
    """A business rule was violated."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def parse_dt(value):
    try:
        return datetime.strptime(value, DATETIME_FMT)
    except (TypeError, ValueError):
        raise RuleError("Invalid date/time format (expected YYYY-MM-DDTHH:MM).")


def validate_registration(data):
    required = ["name", "email", "phone", "password", "role"]
    missing = [f for f in required if not str(data.get(f, "")).strip()]
    if missing:
        raise RuleError("Missing required fields: " + ", ".join(missing))
    if not EMAIL_RE.match(data["email"].strip()):
        raise RuleError("Invalid email format.")
    if data["role"] not in ("driver", "passenger"):
        raise RuleError("Role must be driver or passenger.")
    if len(data["password"]) < 6:
        raise RuleError("Password must be at least 6 characters.")


def validate_ride(data, now=None):
    """US-02: valid From/To, seats >= 1, departure in the future,
    arrival after departure."""
    now = now or datetime.now()
    if data.get("area") not in AREAS:
        raise RuleError("Please select a valid 'From' area.")
    destination = data.get("destination") or DESTINATIONS[0]
    if destination not in DESTINATIONS:
        raise RuleError("Please select a valid 'To' destination.")
    if destination == data.get("area"):
        raise RuleError("'From' and 'To' must be different.")
    try:
        seats = int(data.get("seats"))
    except (TypeError, ValueError):
        raise RuleError("Free seats must be a number.")
    if seats < 1:
        raise RuleError("Free seats must be at least 1.")
    dep = parse_dt(data.get("departure_time"))
    arr = parse_dt(data.get("arrival_time"))
    if dep <= now:
        raise RuleError("Departure time must be in the future.")
    if arr <= dep:
        raise RuleError("Arrival time must be after the departure time.")
    return seats


def can_request_seat(ride, passenger_id, has_active_booking):
    """US-10 / US-12 / BR-1: may this passenger request a seat?"""
    if ride["driver_id"] == passenger_id:
        raise RuleError("Drivers cannot book their own ride.", 403)   # BR-2
    if ride["status"] != "active":
        raise RuleError("This ride is no longer available.", 409)
    if ride["free_seats"] <= 0:
        raise RuleError("No seats are available on this ride.", 409)   # BR-1
    if has_active_booking:
        raise RuleError("You already have an active booking on this ride.", 409)


def phone_visible(booking_status):
    """BR-3: phone numbers are shared only for confirmed bookings."""
    return booking_status == "confirmed"
