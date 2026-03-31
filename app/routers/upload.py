"""数据上传与交易管理路由"""

import uuid
from datetime import datetime, date
from fastapi import APIRouter, Depends, UploadFile, File, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import pandas as pd
import io

from ..database import get_db
from ..models import Transaction
from ..services.classifier import classify_transaction
from ..services.analyzer import detect_anomalies

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request, "active": "upload"})


@router.post("/api/upload")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """上传 Excel/CSV 文件并解析交易记录"""
    content = await file.read()
    filename = file.filename.lower()

    try:
        if filename.endswith(".csv"):
            for encoding in ["utf-8", "gbk", "gb2312", "utf-8-sig"]:
                try:
                    df = pd.read_csv(io.BytesIO(content), encoding=encoding)
                    break
                except (UnicodeDecodeError, pd.errors.ParserError):
                    continue
            else:
                return {"success": False, "message": "无法识别文件编码"}
        elif filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(content))
        else:
            return {"success": False, "message": "仅支持 CSV / Excel 文件格式"}
    except Exception as e:
        return {"success": False, "message": f"文件解析失败: {str(e)}"}

    column_mapping = _detect_columns(df)
    if not column_mapping.get("description"):
        return {
            "success": False,
            "message": "未能识别必要列。请确保文件包含'描述/摘要'列。",
            "columns": list(df.columns),
        }

    batch_id = str(uuid.uuid4())[:8]
    records = []
    errors = 0

    for _, row in df.iterrows():
        try:
            desc = str(row[column_mapping["description"]]).strip()
            if not desc or desc == "nan":
                continue

            amount = _parse_amount(row, column_mapping)
            tx_date = _parse_date(row, column_mapping)
            classification = classify_transaction(desc, amount)

            record = Transaction(
                date=tx_date,
                description=desc,
                amount=abs(amount),
                type=classification["type"],
                category=classification["category"],
                account=str(row.get(column_mapping.get("account", ""), "默认账户")) if column_mapping.get("account") else "默认账户",
                note=str(row.get(column_mapping.get("note", ""), "")) if column_mapping.get("note") else "",
                batch_id=batch_id,
            )
            db.add(record)
            records.append(record)
        except Exception:
            errors += 1
            continue

    db.commit()

    detect_anomalies(db)

    return {
        "success": True,
        "message": f"成功导入 {len(records)} 条记录" + (f"，{errors} 条解析失败" if errors else ""),
        "count": len(records),
        "batch_id": batch_id,
    }


@router.get("/api/transactions")
async def get_transactions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    tx_type: str = Query(None),
    category: str = Query(None),
    keyword: str = Query(None),
    db: Session = Depends(get_db),
):
    """获取交易记录列表（分页）"""
    query = db.query(Transaction)

    if tx_type:
        query = query.filter(Transaction.type == tx_type)
    if category:
        query = query.filter(Transaction.category == category)
    if keyword:
        query = query.filter(Transaction.description.contains(keyword))

    total = query.count()
    items = query.order_by(Transaction.date.desc()).offset((page - 1) * size).limit(size).all()

    return {
        "items": [tx.to_dict() for tx in items],
        "total": total,
        "page": page,
        "pages": (total + size - 1) // size,
    }


@router.delete("/api/transactions/{tx_id}")
async def delete_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        return {"success": False, "message": "记录不存在"}
    db.delete(tx)
    db.commit()
    return {"success": True}


@router.delete("/api/transactions")
async def clear_all(db: Session = Depends(get_db)):
    db.query(Transaction).delete()
    db.commit()
    return {"success": True, "message": "已清空所有数据"}


@router.post("/api/demo-data")
async def generate_demo_data(db: Session = Depends(get_db)):
    """生成演示数据"""
    import random

    demo_items = [
        ("销售收入-A客户合同款", 150000, "income"),
        ("销售收入-B客户项目尾款", 85000, "income"),
        ("技术咨询服务费收入", 42000, "income"),
        ("银行存款利息收入", 1250, "income"),
        ("销售收入-C客户季度结算", 96000, "income"),
        ("退税收入", 12000, "income"),
        ("销售收入-线上渠道", 63000, "income"),
        ("员工工资薪资发放", 180000, "expense"),
        ("社保公积金缴纳", 54000, "expense"),
        ("办公室租金支付", 35000, "expense"),
        ("物业水电费", 4800, "expense"),
        ("办公用品采购", 3200, "expense"),
        ("差旅费-北京出差机票酒店", 8500, "expense"),
        ("业务招待餐饮聚餐费", 6200, "expense"),
        ("广告推广投放费用", 25000, "expense"),
        ("服务器云服务研发费用", 12000, "expense"),
        ("打车交通差旅报销", 2800, "expense"),
        ("增值税税款缴纳", 15000, "expense"),
        ("原材料采购进货", 45000, "expense"),
        ("设备维修保养费", 3500, "expense"),
        ("员工绩效奖金发放", 28000, "expense"),
        ("宽带通讯话费", 1800, "expense"),
        ("文具打印耗材采购", 950, "expense"),
        ("销售收入-D客户预付款", 70000, "income"),
        ("理财投资收益到账", 5600, "income"),
    ]

    batch_id = str(uuid.uuid4())[:8]
    count = 0

    for month in range(1, 13):
        for desc, base_amount, tx_type in demo_items:
            variation = random.uniform(0.7, 1.3)
            amount = round(base_amount * variation, 2)
            day = random.randint(1, 28)

            classification = classify_transaction(desc, amount if tx_type == "income" else -amount)
            tx = Transaction(
                date=date(2025, month, day),
                description=desc,
                amount=amount,
                type=tx_type,
                category=classification["category"],
                batch_id=batch_id,
            )
            db.add(tx)
            count += 1

    db.commit()
    detect_anomalies(db)

    return {"success": True, "message": f"已生成 {count} 条演示数据", "count": count}


def _detect_columns(df: pd.DataFrame) -> dict:
    """自动检测列映射"""
    mapping = {}
    col_lower = {col: col.lower().strip() for col in df.columns}

    desc_keys = ["描述", "摘要", "说明", "备注", "事由", "description", "desc", "memo", "summary"]
    amount_keys = ["金额", "amount", "money", "sum", "总额"]
    debit_keys = ["借方", "借方金额", "debit", "支出"]
    credit_keys = ["贷方", "贷方金额", "credit", "收入"]
    date_keys = ["日期", "时间", "date", "time", "记账日期", "交易日期"]
    account_keys = ["账户", "科目", "account"]
    note_keys = ["附注", "备注说明", "note", "remark"]

    for col, lower in col_lower.items():
        if not mapping.get("description") and any(k in lower for k in desc_keys):
            mapping["description"] = col
        if not mapping.get("amount") and any(k in lower for k in amount_keys):
            mapping["amount"] = col
        if not mapping.get("debit") and any(k in lower for k in debit_keys):
            mapping["debit"] = col
        if not mapping.get("credit") and any(k in lower for k in credit_keys):
            mapping["credit"] = col
        if not mapping.get("date") and any(k in lower for k in date_keys):
            mapping["date"] = col
        if not mapping.get("account") and any(k in lower for k in account_keys):
            mapping["account"] = col
        if not mapping.get("note") and any(k in lower for k in note_keys):
            mapping["note"] = col

    if not mapping.get("description"):
        for col in df.columns:
            if df[col].dtype == object and df[col].str.len().mean() > 5:
                mapping["description"] = col
                break

    return mapping


def _parse_amount(row, mapping: dict) -> float:
    if mapping.get("debit") and mapping.get("credit"):
        debit = pd.to_numeric(row.get(mapping["debit"], 0), errors="coerce") or 0
        credit = pd.to_numeric(row.get(mapping["credit"], 0), errors="coerce") or 0
        return credit - debit if credit else -debit

    if mapping.get("amount"):
        val = pd.to_numeric(row.get(mapping["amount"], 0), errors="coerce") or 0
        return float(val)

    return 0.0


def _parse_date(row, mapping: dict) -> date:
    if mapping.get("date"):
        try:
            val = row[mapping["date"]]
            if pd.notna(val):
                return pd.to_datetime(val).date()
        except Exception:
            pass
    return date.today()
