from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import Customer, Db, templates
from app.services import cars

router = APIRouter()


@router.get("/recommend")
def recommend_form(request: Request, db: Db, user: Customer) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "recommend/form.html",
        {"cities": cars.list_cities(db)},
    )
