import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models import Reservation
from app.services import booking

ATTEMPTS = 50


def test_only_one_of_parallel_bookings_succeeds(make_user, make_car):
    customer = make_user()
    car = make_car(make_user("company"))
    start = date.today() + timedelta(days=10)
    end = start + timedelta(days=3)
    # One connection per thread, so all attempts really hit the database at the same time.
    engine = create_engine(settings.database_url, pool_size=ATTEMPTS, max_overflow=0)
    Session = sessionmaker(engine)
    barrier = threading.Barrier(ATTEMPTS)

    def attempt(_: int) -> str:
        with Session() as session:
            session.connection()  # check out the connection before the race starts
            barrier.wait()
            try:
                booking.create_reservation(
                    session,
                    user_id=customer.id,
                    car_id=car.id,
                    start=start,
                    end=end,
                    card_last4="4242",
                )
                return "booked"
            except booking.CarUnavailable:
                return "conflict"

    with ThreadPoolExecutor(max_workers=ATTEMPTS) as pool:
        results = list(pool.map(attempt, range(ATTEMPTS)))
    with Session() as session:
        stored = session.scalar(select(func.count()).select_from(Reservation))
    engine.dispose()

    assert results.count("booked") == 1
    assert results.count("conflict") == ATTEMPTS - 1
    assert stored == 1
