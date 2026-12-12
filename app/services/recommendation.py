from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Car
from app.services import booking

# Keeps the prompt short: the model only ever sees the cheapest matching cars.
MAX_CANDIDATES = 20
MAX_RESULTS = 3


class RecommendRequest(BaseModel):
    daily_budget: Decimal = Field(gt=0)
    passengers: int = Field(ge=1, le=9)
    start: date
    end: date
    city: str = Field(min_length=1)
    purpose: str = Field(min_length=3, max_length=500)


@dataclass
class Recommendation:
    items: list[tuple[Car, str]]
    used_fallback: bool
    dropped: int = 0  # ids the model returned that were not candidates


# A ranker gets the candidates and the request and returns (car_id, reason) pairs, best first.
Ranker = Callable[[Sequence[Car], RecommendRequest], list[tuple[int, str]]]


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


def recommend(db: Session, req: RecommendRequest, ranker: Ranker) -> Recommendation:
    candidates = find_candidates(db, req)
    if not candidates:
        return Recommendation(items=[], used_fallback=False)
    by_id = {car.id: car for car in candidates}
    try:
        ranked = ranker(candidates, req)
    except Exception:  # any LLM failure falls back to the cheapest cars
        ranked = []
    # Only ids from our own SQL pre-filter count; anything else the model says is ignored.
    items = [(by_id[car_id], reason) for car_id, reason in ranked if car_id in by_id]
    dropped = sum(1 for car_id, _ in ranked if car_id not in by_id)
    if not items:
        fallback = [(car, "Cheapest car that matches your filters.") for car in candidates]
        return Recommendation(fallback[:MAX_RESULTS], used_fallback=True, dropped=dropped)
    return Recommendation(items[:MAX_RESULTS], used_fallback=False, dropped=dropped)
