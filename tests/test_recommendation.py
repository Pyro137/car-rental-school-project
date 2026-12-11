from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.dialects.postgresql import Range

from app.models import Reservation
from app.services import recommendation
from app.services.recommendation import RecommendRequest


def days(n: int) -> date:
    return date.today() + timedelta(days=n)


def make_request(**overrides) -> RecommendRequest:
    values = {
        "daily_budget": "1500",
        "passengers": 4,
        "start": days(10),
        "end": days(13),
        "city": "Adana",
        "purpose": "Weekend family trip to the coast",
    }
    values.update(overrides)
    return RecommendRequest.model_validate(values)


def candidate_models(db, req: RecommendRequest) -> list[str]:
    return [car.model for car in recommendation.find_candidates(db, req)]


def test_candidates_are_matching_cars_sorted_by_price(db, make_user, make_car):
    owner = make_user("company")
    make_car(owner, model="Egea")  # 1200.00
    make_car(owner, brand="Renault", model="Clio", daily_price=Decimal("900.00"))

    assert candidate_models(db, make_request()) == ["Clio", "Egea"]


def test_car_over_budget_is_not_a_candidate(db, make_user, make_car):
    make_car(make_user("company"), daily_price=Decimal("1500.01"))

    assert candidate_models(db, make_request()) == []


def test_budget_equal_to_price_is_a_candidate(db, make_user, make_car):
    make_car(make_user("company"), daily_price=Decimal("1500.00"))

    assert candidate_models(db, make_request()) == ["Egea"]


def test_car_with_too_few_seats_is_not_a_candidate(db, make_user, make_car):
    make_car(make_user("company"))  # 5 seats

    assert candidate_models(db, make_request(passengers=6)) == []
    assert candidate_models(db, make_request(passengers=5)) == ["Egea"]


def test_car_in_another_city_is_not_a_candidate(db, make_user, make_car):
    make_car(make_user("company"), city="İzmir", lat=38.42, lng=27.14)

    assert candidate_models(db, make_request()) == []


def test_inactive_car_is_not_a_candidate(db, make_user, make_car):
    make_car(make_user("company"), is_active=False)

    assert candidate_models(db, make_request()) == []


def test_car_booked_for_those_dates_is_not_a_candidate(db, make_user, make_car):
    car = make_car(make_user("company"))
    db.add(
        Reservation(
            car_id=car.id,
            user_id=make_user().id,
            period=Range(days(12), days(15)),
            total_price=Decimal("3600.00"),
            card_last4="4242",
        )
    )
    db.commit()

    assert candidate_models(db, make_request()) == []
    # Half-open ranges: the car is free again from its return day.
    assert candidate_models(db, make_request(start=days(15), end=days(17))) == ["Egea"]


def test_candidates_are_capped(db, make_user, make_car):
    owner = make_user("company")
    for i in range(recommendation.MAX_CANDIDATES + 1):
        make_car(owner, model=f"Egea {i}", daily_price=Decimal(1000 + i))

    candidates = recommendation.find_candidates(db, make_request())

    assert len(candidates) == recommendation.MAX_CANDIDATES
    assert "Egea 20" not in [car.model for car in candidates]


@pytest.mark.parametrize(
    "overrides",
    [
        {"daily_budget": "0"},
        {"passengers": 0},
        {"passengers": 10},
        {"city": ""},
        {"purpose": "ab"},
        {"purpose": "x" * 501},
    ],
)
def test_recommend_request_rejects_bad_values(overrides):
    with pytest.raises(ValidationError):
        make_request(**overrides)
