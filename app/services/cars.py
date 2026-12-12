from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Car
from app.services import booking


class CarFilters(BaseModel):
    brand: str | None = None
    category: str | None = None
    transmission: str | None = None
    fuel: str | None = None
    min_seats: int | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    start: date | None = None
    end: date | None = None
    south: float | None = None
    west: float | None = None
    north: float | None = None
    east: float | None = None

    @field_validator("*", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        # A blank form field arrives as "", which must mean "no filter".
        return None if value == "" else value

    @model_validator(mode="after")
    def check_dates(self):
        if (self.start is None) != (self.end is None):
            raise ValueError("Pick-up and return dates must be given together.")
        if self.start and self.end and self.end <= self.start:
            raise ValueError("Return date must be after the pick-up date.")
        return self

    @model_validator(mode="after")
    def check_bounds(self):
        # A map area is a box; one or two corner values alone cannot describe it.
        bounds = [self.south, self.west, self.north, self.east]
        if any(value is not None for value in bounds) and None in bounds:
            raise ValueError("Map area needs all four values: south, west, north, east.")
        return self

    @property
    def has_bounds(self) -> bool:
        return self.south is not None


def list_cars(db: Session, filters: CarFilters) -> Sequence[Car]:
    stmt = select(Car).where(Car.is_active).order_by(Car.daily_price)
    if filters.brand:
        stmt = stmt.where(Car.brand == filters.brand)
    if filters.category:
        stmt = stmt.where(Car.category == filters.category)
    if filters.transmission:
        stmt = stmt.where(Car.transmission == filters.transmission)
    if filters.fuel:
        stmt = stmt.where(Car.fuel == filters.fuel)
    if filters.min_seats is not None:
        stmt = stmt.where(Car.seats >= filters.min_seats)
    if filters.min_price is not None:
        stmt = stmt.where(Car.daily_price >= filters.min_price)
    if filters.max_price is not None:
        stmt = stmt.where(Car.daily_price <= filters.max_price)
    if filters.start and filters.end:
        stmt = stmt.where(booking.is_available(filters.start, filters.end))
    if filters.has_bounds:
        stmt = stmt.where(
            Car.lat.between(filters.south, filters.north),
            Car.lng.between(filters.west, filters.east),
        )
    return db.scalars(stmt).all()


def map_points(cars: Sequence[Car]) -> list[dict]:
    """Plain, JSON-safe data for the Leaflet markers."""
    return [
        {
            "id": car.id,
            "title": f"{car.brand} {car.model}",
            "price": str(car.daily_price),
            "lat": car.lat,
            "lng": car.lng,
        }
        for car in cars
    ]


def get_active_car(db: Session, car_id: int) -> Car | None:
    car = db.get(Car, car_id)
    return car if car and car.is_active else None


def list_brands(db: Session) -> Sequence[str]:
    return db.scalars(select(Car.brand).where(Car.is_active).distinct().order_by(Car.brand)).all()


def list_cities(db: Session) -> Sequence[str]:
    return db.scalars(select(Car.city).where(Car.is_active).distinct().order_by(Car.city)).all()
