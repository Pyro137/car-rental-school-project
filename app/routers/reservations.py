from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.deps import Customer, Db, templates
from app.services import booking, cars
from app.services.booking import CarUnavailable, InvalidDates, PaymentForm

router = APIRouter()


def _error(request: Request, title: str, message: str, status_code: int):
    return templates.TemplateResponse(
        request, "error.html", {"title": title, "messages": [message]}, status_code=status_code
    )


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


@router.post("/reservations")
def create(request: Request, db: Db, user: Customer, form: Annotated[PaymentForm, Form()]):
    try:
        booking.create_reservation(
            db,
            user_id=user.id,
            car_id=form.car_id,
            start=form.start,
            end=form.end,
            card_last4=form.card_last4,
        )
    except InvalidDates as exc:
        return _error(request, "Invalid dates", str(exc), 400)
    except CarUnavailable as exc:
        return _error(request, "Not available", str(exc), 409)
    request.session["flash"] = "Reservation confirmed."
    return RedirectResponse("/reservations", status_code=303)


@router.get("/reservations")
def reservation_list(request: Request, db: Db, user: Customer):
    return templates.TemplateResponse(
        request,
        "reservations/list.html",
        {"reservations": booking.list_for_customer(db, user.id), "today": date.today()},
    )


@router.post("/reservations/{reservation_id}/cancel")
def cancel(request: Request, db: Db, user: Customer, reservation_id: int):
    if booking.cancel(db, user_id=user.id, reservation_id=reservation_id):
        request.session["flash"] = "Reservation cancelled."
    else:
        request.session["flash"] = "This reservation cannot be cancelled."
    return RedirectResponse("/reservations", status_code=303)
