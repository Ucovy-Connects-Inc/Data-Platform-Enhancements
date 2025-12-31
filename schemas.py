from datetime import date, datetime
from pydantic import BaseModel, Field


# ---------- Expense ----------

class ExpenseBase(BaseModel):
    date: date
    category: str = Field(..., max_length=100)
    description: str | None = None
    amount: float


class ExpenseCreate(ExpenseBase):
    """Payload to create a raw expense."""
    pass


class ExpenseRead(ExpenseBase):
    id: int
    created_at: datetime
    updated_at: datetime | None = None

    class Config:
        orm_mode = True


# ---------- ExpenseSummary ----------

class ExpenseSummaryBase(BaseModel):
    summary_month: date
    category: str
    total_amount: float


class ExpenseSummaryRead(ExpenseSummaryBase):
    id: int
    last_aggregated_at: datetime

    class Config:
        orm_mode = True
