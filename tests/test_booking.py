from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.services import booking
from app.services.booking import InvalidDates


def days(n: int) -> date:
    return date.today() + timedelta(days=n)


def test_validate_dates_accepts_future_range():
    booking.validate_dates(days(1), days(3))


def test_validate_dates_accepts_today_as_pick_up():
    booking.validate_dates(days(0), days(1))


def test_validate_dates_rejects_past_pick_up():
    with pytest.raises(InvalidDates, match="Pick-up date cannot be in the past."):
        booking.validate_dates(days(-1), days(2))


@pytest.mark.parametrize("end", [3, 2])
def test_validate_dates_rejects_return_not_after_pick_up(end):
    with pytest.raises(InvalidDates, match="Return date must be after the pick-up date."):
        booking.validate_dates(days(3), days(end))


def test_validate_dates_uses_given_today():
    booking.validate_dates(days(10), days(12), today=days(10))
    with pytest.raises(InvalidDates):
        booking.validate_dates(days(9), days(12), today=days(10))


def test_rental_days():
    assert booking.rental_days(days(10), days(13)) == 3


def test_quote(make_user, make_car):
    car = make_car(make_user("company"), daily_price=Decimal("1200.50"))
    assert booking.quote(car, days(10), days(13)) == Decimal("3601.50")
