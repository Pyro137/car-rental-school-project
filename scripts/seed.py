"""Reset the database and load demo data.

Run from the project root:  uv run python -m scripts.seed
"""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine, init_db
from app.models import Car, Reservation
from app.services import auth, booking

PASSWORD = "demo1234"

CITIES = {
    "Adana": (37.0000, 35.3213),
    "Ankara": (39.9334, 32.8597),
    "Istanbul": (41.0082, 28.9784),
    "Izmir": (38.4237, 27.1428),
    "Antalya": (36.8969, 30.7133),
}

# brand, model, year, category, seats, transmission, fuel, daily_price, city, lat_offset, lng_offset
COMPANIES = {
    ("acme@example.com", "Acme Rent"): [
        # Adana – 4 araç
        ("Fiat", "Egea", 2023, "sedan", 5, "manual", "diesel", "1200", "Adana", 0.010, -0.015),
        (
            "Renault",
            "Clio",
            2022,
            "economy",
            5,
            "automatic",
            "gasoline",
            "1100",
            "Adana",
            -0.020,
            0.012,
        ),
        (
            "Toyota",
            "Corolla",
            2021,
            "sedan",
            5,
            "automatic",
            "hybrid",
            "1350",
            "Adana",
            0.005,
            0.020,
        ),
        (
            "Volkswagen",
            "Caddy",
            2020,
            "van",
            7,
            "manual",
            "diesel",
            "1800",
            "Adana",
            -0.015,
            -0.025,
        ),
        # Ankara – 4 araç
        (
            "Hyundai",
            "Tucson",
            2022,
            "suv",
            5,
            "automatic",
            "gasoline",
            "2000",
            "Ankara",
            0.012,
            -0.010,
        ),
        (
            "Dacia",
            "Sandero",
            2021,
            "economy",
            5,
            "manual",
            "gasoline",
            "900",
            "Ankara",
            -0.008,
            0.018,
        ),
        ("Kia", "Sportage", 2023, "suv", 5, "automatic", "hybrid", "2200", "Ankara", 0.025, 0.005),
        ("Ford", "Transit", 2020, "van", 9, "manual", "diesel", "2500", "Ankara", -0.022, -0.008),
        # Istanbul – 5 araç
        (
            "Mercedes-Benz",
            "E-Class",
            2023,
            "luxury",
            5,
            "automatic",
            "gasoline",
            "4500",
            "Istanbul",
            0.015,
            -0.020,
        ),
        (
            "BMW",
            "5 Series",
            2022,
            "luxury",
            5,
            "automatic",
            "gasoline",
            "4800",
            "Istanbul",
            -0.005,
            0.025,
        ),
        (
            "Toyota",
            "Yaris",
            2021,
            "economy",
            5,
            "automatic",
            "gasoline",
            "950",
            "Istanbul",
            0.020,
            0.010,
        ),
        (
            "Renault",
            "Megane",
            2022,
            "sedan",
            5,
            "manual",
            "diesel",
            "1300",
            "Istanbul",
            -0.018,
            -0.012,
        ),
        (
            "Peugeot",
            "3008",
            2021,
            "suv",
            5,
            "automatic",
            "diesel",
            "2100",
            "Istanbul",
            0.008,
            -0.028,
        ),
    ],
    ("speedcar@example.com", "Speed Car"): [
        # Izmir – 5 araç
        ("Seat", "Ibiza", 2020, "economy", 5, "manual", "gasoline", "850", "Izmir", 0.018, -0.022),
        (
            "Volkswagen",
            "Golf",
            2021,
            "sedan",
            5,
            "automatic",
            "diesel",
            "1400",
            "Izmir",
            -0.012,
            0.015,
        ),
        (
            "Nissan",
            "Qashqai",
            2022,
            "suv",
            5,
            "automatic",
            "gasoline",
            "2300",
            "Izmir",
            0.005,
            0.028,
        ),
        ("Ford", "Galaxy", 2020, "van", 7, "automatic", "diesel", "2700", "Izmir", -0.025, -0.005),
        (
            "Tesla",
            "Model 3",
            2023,
            "sedan",
            5,
            "automatic",
            "electric",
            "3500",
            "Izmir",
            0.022,
            -0.010,
        ),
        # Antalya – 4 araç
        (
            "Opel",
            "Corsa",
            2019,
            "economy",
            5,
            "manual",
            "gasoline",
            "800",
            "Antalya",
            -0.010,
            0.020,
        ),
        (
            "Skoda",
            "Octavia",
            2021,
            "sedan",
            5,
            "manual",
            "diesel",
            "1250",
            "Antalya",
            0.015,
            -0.018,
        ),
        (
            "Jeep",
            "Compass",
            2022,
            "suv",
            5,
            "automatic",
            "gasoline",
            "2400",
            "Antalya",
            -0.028,
            0.008,
        ),
        ("Renault", "Kangoo", 2020, "van", 7, "manual", "diesel", "1900", "Antalya", 0.008, 0.025),
    ],
    ("luxeride@example.com", "LuxeRide"): [
        # Istanbul – 4 araç
        (
            "Audi",
            "A6",
            2023,
            "luxury",
            5,
            "automatic",
            "gasoline",
            "5000",
            "Istanbul",
            -0.022,
            0.018,
        ),
        (
            "Porsche",
            "Cayenne",
            2022,
            "luxury",
            5,
            "automatic",
            "hybrid",
            "6500",
            "Istanbul",
            0.028,
            -0.015,
        ),
        (
            "Nissan",
            "Leaf",
            2023,
            "economy",
            5,
            "automatic",
            "electric",
            "1050",
            "Istanbul",
            -0.015,
            -0.028,
        ),
        (
            "Hyundai",
            "Ioniq 5",
            2023,
            "suv",
            5,
            "automatic",
            "electric",
            "2800",
            "Istanbul",
            0.010,
            0.020,
        ),
        # Ankara – 4 araç
        (
            "Mercedes-Benz",
            "Vito",
            2021,
            "van",
            8,
            "automatic",
            "diesel",
            "3200",
            "Ankara",
            0.018,
            -0.025,
        ),
        ("Audi", "Q5", 2022, "suv", 5, "automatic", "hybrid", "3800", "Ankara", -0.015, 0.012),
        (
            "BMW",
            "3 Series",
            2020,
            "sedan",
            5,
            "automatic",
            "gasoline",
            "2900",
            "Ankara",
            0.028,
            -0.008,
        ),
        (
            "Volkswagen",
            "Passat",
            2019,
            "sedan",
            5,
            "manual",
            "diesel",
            "1500",
            "Ankara",
            -0.005,
            -0.022,
        ),
    ],
}


def book(db: Session, user_id: int, model: str, days_ahead: int, length: int) -> Reservation:
    """Book a seed car. Dates count from today, so the demo data never goes out of date."""
    car = db.scalar(select(Car).where(Car.model == model))
    start = date.today() + timedelta(days=days_ahead)
    return booking.create_reservation(
        db,
        user_id=user_id,
        car_id=car.id,
        start=start,
        end=start + timedelta(days=length),
        card_last4="4242",
    )


def add_demo_reservations(db: Session, customer_id: int) -> None:
    # All three cars belong to Acme Rent, so its incoming reservations page is not empty.
    # Renault Clio stays free: the demo script books it live.
    book(db, customer_id, "Egea", days_ahead=10, length=3)
    cancelled = book(db, customer_id, "Corolla", days_ahead=20, length=2)
    booking.cancel(db, user_id=customer_id, reservation_id=cancelled.id)
    book(db, customer_id, "Caddy", days_ahead=30, length=4)


def photo_url(brand: str, model: str) -> str:
    # Photos are in app/static/cars, named like "mercedes-benz-e-class.jpg".
    return f"/static/cars/{brand}-{model}".lower().replace(" ", "-") + ".jpg"


def main() -> None:
    Base.metadata.drop_all(engine)
    init_db()
    with SessionLocal() as db:
        customer = auth.register(
            db,
            email="customer@example.com",
            password=PASSWORD,
            full_name="Demo Customer",
            role="customer",
            company_name=None,
        )
        for (email, name), cars in COMPANIES.items():
            company = auth.register(
                db,
                email=email,
                password=PASSWORD,
                full_name=f"{name} Admin",
                role="company",
                company_name=name,
            )
            for (
                brand,
                model,
                year,
                category,
                seats,
                transmission,
                fuel,
                price,
                city,
                dlat,
                dlng,
            ) in cars:
                lat, lng = CITIES[city]
                db.add(
                    Car(
                        owner_id=company.id,
                        brand=brand,
                        model=model,
                        year=year,
                        category=category,
                        seats=seats,
                        transmission=transmission,
                        fuel=fuel,
                        daily_price=Decimal(price),
                        city=city,
                        lat=lat + dlat,
                        lng=lng + dlng,
                        image_url=photo_url(brand, model),
                    )
                )
        db.commit()
        add_demo_reservations(db, customer.id)
    print("Seed complete.")


if __name__ == "__main__":
    main()
