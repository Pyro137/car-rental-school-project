from datetime import date, timedelta

from sqlalchemy import select

from app.models import Reservation


def days(n: int) -> date:
    return date.today() + timedelta(days=n)


def checkout_url(car_id: int, start: int = 10, end: int = 13) -> str:
    return f"/cars/{car_id}/checkout?start={days(start)}&end={days(end)}"


def test_customer_sees_checkout_with_total(client, login, make_user, make_car):
    car = make_car(make_user("company"))
    login(make_user())

    response = client.get(checkout_url(car.id))

    assert response.status_code == 200
    assert "3600.00" in response.text
    assert 'action="/reservations"' in response.text
    assert "Pay and book" in response.text


def test_company_gets_403(client, login, make_user, make_car):
    company = make_user("company")
    car = make_car(company)
    login(company)

    assert client.get(checkout_url(car.id)).status_code == 403


def test_anonymous_is_redirected_to_login(client, make_user, make_car):
    car = make_car(make_user("company"))

    response = client.get(checkout_url(car.id), follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_past_date_returns_400(client, login, make_user, make_car):
    car = make_car(make_user("company"))
    login(make_user())

    response = client.get(checkout_url(car.id, start=-2, end=1))

    assert response.status_code == 400
    assert "Pick-up date cannot be in the past." in response.text


def test_missing_car_returns_404(client, login, make_user):
    login(make_user())

    assert client.get(checkout_url(99999)).status_code == 404


def payment(car_id: int, **overrides) -> dict:
    data = {
        "car_id": car_id,
        "start": days(10),
        "end": days(13),
        "card_name": "Test User",
        "card_number": "4242 4242 4242 4242",
        "expiry": f"12/{(date.today().year + 2) % 100:02d}",
        "cvv": "123",
    }
    data.update(overrides)
    return data


def test_valid_payment_saves_reservation_and_redirects(db, client, login, make_user, make_car):
    car = make_car(make_user("company"))
    customer = make_user()
    login(customer)

    response = client.post("/reservations", data=payment(car.id), follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/reservations"
    db.expire_all()
    reservation = db.scalar(select(Reservation))
    assert reservation.user_id == customer.id
    assert reservation.card_last4 == "4242"


def test_same_payment_twice_returns_409(client, login, make_user, make_car):
    car = make_car(make_user("company"))
    login(make_user())
    client.post("/reservations", data=payment(car.id), follow_redirects=False)

    response = client.post("/reservations", data=payment(car.id), follow_redirects=False)

    assert response.status_code == 409
    assert "Not available" in response.text


def test_short_card_number_returns_422(client, login, make_user, make_car):
    car = make_car(make_user("company"))
    login(make_user())

    response = client.post("/reservations", data=payment(car.id, card_number="4242"))

    assert response.status_code == 422
