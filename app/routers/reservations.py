from datetime import date

from fastapi import APIRouter, HTTPException, Request

from app.deps import Customer, Db, templates
from app.services import booking, cars
from app.services.booking import InvalidDates

router = APIRouter()


@router.get("/cars/{car_id}/checkout")
def checkout(request: Request, db: Db, user: Customer, car_id: int, start: date, end: date):
    car = cars.get_active_car(db, car_id)
    if car is None:
        raise HTTPException(status_code=404)
    try:
        booking.validate_dates(start, end)
    except InvalidDates as exc:
        return templates.TemplateResponse(
            request,
            "error.html",
            {"title": "Invalid dates", "messages": [str(exc)]},
            status_code=400,
        )
    return templates.TemplateResponse(
        request,
        "reservations/checkout.html",
        {
            "car": car,
            "start": start,
            "end": end,
            "days": booking.rental_days(start, end),
            "total": booking.quote(car, start, end),
        },
    )
