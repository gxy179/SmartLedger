"""财务报表路由"""

from datetime import date, timedelta
from fastapi import APIRouter, Depends, Request, Query
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.report_generator import get_income_statement, get_expense_detail, get_monthly_summary, export_to_excel

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request):
    return templates.TemplateResponse("reports.html", {"request": request, "active": "reports"})


@router.get("/api/reports/income-statement")
async def income_statement(
    start: str = Query(None),
    end: str = Query(None),
    db: Session = Depends(get_db),
):
    start_date, end_date = _parse_date_range(start, end)
    return get_income_statement(db, start_date, end_date)


@router.get("/api/reports/expense-detail")
async def expense_detail(
    start: str = Query(None),
    end: str = Query(None),
    db: Session = Depends(get_db),
):
    start_date, end_date = _parse_date_range(start, end)
    return get_expense_detail(db, start_date, end_date)


@router.get("/api/reports/monthly-summary")
async def monthly_summary(year: int = Query(None), db: Session = Depends(get_db)):
    if not year:
        year = date.today().year
    return get_monthly_summary(db, year)


@router.get("/api/reports/export")
async def export_report(
    report_type: str = Query("income_statement"),
    start: str = Query(None),
    end: str = Query(None),
    year: int = Query(None),
    db: Session = Depends(get_db),
):
    type_name_map = {
        "income_statement": "利润表",
        "expense_detail": "费用明细表",
        "monthly_summary": "月度汇总",
    }

    if report_type == "monthly_summary":
        if not year:
            year = date.today().year
        data = get_monthly_summary(db, year)
    elif report_type == "expense_detail":
        s, e = _parse_date_range(start, end)
        data = get_expense_detail(db, s, e)
    else:
        s, e = _parse_date_range(start, end)
        data = get_income_statement(db, s, e)

    excel_file = export_to_excel(data, report_type)
    filename = f"{type_name_map.get(report_type, '报表')}.xlsx"

    return StreamingResponse(
        excel_file,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


def _parse_date_range(start: str = None, end: str = None) -> tuple[date, date]:
    today = date.today()
    if start:
        try:
            start_date = date.fromisoformat(start)
        except ValueError:
            start_date = today.replace(month=1, day=1)
    else:
        start_date = today.replace(month=1, day=1)

    if end:
        try:
            end_date = date.fromisoformat(end)
        except ValueError:
            end_date = today
    else:
        end_date = today

    return start_date, end_date
