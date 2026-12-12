from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Car, User
from app.services import cars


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
