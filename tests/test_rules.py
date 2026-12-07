"""Unit tests for src/rules.py (business rules BR-1..BR-3 and validation).

These call the rule functions directly, with no Flask involved.
"""
from datetime import datetime

import pytest

from src.rules import (
    RuleError, can_request_seat, parse_dt, phone_visible,
    validate_registration, validate_ride,
)

NOW = datetime(2030, 1, 1, 12, 0)


# ---------- helpers ----------

def good_ride(**changes):
    data = {
        "area": "Nasr City", "destination": "ECU Campus", "seats": 2,
        "departure_time": "2030-01-02T08:00",
        "arrival_time": "2030-01-02T08:45",
    }
    data.update(changes)
    return data


def good_user(**changes):
    data = {
        "name": "Ali", "email": "ali@x.com", "phone": "01000000000",
        "password": "secret1", "role": "driver",
    }
    data.update(changes)
    return data


def ride_row(driver_id=1, status="active", free_seats=2):
    return {"driver_id": driver_id, "status": status, "free_seats": free_seats}


# ---------- can_request_seat (BR-1, BR-2, US-10) ----------

def test_request_seat_succeeds_when_all_rules_pass():
    # returns None and raises nothing
    assert can_request_seat(ride_row(), passenger_id=2,
                            has_active_booking=False) is None


def test_driver_cannot_book_own_ride():  # BR-2
    with pytest.raises(RuleError) as err:
        can_request_seat(ride_row(driver_id=1), 1, False)
    assert err.value.status == 403


def test_full_ride_is_rejected():  # BR-1
    with pytest.raises(RuleError) as err:
        can_request_seat(ride_row(free_seats=0), 2, False)
    assert err.value.status == 409


def test_seats_below_zero_are_rejected():  # BR-1
    with pytest.raises(RuleError):
        can_request_seat(ride_row(free_seats=-1), 2, False)


@pytest.mark.parametrize("status", ["cancelled", "completed"])
def test_inactive_ride_is_rejected(status):
    with pytest.raises(RuleError) as err:
        can_request_seat(ride_row(status=status), 2, False)
    assert err.value.status == 409


def test_duplicate_booking_is_rejected():
    with pytest.raises(RuleError) as err:
        can_request_seat(ride_row(), 2, has_active_booking=True)
    assert err.value.status == 409


# ---------- phone_visible (BR-3) ----------

def test_phone_visible_only_when_confirmed():
    assert phone_visible("confirmed") is True


@pytest.mark.parametrize("status", ["pending", "rejected", "cancelled", "", None])
def test_phone_hidden_for_other_statuses(status):
    assert phone_visible(status) is False


# ---------- validate_ride (US-02) ----------

def test_valid_ride_returns_seat_count():
    assert validate_ride(good_ride(), now=NOW) == 2


def test_seats_given_as_string_number_are_accepted():
    assert validate_ride(good_ride(seats="3"), now=NOW) == 3


def test_missing_destination_defaults_and_passes():
    data = good_ride()
    del data["destination"]
    assert validate_ride(data, now=NOW) == 2


@pytest.mark.parametrize("changes", [
    {"area": "Atlantis"},
    {"area": None},
    {"destination": "Mars University"},
    {"area": "Nasr City", "destination": "Nasr City"},
    {"seats": 0},
    {"seats": -2},
    {"seats": "abc"},
    {"seats": None},
    {"departure_time": "2020-01-01T08:00", "arrival_time": "2020-01-01T09:00"},
    {"arrival_time": "2030-01-02T07:00"},
    {"arrival_time": "2030-01-02T08:00"},
    {"departure_time": "tomorrow"},
])
def test_invalid_ride_is_rejected(changes):
    with pytest.raises(RuleError) as err:
        validate_ride(good_ride(**changes), now=NOW)
    assert err.value.status == 400


# ---------- validate_registration (US-01) ----------

def test_valid_registration_passes():
    assert validate_registration(good_user()) is None


@pytest.mark.parametrize("field", ["name", "email", "phone", "password", "role"])
def test_missing_field_is_rejected(field):
    data = good_user()
    del data[field]
    with pytest.raises(RuleError) as err:
        validate_registration(data)
    assert field in err.value.message


def test_blank_field_counts_as_missing():
    with pytest.raises(RuleError):
        validate_registration(good_user(name="   "))


@pytest.mark.parametrize("email", ["plain", "a@b", "@x.com", "a b@x.com"])
def test_bad_email_is_rejected(email):
    with pytest.raises(RuleError):
        validate_registration(good_user(email=email))


@pytest.mark.parametrize("role", ["admin", "", "Driver", "rider"])
def test_bad_role_is_rejected(role):
    with pytest.raises(RuleError):
        validate_registration(good_user(role=role))


def test_passenger_role_is_allowed():
    assert validate_registration(good_user(role="passenger")) is None


def test_short_password_is_rejected():
    with pytest.raises(RuleError) as err:
        validate_registration(good_user(password="12345"))
    assert "6 characters" in err.value.message


def test_six_character_password_is_accepted():
    assert validate_registration(good_user(password="123456")) is None


# ---------- parse_dt ----------

def test_parse_dt_valid():
    assert parse_dt("2030-05-17T14:30") == datetime(2030, 5, 17, 14, 30)


@pytest.mark.parametrize("value", ["2030-05-17", "17/05/2030 14:30", "", None, 123])
def test_parse_dt_invalid(value):
    with pytest.raises(RuleError) as err:
        parse_dt(value)
    assert err.value.status == 400
