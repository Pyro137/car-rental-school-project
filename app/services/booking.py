from datetime import date
from decimal import Decimal

from app.models import Car


class InvalidDates(ValueError):
    pass


def validate_dates(start: date, end: date, today: date | None = None) -> None:
    today = today or date.today()
    if start < today:
        raise InvalidDates("Pick-up date cannot be in the past.")
    if end <= start:
        raise InvalidDates("Return date must be after the pick-up date.")


def rental_days(start: date, end: date) -> int:
    return (end - start).days


def quote(car: Car, start: date, end: date) -> Decimal:
    return car.daily_price * rental_days(start, end)
