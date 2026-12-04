from datetime import date
from decimal import Decimal

from sqlalchemy import ColumnElement, exists
from sqlalchemy.dialects.postgresql import Range

from app.models import Car, Reservation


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


def is_available(start: date, end: date) -> ColumnElement[bool]:
    """SQL condition: the car has no confirmed reservation overlapping [start, end)."""
    return ~exists().where(
        Reservation.car_id == Car.id,
        Reservation.status == "confirmed",
        Reservation.period.overlaps(Range(start, end)),
    )
