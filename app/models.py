from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, Text
from datetime import datetime, date
from .database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, default=date.today)
    description = Column(String(500), nullable=False)
    amount = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)  # income / expense
    category = Column(String(100), default="未分类")
    account = Column(String(100), default="默认账户")
    note = Column(String(500), default="")
    is_anomaly = Column(Boolean, default=False)
    anomaly_reason = Column(String(200), default="")
    batch_id = Column(String(50), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "date": self.date.isoformat() if self.date else "",
            "description": self.description,
            "amount": self.amount,
            "type": self.type,
            "category": self.category,
            "account": self.account,
            "note": self.note,
            "is_anomaly": self.is_anomaly,
            "anomaly_reason": self.anomaly_reason,
            "batch_id": self.batch_id,
        }
