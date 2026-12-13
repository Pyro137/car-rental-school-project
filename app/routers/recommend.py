from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

from app.deps import Customer, Db, templates
from app.services import booking, cars, recommendation
from app.services.booking import InvalidDates
from app.services.recommendation import RecommendRequest

router = APIRouter()


@router.get("/recommend")
def recommend_form(request: Request, db: Db, user: Customer) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "recommend/form.html",
        {"cities": cars.list_cities(db)},
    )


@router.get("/recommend/results")
def recommend_results(
    request: Request, db: Db, user: Customer, req: Annotated[RecommendRequest, Query()]
) -> HTMLResponse:
    try:
        booking.validate_dates(req.start, req.end)
    except InvalidDates as exc:
        return templates.TemplateResponse(
            request,
            "error.html",
            {"title": "Invalid dates", "messages": [str(exc)]},
            status_code=400,
        )
    result = recommendation.recommend(db, req, recommendation.get_ranker())
    return templates.TemplateResponse(
        request, "recommend/results.html", {"req": req, "result": result}
    )
