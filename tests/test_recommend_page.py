from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Car, User
from app.services import cars


def days(n: int) -> date:
    return date.today() + timedelta(days=n)


def results_params(**overrides) -> dict:
    params = {
        "daily_budget": "2000",
        "passengers": 2,
        "start": days(5).isoformat(),
        "end": days(8).isoformat(),
        "city": "Adana",
        "purpose": "Weekend trip with friends",
    }
    params.update(overrides)
    return params


def test_list_cities_returns_active_distinct_sorted(
    db: Session, make_user: Callable[..., User], make_car: Callable[..., Car]
) -> None:
    owner = make_user("company")
    make_car(owner, city="Izmir")
    make_car(owner, city="Adana")
    make_car(owner, city="Adana")
    make_car(owner, city="Ankara", is_active=False)

    assert list(cars.list_cities(db)) == ["Adana", "Izmir"]


def test_recommend_form_requires_login(client: TestClient) -> None:
    response = client.get("/recommend", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_recommend_form_for_customer_shows_active_cities(
    client: TestClient,
    make_user: Callable[..., User],
    make_car: Callable[..., Car],
    login: Callable[[User], None],
) -> None:
    owner = make_user("company")
    make_car(owner, city="Adana")
    make_car(owner, city="Istanbul")
    make_car(owner, city="Izmir", is_active=False)

    customer = make_user("customer")
    login(customer)

    response = client.get("/recommend")

    assert response.status_code == 200
    assert 'action="/recommend/results"' in response.text
    assert 'href="/recommend"' in response.text
    assert '<option value="Adana">Adana</option>' in response.text
    assert '<option value="Istanbul">Istanbul</option>' in response.text
    assert "Izmir" not in response.text


def test_recommend_form_forbidden_for_company(
    client: TestClient,
    make_user: Callable[..., User],
    login: Callable[[User], None],
) -> None:
    company = make_user("company")
    login(company)

    response = client.get("/recommend")

    assert response.status_code == 403


def test_results_show_cheapest_car_with_fallback_note(
    client: TestClient,
    make_user: Callable[..., User],
    make_car: Callable[..., Car],
    login: Callable[[User], None],
) -> None:
    owner = make_user("company")
    cheap = make_car(owner, brand="Renault", model="Clio", daily_price=Decimal("900.00"))
    make_car(owner, brand="Toyota", model="Corolla", daily_price=Decimal("1500.00"))
    make_car(owner, brand="BMW", model="X5", daily_price=Decimal("5000.00"))
    login(make_user("customer"))

    response = client.get("/recommend/results", params=results_params())

    assert response.status_code == 200
    assert "Smart ranking is unavailable right now" in response.text
    assert "Renault Clio" in response.text
    assert "900.00 ₺ / day" in response.text
    assert f'href="/cars/{cheap.id}?start={days(5)}&amp;end={days(8)}"' in response.text
    # Over budget, so the SQL pre-filter never shows it.
    assert "BMW X5" not in response.text


def test_results_without_candidates_show_empty_message(
    client: TestClient,
    make_user: Callable[..., User],
    make_car: Callable[..., Car],
    login: Callable[[User], None],
) -> None:
    make_car(make_user("company"), city="Izmir")
    login(make_user("customer"))

    response = client.get("/recommend/results", params=results_params())

    assert response.status_code == 200
    assert "No cars match your budget, group size and dates in Adana." in response.text
    assert "Smart ranking is unavailable" not in response.text


def test_results_with_past_date_return_400(
    client: TestClient,
    make_user: Callable[..., User],
    login: Callable[[User], None],
) -> None:
    login(make_user("customer"))

    response = client.get(
        "/recommend/results",
        params=results_params(start=days(-1).isoformat(), end=days(2).isoformat()),
    )

    assert response.status_code == 400
    assert "Pick-up date cannot be in the past." in response.text


def test_results_forbidden_for_company(
    client: TestClient,
    make_user: Callable[..., User],
    login: Callable[[User], None],
) -> None:
    login(make_user("company"))

    response = client.get("/recommend/results", params=results_params())

    assert response.status_code == 403
