from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Car
from app.services import booking

# Keeps the prompt short: the model only ever sees the cheapest matching cars.
MAX_CANDIDATES = 20


class RecommendRequest(BaseModel):
    daily_budget: Decimal = Field(gt=0)
    passengers: int = Field(ge=1, le=9)
    start: date
    end: date
    city: str = Field(min_length=1)
    purpose: str = Field(min_length=3, max_length=500)


def find_candidates(db: Session, req: RecommendRequest) -> Sequence[Car]:
    return db.scalars(
        select(Car)
        .where(
            Car.is_active,
            Car.city == req.city,
            Car.daily_price <= req.daily_budget,
            Car.seats >= req.passengers,
            booking.is_available(req.start, req.end),
        )
        .order_by(Car.daily_price)
        .limit(MAX_CANDIDATES)
    ).all()
