from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Date,
    UniqueConstraint,
    Index,
)
from sqlalchemy.sql import func
from .database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False)
    category = Column(String(100), index=True, nullable=False)
    description = Column(String(255), nullable=True)
    amount = Column(Float, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        index=True,
    )


class ExpenseSummary(Base):
    """
    Aggregated summary table:
    - summary_month (first day of month)
    - category
    - total_amount
    """

    __tablename__ = "expense_summary"

    id = Column(Integer, primary_key=True, index=True)
    summary_month = Column(Date, nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    total_amount = Column(Float, nullable=False)

    last_aggregated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        UniqueConstraint("summary_month", "category", name="uq_summary_month_category"),
        Index("ix_summary_month_category", "summary_month", "category"),
    )
