import re
from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from html import unescape

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.orm import Session

from app.models import Car, Reservation, User
from app.services import cars
from app.services.cars import CarFilters


def days(n: int) -> date:
    return date.today() + timedelta(days=n)


def book(db, car, customer, start: date, end: date, status: str = "confirmed") -> None:
    db.add(
        Reservation(
            car_id=car.id,
            user_id=customer.id,
            period=Range(start, end),
            status=status,
            total_price=Decimal("1000.00"),
            card_last4="4242",
        )
    )
    db.commit()


def add_three_cars(make_user, make_car) -> User:
    owner = make_user("company")
    make_car(owner)  # Fiat Egea: sedan, 5 seats, manual, diesel, 1200.00
    make_car(
        owner,
        brand="Renault",
        model="Clio",
        category="economy",
        transmission="automatic",
        fuel="gasoline",
        daily_price=Decimal("900.00"),
    )
    make_car(
        owner,
        brand="Hyundai",
        model="Tucson",
        category="suv",
        seats=7,
        transmission="automatic",
        fuel="hybrid",
        daily_price=Decimal("2500.00"),
    )
    return owner


def model_names(result) -> list[str]:
    return [car.model for car in result]


# Values are strings because that is how they arrive from the query string.
@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("brand", "Renault", ["Clio"]),
        ("category", "suv", ["Tucson"]),
        ("transmission", "manual", ["Egea"]),
        ("fuel", "hybrid", ["Tucson"]),
        ("min_seats", "7", ["Tucson"]),
        ("min_price", "1200", ["Egea", "Tucson"]),
        ("max_price", "1200", ["Clio", "Egea"]),
    ],
)
def test_single_filter(db, make_user, make_car, field, value, expected):
    add_three_cars(make_user, make_car)
    filters = CarFilters.model_validate({field: value})
    assert model_names(cars.list_cars(db, filters)) == expected


def test_three_filters_together(db, make_user, make_car):
    add_three_cars(make_user, make_car)
    filters = CarFilters.model_validate(
        {"transmission": "automatic", "min_seats": "5", "max_price": "2000"}
    )
    assert model_names(cars.list_cars(db, filters)) == ["Clio"]


def test_blank_fields_list_all_active_cars(db, make_user, make_car):
    add_three_cars(make_user, make_car)
    filters = CarFilters.model_validate(
        {
            "brand": "",
            "category": "",
            "transmission": "",
            "fuel": "",
            "min_seats": "",
            "min_price": "",
            "max_price": "",
        }
    )
    assert model_names(cars.list_cars(db, filters)) == ["Clio", "Egea", "Tucson"]


def test_inactive_car_is_never_listed(db, make_user, make_car):
    owner = add_three_cars(make_user, make_car)
    make_car(owner, brand="Tesla", model="Model 3", fuel="electric", is_active=False)
    assert "Model 3" not in model_names(cars.list_cars(db, CarFilters()))
    assert cars.list_cars(db, CarFilters(brand="Tesla")) == []
    assert cars.list_cars(db, CarFilters(fuel="electric")) == []
    assert "Tesla" not in cars.list_brands(db)


def test_list_brands(db, make_user, make_car):
    owner = add_three_cars(make_user, make_car)
    make_car(owner, model="Doblo")
    assert cars.list_brands(db) == ["Fiat", "Hyundai", "Renault"]


def test_get_active_car(db, make_user, make_car):
    car = make_car(make_user("company"))
    assert cars.get_active_car(db, car.id) is car


def test_get_active_car_missing_or_inactive(db, make_user, make_car):
    inactive = make_car(make_user("company"), is_active=False)
    assert cars.get_active_car(db, inactive.id) is None
    assert cars.get_active_car(db, 99999) is None


def test_detail_page(client, make_user, make_car):
    car = make_car(make_user("company"), image_url="https://example.com/egea.jpg")

    response = client.get(f"/cars/{car.id}")

    assert response.status_code == 200
    assert "Fiat Egea (2023)" in response.text
    assert "Offered by Company 1 · Adana" in response.text
    assert 'src="https://example.com/egea.jpg"' in response.text
    assert "1200.00 ₺" in response.text
    assert f'href="/cars/{car.id}"' in client.get("/cars").text


def test_detail_page_not_found(client, make_user, make_car):
    inactive = make_car(make_user("company"), is_active=False)

    assert client.get("/cars/99999").status_code == 404
    assert client.get(f"/cars/{inactive.id}").status_code == 404


def test_customer_sees_price_preview_from_list_details_link(
    client: TestClient,
    make_user: Callable[..., User],
    make_car: Callable[..., Car],
    login: Callable[[User], None],
) -> None:
    car = make_car(make_user("company"))
    login(make_user())
    start, end = days(10).isoformat(), days(13).isoformat()

    listing = client.get("/cars", params={"start": start, "end": end})
    assert listing.status_code == 200
    details_link = re.search(rf'href="(/cars/{car.id}\?[^"]+)"', listing.text)
    assert details_link is not None

    response = client.get(unescape(details_link[1]))

    assert response.status_code == 200
    assert f'name="start" value="{start}" required' in response.text
    assert f'name="end" value="{end}" required' in response.text
    assert "Check price" in response.text
    assert "3 days · 3600.00 ₺" in response.text
    assert "Book now" in response.text
    assert f'href="/cars/{car.id}/checkout?start={start}&amp;end={end}"' in response.text


def test_guest_sees_price_preview_and_customer_login_message(
    client: TestClient, make_user: Callable[..., User], make_car: Callable[..., Car]
) -> None:
    car = make_car(make_user("company"))

    response = client.get(f"/cars/{car.id}", params={"start": days(10), "end": days(13)})

    assert response.status_code == 200
    assert "3 days · 3600.00 ₺" in response.text
    assert "Log in as a customer to book." in response.text
    assert "Book now" not in response.text


def test_detail_page_shows_inline_warning_for_past_pick_up(
    client: TestClient, make_user: Callable[..., User], make_car: Callable[..., Car]
) -> None:
    car = make_car(make_user("company"))
    start, end = days(-1).isoformat(), days(2).isoformat()

    response = client.get(f"/cars/{car.id}", params={"start": start, "end": end})

    assert response.status_code == 200
    assert 'class="alert alert-danger mt-3"' in response.text
    assert "Pick-up date cannot be in the past." in response.text
    assert f'name="start" value="{start}" required' in response.text
    assert f'name="end" value="{end}" required' in response.text
    assert "Book now" not in response.text
    assert "3 days ·" not in response.text


@pytest.mark.parametrize(("given", "missing"), [("start", "end"), ("end", "start")])
def test_detail_page_keeps_single_date_without_preview(
    client: TestClient,
    make_user: Callable[..., User],
    make_car: Callable[..., Car],
    given: str,
    missing: str,
) -> None:
    car = make_car(make_user("company"))
    selected = days(10).isoformat()

    response = client.get(f"/cars/{car.id}", params={given: selected})

    assert response.status_code == 200
    assert f'name="{given}" value="{selected}" required' in response.text
    assert f'name="{missing}" value="" required' in response.text
    assert "Book now" not in response.text
    assert "Log in as a customer to book." not in response.text


@pytest.mark.parametrize("value", ["", "not-a-date"])
def test_detail_page_rejects_invalid_date_query(
    client: TestClient, make_user: Callable[..., User], make_car: Callable[..., Car], value: str
) -> None:
    car = make_car(make_user("company"))

    response = client.get(f"/cars/{car.id}", params={"start": value, "end": days(13)})

    assert response.status_code == 422
    assert "Invalid input" in response.text


def date_filters(start: date, end: date) -> CarFilters:
    return CarFilters.model_validate({"start": start.isoformat(), "end": end.isoformat()})


def test_reserved_car_hidden_for_overlapping_dates(db, make_user, make_car):
    owner = make_user("company")
    booked = make_car(owner, model="Egea")
    make_car(owner, model="Linea")
    book(db, booked, make_user(), days(10), days(13))

    assert model_names(cars.list_cars(db, date_filters(days(12), days(15)))) == ["Linea"]
    assert model_names(cars.list_cars(db, date_filters(days(8), days(11)))) == ["Linea"]


def test_reserved_car_visible_for_adjacent_dates(db, make_user, make_car):
    car = make_car(make_user("company"))
    book(db, car, make_user(), days(10), days(13))

    # Half-open ranges: a car returned on day 13 can be picked up again on day 13.
    assert model_names(cars.list_cars(db, date_filters(days(13), days(15)))) == ["Egea"]
    assert model_names(cars.list_cars(db, date_filters(days(7), days(10)))) == ["Egea"]


def test_cancelled_reservation_does_not_block(db, make_user, make_car):
    car = make_car(make_user("company"))
    book(db, car, make_user(), days(10), days(13), status="cancelled")

    assert model_names(cars.list_cars(db, date_filters(days(10), days(13)))) == ["Egea"]


def test_without_dates_reserved_car_is_listed(db, make_user, make_car):
    car = make_car(make_user("company"))
    book(db, car, make_user(), days(10), days(13))

    assert model_names(cars.list_cars(db, CarFilters())) == ["Egea"]


@pytest.mark.parametrize(
    "values",
    [
        {"start": days(10).isoformat()},
        {"end": days(10).isoformat()},
        {"start": days(10).isoformat(), "end": days(10).isoformat()},
        {"start": days(10).isoformat(), "end": days(8).isoformat()},
    ],
)
def test_car_filters_reject_bad_date_pairs(values):
    with pytest.raises(ValidationError):
        CarFilters.model_validate(values)


def test_blank_dates_mean_no_date_filter():
    filters = CarFilters.model_validate({"start": "", "end": ""})
    assert filters.start is None
    assert filters.end is None


def test_list_page_with_single_date_returns_422(client):
    response = client.get("/cars", params={"start": days(10).isoformat(), "end": ""})

    assert response.status_code == 422
    assert "Invalid input" in response.text


def test_list_page_keeps_selected_dates_and_carries_them_to_details(
    client: TestClient, make_user, make_car
) -> None:
    car = make_car(make_user("company"))
    start = days(10).isoformat()
    end = days(12).isoformat()

    response = client.get("/cars", params={"start": start, "end": end})

    assert response.status_code == 200
    assert "Fiat Egea" in response.text
    assert f'type="date" id="start" name="start" value="{start}"' in response.text
    assert f'type="date" id="end" name="end" value="{end}"' in response.text
    assert f"Available from {start} to {end}" in response.text
    assert f'href="/cars/{car.id}?start={start}&amp;end={end}"' in response.text


def test_list_page_hides_booked_car_until_return_date(
    client: TestClient, db: Session, make_user, make_car
) -> None:
    owner = make_user("company")
    booked = make_car(owner, model="Egea")
    make_car(owner, model="Linea")
    start, end, next_end = days(10), days(13), days(15)
    book(db, booked, make_user(), start, end)

    overlapping = client.get("/cars", params={"start": start.isoformat(), "end": end.isoformat()})
    adjacent = client.get("/cars", params={"start": end.isoformat(), "end": next_end.isoformat()})

    assert overlapping.status_code == 200
    assert "Fiat Egea" not in overlapping.text
    assert "Fiat Linea" in overlapping.text
    assert adjacent.status_code == 200
    assert "Fiat Egea" in adjacent.text


def test_list_page_with_blank_dates_keeps_plain_details_link(
    client: TestClient, make_user, make_car
) -> None:
    car = make_car(make_user("company"))

    response = client.get("/cars", params={"start": "", "end": ""})

    assert response.status_code == 200
    assert 'name="start" value=""' in response.text
    assert 'name="end" value=""' in response.text
    assert "Available from" not in response.text
    assert f'href="/cars/{car.id}"' in response.text


# A box around İzmir; the default test car is in Adana (37.0, 35.32).
IZMIR_BOX = {"south": "38.0", "west": "26.5", "north": "38.8", "east": "27.6"}


def add_adana_and_izmir_cars(make_user, make_car) -> None:
    owner = make_user("company")
    make_car(owner, model="Egea")
    make_car(owner, model="Linea", city="İzmir", lat=38.42, lng=27.14)


def test_map_box_hides_cars_outside_the_box(db, make_user, make_car):
    add_adana_and_izmir_cars(make_user, make_car)

    assert model_names(cars.list_cars(db, CarFilters.model_validate(IZMIR_BOX))) == ["Linea"]


def test_map_box_works_with_other_filters(db, make_user, make_car):
    add_adana_and_izmir_cars(make_user, make_car)
    box_and_price = {**IZMIR_BOX, "max_price": "1000"}

    assert cars.list_cars(db, CarFilters.model_validate(box_and_price)) == []


def test_blank_map_box_means_no_area_filter(db, make_user, make_car):
    add_adana_and_izmir_cars(make_user, make_car)
    filters = CarFilters.model_validate({"south": "", "west": "", "north": "", "east": ""})

    assert not filters.has_bounds
    assert model_names(cars.list_cars(db, filters)) == ["Egea", "Linea"]


@pytest.mark.parametrize("missing", ["south", "west", "north", "east"])
def test_car_filters_reject_incomplete_map_box(missing):
    values = {key: value for key, value in IZMIR_BOX.items() if key != missing}
    with pytest.raises(ValidationError):
        CarFilters.model_validate(values)


def test_list_page_with_single_map_value_returns_422(client):
    response = client.get("/cars", params={"south": "38.0"})

    assert response.status_code == 422
    assert "Invalid input" in response.text


def test_map_points_are_json_safe(make_user, make_car):
    car = make_car(make_user("company"), daily_price=Decimal("1200.50"))

    assert cars.map_points([car]) == [
        {"id": car.id, "title": "Fiat Egea", "price": "1200.50", "lat": 37.0, "lng": 35.32}
    ]


def test_list_page_gives_the_same_cars_to_list_and_map(client, make_user, make_car):
    add_adana_and_izmir_cars(make_user, make_car)

    response = client.get("/cars", params=IZMIR_BOX)

    assert response.status_code == 200
    assert model_names(response.context["cars"]) == ["Linea"]
    assert response.context["map_points"] == cars.map_points(response.context["cars"])


@pytest.mark.parametrize("box", [IZMIR_BOX, {**IZMIR_BOX, "south": "0.0"}])
def test_list_page_preserves_map_bounds_in_hidden_fields(
    client: TestClient, box: dict[str, str]
) -> None:
    response = client.get("/cars", params=box)

    assert response.status_code == 200
    for name, value in box.items():
        assert f'<input type="hidden" name="{name}" value="{value}">' in response.text
    assert 'id="clear-area"' in response.text
    assert f"const MAP_BOUNDS = [[{box['south']}, 26.5], [38.8, 27.6]];" in response.text


def test_map_box_works_with_brand_filter(
    client: TestClient, make_user: Callable[..., User], make_car: Callable[..., Car]
) -> None:
    add_adana_and_izmir_cars(make_user, make_car)
    owner = make_user("company")
    make_car(owner, brand="Renault", model="Clio", city="İzmir", lat=38.43, lng=27.15)

    response = client.get("/cars", params={**IZMIR_BOX, "brand": "Fiat"})

    assert response.status_code == 200
    assert model_names(response.context["cars"]) == ["Linea"]
