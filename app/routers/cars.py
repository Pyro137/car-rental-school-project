from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse

from app.deps import Db, templates
from app.services import booking, cars
from app.services.cars import CarFilters

router = APIRouter()


@router.get("/cars")
def car_list(request: Request, db: Db, filters: Annotated[CarFilters, Query()]):
    # One query feeds both the list and the map, so they always show the same cars.
    car_rows = cars.list_cars(db, filters)
    return templates.TemplateResponse(
        request,
        "cars/list.html",
        {
            "cars": car_rows,
            "map_points": cars.map_points(car_rows),
            "brands": cars.list_brands(db),
            "filters": filters,
        },
    )


@router.get("/cars/{car_id}")
def car_detail(
    request: Request,
    db: Db,
    car_id: int,
    start: date | None = None,
    end: date | None = None,
) -> HTMLResponse:
    car = cars.get_active_car(db, car_id)
    if car is None:
        raise HTTPException(status_code=404)

    date_error = None
    days = None
    total = None
    if start is not None and end is not None:
        try:
            booking.validate_dates(start, end)
        except booking.InvalidDates as exc:
            date_error = str(exc)
        else:
            days = booking.rental_days(start, end)
            total = booking.quote(car, start, end)

    return templates.TemplateResponse(
        request,
        "cars/detail.html",
        {
            "car": car,
            "start": start,
            "end": end,
            "date_error": date_error,
            "days": days,
            "total": total,
        },
    )
