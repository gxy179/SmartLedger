"""财务报表生成服务"""

from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from ..models import Transaction
import io

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


def get_income_statement(db: Session, start_date: date, end_date: date) -> dict:
    """生成利润表数据"""
    query = db.query(Transaction).filter(
        Transaction.date >= start_date,
        Transaction.date <= end_date,
    )

    income_rows = (
        query.filter(Transaction.type == "income")
        .with_entities(Transaction.category, func.sum(Transaction.amount))
        .group_by(Transaction.category)
        .all()
    )

    expense_rows = (
        query.filter(Transaction.type == "expense")
        .with_entities(Transaction.category, func.sum(Transaction.amount))
        .group_by(Transaction.category)
        .all()
    )

    income_items = [{"category": r[0], "amount": round(abs(r[1]), 2)} for r in income_rows]
    expense_items = [{"category": r[0], "amount": round(abs(r[1]), 2)} for r in expense_rows]

    total_income = sum(item["amount"] for item in income_items)
    total_expense = sum(item["amount"] for item in expense_items)
    net_profit = round(total_income - total_expense, 2)

    return {
        "title": "利润表",
        "period": f"{start_date.isoformat()} 至 {end_date.isoformat()}",
        "income_items": sorted(income_items, key=lambda x: x["amount"], reverse=True),
        "expense_items": sorted(expense_items, key=lambda x: x["amount"], reverse=True),
        "total_income": total_income,
        "total_expense": total_expense,
        "net_profit": net_profit,
    }


def get_expense_detail(db: Session, start_date: date, end_date: date) -> dict:
    """生成费用明细表"""
    rows = (
        db.query(Transaction)
        .filter(
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.type == "expense",
        )
        .order_by(Transaction.date)
        .all()
    )

    items = [tx.to_dict() for tx in rows]
    total = round(sum(abs(tx.amount) for tx in rows), 2)

    category_summary = {}
    for tx in rows:
        cat = tx.category
        category_summary[cat] = round(category_summary.get(cat, 0) + abs(tx.amount), 2)

    return {
        "title": "费用明细表",
        "period": f"{start_date.isoformat()} 至 {end_date.isoformat()}",
        "items": items,
        "total": total,
        "category_summary": dict(sorted(category_summary.items(), key=lambda x: x[1], reverse=True)),
    }


def get_monthly_summary(db: Session, year: int) -> dict:
    """生成月度收支汇总"""
    rows = (
        db.query(
            extract("month", Transaction.date).label("month"),
            Transaction.type,
            func.sum(Transaction.amount),
        )
        .filter(extract("year", Transaction.date) == year)
        .group_by("month", Transaction.type)
        .all()
    )

    monthly_data = {}
    for month_num, tx_type, total in rows:
        m = int(month_num)
        if m not in monthly_data:
            monthly_data[m] = {"month": f"{m}月", "income": 0, "expense": 0}
        monthly_data[m][tx_type] = round(abs(total), 2)

    for m in monthly_data:
        monthly_data[m]["net"] = round(
            monthly_data[m]["income"] - monthly_data[m]["expense"], 2
        )

    result = [monthly_data.get(m, {"month": f"{m}月", "income": 0, "expense": 0, "net": 0}) for m in range(1, 13)]

    return {
        "title": f"{year}年 月度收支汇总",
        "year": year,
        "data": result,
    }


def export_to_excel(report_data: dict, report_type: str) -> io.BytesIO:
    """将报表导出为 Excel"""
    output = io.BytesIO()

    if xlsxwriter is None:
        return output

    workbook = xlsxwriter.Workbook(output, {"in_memory": True})
    worksheet = workbook.add_worksheet("报表")

    title_fmt = workbook.add_format({"bold": True, "font_size": 14, "align": "center"})
    header_fmt = workbook.add_format({"bold": True, "bg_color": "#1a237e", "font_color": "white", "border": 1})
    money_fmt = workbook.add_format({"num_format": "#,##0.00", "border": 1})
    cell_fmt = workbook.add_format({"border": 1})

    worksheet.merge_range("A1:D1", report_data.get("title", "财务报表"), title_fmt)
    worksheet.write("A2", f"期间: {report_data.get('period', '')}")

    if report_type == "income_statement":
        _write_income_statement(worksheet, report_data, header_fmt, cell_fmt, money_fmt)
    elif report_type == "expense_detail":
        _write_expense_detail(worksheet, report_data, header_fmt, cell_fmt, money_fmt)
    elif report_type == "monthly_summary":
        _write_monthly_summary(worksheet, report_data, header_fmt, cell_fmt, money_fmt)

    workbook.close()
    output.seek(0)
    return output


def _write_income_statement(ws, data, hfmt, cfmt, mfmt):
    row = 3
    ws.write(row, 0, "一、收入项目", hfmt)
    ws.write(row, 1, "金额", hfmt)
    row += 1
    for item in data["income_items"]:
        ws.write(row, 0, item["category"], cfmt)
        ws.write(row, 1, item["amount"], mfmt)
        row += 1
    ws.write(row, 0, "收入合计", hfmt)
    ws.write(row, 1, data["total_income"], mfmt)
    row += 2

    ws.write(row, 0, "二、支出项目", hfmt)
    ws.write(row, 1, "金额", hfmt)
    row += 1
    for item in data["expense_items"]:
        ws.write(row, 0, item["category"], cfmt)
        ws.write(row, 1, item["amount"], mfmt)
        row += 1
    ws.write(row, 0, "支出合计", hfmt)
    ws.write(row, 1, data["total_expense"], mfmt)
    row += 2
    ws.write(row, 0, "净利润", hfmt)
    ws.write(row, 1, data["net_profit"], mfmt)


def _write_expense_detail(ws, data, hfmt, cfmt, mfmt):
    row = 3
    headers = ["日期", "描述", "分类", "金额"]
    for col, h in enumerate(headers):
        ws.write(row, col, h, hfmt)
    row += 1
    for item in data["items"]:
        ws.write(row, 0, item["date"], cfmt)
        ws.write(row, 1, item["description"], cfmt)
        ws.write(row, 2, item["category"], cfmt)
        ws.write(row, 3, abs(item["amount"]), mfmt)
        row += 1
    ws.write(row, 0, "合计", hfmt)
    ws.write(row, 3, data["total"], mfmt)


def _write_monthly_summary(ws, data, hfmt, cfmt, mfmt):
    row = 3
    for col, h in enumerate(["月份", "收入", "支出", "净额"]):
        ws.write(row, col, h, hfmt)
    row += 1
    for item in data["data"]:
        ws.write(row, 0, item["month"], cfmt)
        ws.write(row, 1, item["income"], mfmt)
        ws.write(row, 2, item["expense"], mfmt)
        ws.write(row, 3, item["net"], mfmt)
        row += 1
