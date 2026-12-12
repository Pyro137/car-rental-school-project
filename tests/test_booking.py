from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.models import Reservation
from app.services import booking
from app.services.booking import CarUnavailable, InvalidDates


def days(n: int) -> date:
    return date.today() + timedelta(days=n)


def test_validate_dates_accepts_future_range():
    booking.validate_dates(days(1), days(3))


def test_validate_dates_accepts_today_as_pick_up():
    booking.validate_dates(days(0), days(1))


def test_validate_dates_rejects_past_pick_up():
    with pytest.raises(InvalidDates, match="Pick-up date cannot be in the past."):
        booking.validate_dates(days(-1), days(2))


@pytest.mark.parametrize("end", [3, 2])
def test_validate_dates_rejects_return_not_after_pick_up(end):
    with pytest.raises(InvalidDates, match="Return date must be after the pick-up date."):
        booking.validate_dates(days(3), days(end))


def test_validate_dates_uses_given_today():
    booking.validate_dates(days(10), days(12), today=days(10))
    with pytest.raises(InvalidDates):
        booking.validate_dates(days(9), days(12), today=days(10))


def test_rental_days():
    assert booking.rental_days(days(10), days(13)) == 3


def test_quote(make_user, make_car):
    car = make_car(make_user("company"), daily_price=Decimal("1200.50"))
    assert booking.quote(car, days(10), days(13)) == Decimal("3601.50")


def reserve(db, customer, car, start: date, end: date):
    return booking.create_reservation(
        db, user_id=customer.id, car_id=car.id, start=start, end=end, card_last4="4242"
    )


def test_create_reservation_saves_total_and_period(db, make_user, make_car):
    customer = make_user()
    car = make_car(make_user("company"), daily_price=Decimal("1200.50"))

    reservation = reserve(db, customer, car, days(10), days(13))

    db.expire_all()
    saved = db.get(Reservation, reservation.id)
    assert saved.total_price == Decimal("3601.50")
    assert saved.period.lower == days(10)
    assert saved.period.upper == days(13)
    assert saved.status == "confirmed"
    assert saved.card_last4 == "4242"
    assert saved.user_id == customer.id


def test_overlapping_reservation_raises_car_unavailable(db, make_user, make_car):
    car = make_car(make_user("company"))
    reserve(db, make_user(), car, days(10), days(13))

    with pytest.raises(CarUnavailable, match="just booked"):
        reserve(db, make_user(), car, days(12), days(15))
    assert db.scalar(select(func.count()).select_from(Reservation)) == 1


def test_reservation_starting_on_return_day_is_accepted(db, make_user, make_car):
    car = make_car(make_user("company"))
    reserve(db, make_user(), car, days(10), days(13))

    reserve(db, make_user(), car, days(13), days(15))

    assert db.scalar(select(func.count()).select_from(Reservation)) == 2


def test_same_dates_allowed_after_cancellation(db, make_user, make_car):
    car = make_car(make_user("company"))
    first = reserve(db, make_user(), car, days(10), days(13))
    first.status = "cancelled"
    db.commit()

    reserve(db, make_user(), car, days(10), days(13))


def test_inactive_car_raises_car_unavailable(db, make_user, make_car):
    car = make_car(make_user("company"), is_active=False)

    with pytest.raises(CarUnavailable, match="not available"):
        reserve(db, make_user(), car, days(10), days(13))


def test_missing_car_raises_car_unavailable(db, make_user):
    with pytest.raises(CarUnavailable):
        booking.create_reservation(
            db, user_id=make_user().id, car_id=99999, start=days(1), end=days(2), card_last4="4242"
        )


def test_create_reservation_rejects_bad_dates(db, make_user, make_car):
    car = make_car(make_user("company"))

    with pytest.raises(InvalidDates):
        reserve(db, make_user(), car, days(-1), days(2))


def payment_data(**overrides) -> dict:
    data = {
        "car_id": 1,
        "start": days(10),
        "end": days(13),
        "card_name": "Test User",
        "card_number": "4242 4242 4242 4242",
        "expiry": f"12/{(date.today().year + 2) % 100:02d}",
        "cvv": "123",
    }
    data.update(overrides)
    return data


def test_payment_form_accepts_valid_card():
    form = booking.PaymentForm(**payment_data())
    assert form.card_number == "4242424242424242"
    assert form.card_last4 == "4242"


@pytest.mark.parametrize(
    "overrides",
    [
        {"card_number": "4242"},
        {"expiry": "13/30"},
        {"expiry": "01/20"},
        {"expiry": "1230"},
        {"cvv": "12"},
        {"card_name": ""},
    ],
)
def test_payment_form_rejects_bad_input(overrides):
    with pytest.raises(ValidationError):
        booking.PaymentForm(**payment_data(**overrides))


def test_list_for_customer_returns_only_own_newest_first(db, make_user, make_car):
    me, other = make_user(), make_user()
    car = make_car(make_user("company"))
    first = reserve(db, me, car, days(10), days(12))
    second = reserve(db, me, car, days(20), days(22))
    reserve(db, other, car, days(30), days(32))

    result = booking.list_for_customer(db, me.id)

    assert [r.id for r in result] == [second.id, first.id]


def test_list_for_company_returns_only_own_reservations_newest_first(
    db, make_user, make_car
) -> None:
    owner = make_user("company")
    other_owner = make_user("company")
    first_customer = make_user()
    second_customer = make_user()
    first = reserve(db, first_customer, make_car(owner), days(10), days(12))
    second = reserve(db, second_customer, make_car(owner), days(20), days(22))
    reserve(db, first_customer, make_car(other_owner), days(10), days(12))

    now = datetime.now(UTC)
    first.created_at = now
    second.created_at = now - timedelta(days=1)
    db.commit()

    result = booking.list_for_company(db, owner.id)

    assert [reservation.id for reservation in result] == [first.id, second.id]


def test_list_for_company_returns_empty_for_other_company(db, make_user, make_car) -> None:
    owner = make_user("company")
    other_owner = make_user("company")
    reserve(db, make_user(), make_car(owner), days(10), days(12))

    assert booking.list_for_company(db, other_owner.id) == []


def test_list_for_company_includes_cancelled_reservations(db, make_user, make_car) -> None:
    owner = make_user("company")
    customer = make_user()
    reservation = reserve(db, customer, make_car(owner), days(10), days(12))
    assert booking.cancel(db, user_id=customer.id, reservation_id=reservation.id)

    result = booking.list_for_company(db, owner.id)

    assert [(item.id, item.status) for item in result] == [(reservation.id, "cancelled")]


def test_cancel_own_reservation(db, make_user, make_car):
    me = make_user()
    reservation = reserve(db, me, make_car(make_user("company")), days(10), days(13))

    assert booking.cancel(db, user_id=me.id, reservation_id=reservation.id) is True
    db.expire_all()
    assert db.get(Reservation, reservation.id).status == "cancelled"


def test_cancel_other_customers_reservation_fails(db, make_user, make_car):
    reservation = reserve(db, make_user(), make_car(make_user("company")), days(10), days(13))

    assert booking.cancel(db, user_id=make_user().id, reservation_id=reservation.id) is False
    db.expire_all()
    assert db.get(Reservation, reservation.id).status == "confirmed"


def test_second_cancel_fails(db, make_user, make_car):
    me = make_user()
    reservation = reserve(db, me, make_car(make_user("company")), days(10), days(13))
    booking.cancel(db, user_id=me.id, reservation_id=reservation.id)

    assert booking.cancel(db, user_id=me.id, reservation_id=reservation.id) is False


def test_cancel_on_pick_up_day_fails(db, make_user, make_car):
    me = make_user()
    reservation = reserve(db, me, make_car(make_user("company")), days(10), days(13))

    assert booking.cancel(db, user_id=me.id, reservation_id=reservation.id, today=days(10)) is False


def test_dates_can_be_rebooked_after_cancel(db, make_user, make_car):
    me = make_user()
    car = make_car(make_user("company"))
    reservation = reserve(db, me, car, days(10), days(13))
    booking.cancel(db, user_id=me.id, reservation_id=reservation.id)

    reserve(db, make_user(), car, days(10), days(13))
