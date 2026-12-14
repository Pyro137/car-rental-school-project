import re
from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import ColumnElement, exists, select
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.models import Car, Reservation

EXCLUSION_VIOLATION = "23P01"
DEADLOCK_DETECTED = "40P01"


class InvalidDates(ValueError):
    pass


class CarUnavailable(Exception):
    """The car is missing, inactive, or already booked for the requested dates."""


class PaymentForm(BaseModel):
    car_id: int
    start: date
    end: date
    card_name: str = Field(min_length=1)
    card_number: str
    expiry: str
    cvv: str

    @field_validator("card_number", mode="before")
    @classmethod
    def clean_card_number(cls, value: str) -> str:
        digits = str(value).replace(" ", "")
        if not re.fullmatch(r"\d{16}", digits):
            raise ValueError("Card number must have 16 digits.")
        return digits

    @field_validator("expiry")
    @classmethod
    def check_expiry(cls, value: str) -> str:
        match = re.fullmatch(r"(\d{2})/(\d{2})", value)
        if match is None or not 1 <= int(match.group(1)) <= 12:
            raise ValueError("Expiry must be in MM/YY format.")
        month, year = int(match.group(1)), 2000 + int(match.group(2))
        today = date.today()
        if (year, month) < (today.year, today.month):
            raise ValueError("Card has expired.")
        return value

    @field_validator("cvv")
    @classmethod
    def check_cvv(cls, value: str) -> str:
        if not re.fullmatch(r"\d{3}", value):
            raise ValueError("CVV must have 3 digits.")
        return value

    @property
    def card_last4(self) -> str:
        return self.card_number[-4:]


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


def create_reservation(
    db: Session, *, user_id: int, car_id: int, start: date, end: date, card_last4: str
) -> Reservation:
    validate_dates(start, end)
    car = db.get(Car, car_id)
    if car is None or not car.is_active:
        raise CarUnavailable("This car is not available.")
    reservation = Reservation(
        car_id=car.id,
        user_id=user_id,
        period=Range(start, end),
        total_price=quote(car, start, end),
        card_last4=card_last4,
    )
    db.add(reservation)
    try:
        db.commit()
    except (IntegrityError, OperationalError) as exc:
        db.rollback()
        # Two overlapping inserts can wait for each other while the constraint is checked.
        # PostgreSQL then aborts one of them with a deadlock error instead of 23P01.
        if getattr(exc.orig, "sqlstate", None) in (EXCLUSION_VIOLATION, DEADLOCK_DETECTED):
            raise CarUnavailable("This car was just booked for these dates.") from exc
        raise
    return reservation


def list_for_customer(db: Session, user_id: int) -> Sequence[Reservation]:
    return db.scalars(
        select(Reservation)
        .where(Reservation.user_id == user_id)
        .order_by(Reservation.created_at.desc())
    ).all()


def list_for_company(db: Session, owner_id: int) -> Sequence[Reservation]:
    return db.scalars(
        select(Reservation)
        .join(Car)
        .where(Car.owner_id == owner_id)
        .order_by(Reservation.created_at.desc())
    ).all()


def cancel(db: Session, *, user_id: int, reservation_id: int, today: date | None = None) -> bool:
    today = today or date.today()
    reservation = db.get(Reservation, reservation_id)
    if (
        reservation is None
        or reservation.user_id != user_id
        or reservation.status != "confirmed"
        or reservation.period.lower <= today
    ):
        return False
    reservation.status = "cancelled"
    db.commit()
    return True
