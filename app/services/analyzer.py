"""财务分析与异常检测服务"""

from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from ..models import Transaction
import statistics


def get_summary(db: Session) -> dict:
    """获取全局汇总数据"""
    total_income = db.query(func.sum(Transaction.amount)).filter(Transaction.type == "income").scalar() or 0
    total_expense = db.query(func.sum(Transaction.amount)).filter(Transaction.type == "expense").scalar() or 0
    total_count = db.query(func.count(Transaction.id)).scalar() or 0
    anomaly_count = db.query(func.count(Transaction.id)).filter(Transaction.is_anomaly == True).scalar() or 0

    return {
        "total_income": round(abs(total_income), 2),
        "total_expense": round(abs(total_expense), 2),
        "net_profit": round(abs(total_income) - abs(total_expense), 2),
        "total_count": total_count,
        "anomaly_count": anomaly_count,
    }


def get_monthly_trend(db: Session, year: int = None) -> dict:
    """月度收支趋势"""
    query = db.query(
        extract("year", Transaction.date).label("year"),
        extract("month", Transaction.date).label("month"),
        Transaction.type,
        func.sum(Transaction.amount),
    )
    if year:
        query = query.filter(extract("year", Transaction.date) == year)
    rows = query.group_by("year", "month", Transaction.type).order_by("year", "month").all()

    trend = {}
    for y, m, tx_type, total in rows:
        key = f"{int(y)}-{int(m):02d}"
        if key not in trend:
            trend[key] = {"month": key, "income": 0, "expense": 0}
        trend[key][tx_type] = round(abs(total), 2)

    data = list(trend.values())
    data.sort(key=lambda x: x["month"])

    return {"months": [d["month"] for d in data], "income": [d["income"] for d in data], "expense": [d["expense"] for d in data]}


def get_category_breakdown(db: Session, tx_type: str = "expense") -> dict:
    """按类别汇总"""
    rows = (
        db.query(Transaction.category, func.sum(Transaction.amount))
        .filter(Transaction.type == tx_type)
        .group_by(Transaction.category)
        .all()
    )
    items = [{"name": r[0], "value": round(abs(r[1]), 2)} for r in rows]
    items.sort(key=lambda x: x["value"], reverse=True)
    return {"items": items, "type": tx_type}


def get_financial_metrics(db: Session) -> list[dict]:
    """计算关键财务指标"""
    summary = get_summary(db)
    income = summary["total_income"]
    expense = summary["total_expense"]
    net = summary["net_profit"]

    metrics = []

    if income > 0:
        profit_margin = round((net / income) * 100, 1)
        metrics.append({
            "name": "净利润率",
            "value": f"{profit_margin}%",
            "description": "净利润占总收入的百分比",
            "status": "good" if profit_margin > 10 else ("warning" if profit_margin > 0 else "danger"),
        })

    if expense > 0:
        income_expense_ratio = round(income / expense, 2)
        metrics.append({
            "name": "收入支出比",
            "value": f"{income_expense_ratio}",
            "description": "每1元支出对应的收入",
            "status": "good" if income_expense_ratio > 1.2 else ("warning" if income_expense_ratio > 1 else "danger"),
        })

    categories = get_category_breakdown(db, "expense")
    if categories["items"]:
        top_cat = categories["items"][0]
        top_ratio = round((top_cat["value"] / expense) * 100, 1) if expense > 0 else 0
        metrics.append({
            "name": "最大支出类别",
            "value": f"{top_cat['name']} ({top_ratio}%)",
            "description": f"金额: ¥{top_cat['value']:,.2f}",
            "status": "warning" if top_ratio > 50 else "good",
        })

    trend = get_monthly_trend(db)
    if len(trend["income"]) >= 2:
        last = trend["income"][-1]
        prev = trend["income"][-2]
        if prev > 0:
            growth = round(((last - prev) / prev) * 100, 1)
            metrics.append({
                "name": "收入环比增长",
                "value": f"{growth:+.1f}%",
                "description": f"上月 ¥{prev:,.2f} → 本月 ¥{last:,.2f}",
                "status": "good" if growth > 0 else "danger",
            })

    return metrics


def detect_anomalies(db: Session) -> list[dict]:
    """检测异常交易"""
    transactions = db.query(Transaction).all()
    if len(transactions) < 5:
        return []

    amounts = [abs(tx.amount) for tx in transactions]
    mean_amount = statistics.mean(amounts)
    stdev_amount = statistics.stdev(amounts) if len(amounts) > 1 else 0
    threshold = mean_amount + 3 * stdev_amount

    anomalies = []

    for tx in transactions:
        reasons = []

        if abs(tx.amount) > threshold and stdev_amount > 0:
            reasons.append(f"金额异常偏高 (均值¥{mean_amount:,.0f}, 该笔¥{abs(tx.amount):,.0f})")

        if abs(tx.amount) == 0:
            reasons.append("金额为零")

        if reasons:
            tx.is_anomaly = True
            tx.anomaly_reason = "; ".join(reasons)
            anomalies.append({
                "id": tx.id,
                "date": tx.date.isoformat() if tx.date else "",
                "description": tx.description,
                "amount": tx.amount,
                "reasons": reasons,
            })

    # 检测重复记录
    seen = {}
    for tx in transactions:
        key = f"{tx.date}_{tx.description}_{tx.amount}"
        if key in seen:
            reason = "疑似重复记录"
            tx.is_anomaly = True
            tx.anomaly_reason = (tx.anomaly_reason + "; " + reason) if tx.anomaly_reason else reason
            if not any(a["id"] == tx.id for a in anomalies):
                anomalies.append({
                    "id": tx.id,
                    "date": tx.date.isoformat() if tx.date else "",
                    "description": tx.description,
                    "amount": tx.amount,
                    "reasons": [reason],
                })
        seen[key] = tx.id

    db.commit()
    return anomalies
