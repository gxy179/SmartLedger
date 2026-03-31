"""仪表盘路由"""

from fastapi import APIRouter, Depends, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import extract

from ..database import get_db
from ..models import Transaction
from ..services.analyzer import get_summary, get_monthly_trend, get_category_breakdown, get_financial_metrics, detect_anomalies

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request, "active": "dashboard"})


@router.get("/api/dashboard/summary")
async def dashboard_summary(db: Session = Depends(get_db)):
    return get_summary(db)


@router.get("/api/dashboard/trend")
async def dashboard_trend(year: int = Query(None), db: Session = Depends(get_db)):
    return get_monthly_trend(db, year)


@router.get("/api/dashboard/categories")
async def dashboard_categories(tx_type: str = Query("expense"), db: Session = Depends(get_db)):
    return get_category_breakdown(db, tx_type)


@router.get("/api/dashboard/metrics")
async def dashboard_metrics(db: Session = Depends(get_db)):
    return get_financial_metrics(db)


@router.get("/api/dashboard/anomalies")
async def dashboard_anomalies(db: Session = Depends(get_db)):
    return detect_anomalies(db)


@router.get("/api/dashboard/years")
async def available_years(db: Session = Depends(get_db)):
    rows = db.query(extract("year", Transaction.date)).distinct().all()
    years = sorted([int(r[0]) for r in rows if r[0]], reverse=True)
    return {"years": years}
