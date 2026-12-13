"""Run ten sample recommendation requests and print what comes back.

Run from the project root:  uv run python -m scripts.try_recommend
"""

import time
from datetime import date, timedelta
from decimal import Decimal

from app.db import SessionLocal
from app.services import recommendation
from app.services.recommendation import RecommendRequest

# The free API tier limits how much we can send per minute, so we wait between calls.
PAUSE_SECONDS = 15

# city, daily_budget, passengers, days from today until pick-up, rental days, purpose
CASES = [
    (
        "Istanbul",
        "5000",
        1,
        7,
        2,
        "Business trip, I want to arrive at meetings in a comfortable car",
    ),
    ("Ankara", "3000", 5, 14, 7, "Family holiday with lots of luggage"),
    ("Ankara", "4000", 4, 30, 4, "Winter drive on snowy mountain roads"),
    ("Istanbul", "1500", 2, 5, 3, "City driving where parking spaces are very small"),
    ("Izmir", "4000", 2, 10, 3, "I care about the environment and want low emissions"),
    ("Antalya", "1000", 2, 20, 10, "Cheapest possible car for a student holiday"),
    ("Adana", "2000", 7, 12, 2, "Taking the whole team to a football match"),
    ("Izmir", "3000", 4, 25, 5, "Long road trip along the coast, fuel cost matters"),
    ("Istanbul", "7000", 2, 40, 1, "Wedding day, we want an impressive car"),
    ("Adana", "500", 2, 8, 3, "Short visit to relatives"),
]


def main() -> None:
    today = date.today()
    with SessionLocal() as db:
        for number, (city, budget, passengers, offset, length, purpose) in enumerate(CASES, 1):
            start = today + timedelta(days=offset)
            req = RecommendRequest(
                daily_budget=Decimal(budget),
                passengers=passengers,
                start=start,
                end=start + timedelta(days=length),
                city=city,
                purpose=purpose,
            )
            result = recommendation.recommend(db, req, recommendation.get_ranker())

            print(f"\n{number}. {city}, {budget} TL/day, {passengers} passengers, {length} days")
            print(f"   Purpose: {purpose}")
            if result.items:
                car, reason = result.items[0]
                print(f"   First pick: {car.brand} {car.model} ({car.daily_price} TL)")
                print(f"   Reason: {reason}")
            else:
                print("   First pick: none, no car matches")
            print(f"   used_fallback={result.used_fallback} dropped={result.dropped}")

            if number < len(CASES):
                time.sleep(PAUSE_SECONDS)


if __name__ == "__main__":
    main()
