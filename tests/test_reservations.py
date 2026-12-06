from datetime import date, timedelta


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
