import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.dialects.postgresql import Range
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


def test_deadlock_while_checking_constraint_is_a_conflict(make_user, make_car):
    customer = make_user()
    car = make_car(make_user("company"))
    engine = create_engine(settings.database_url)
    Session = sessionmaker(engine)

    def day(n: int) -> date:
        return date.today() + timedelta(days=n)

    def reservation(start: date, end: date) -> Reservation:
        return Reservation(
            car_id=car.id,
            user_id=customer.id,
            period=Range(start, end),
            total_price=Decimal("1.00"),
            card_last4="1111",
        )

    def book_middle() -> str:
        with Session() as session:
            try:
                booking.create_reservation(
                    session,
                    user_id=customer.id,
                    car_id=car.id,
                    start=day(12),
                    end=day(15),
                    card_last4="4242",
                )
                return "booked"
            except booking.CarUnavailable:
                return "conflict"

    # The holder blocks the middle booking, then waits for it: the two transactions wait for
    # each other, and PostgreSQL aborts the one that has waited longer with a deadlock error.
    with Session() as holder, ThreadPoolExecutor(max_workers=1) as pool:
        holder.add(reservation(day(10), day(13)))
        holder.flush()
        middle = pool.submit(book_middle)
        time.sleep(0.5)
        holder.add(reservation(day(14), day(17)))
        holder.flush()
        holder.commit()
        result = middle.result()
    engine.dispose()

    assert result == "conflict"
