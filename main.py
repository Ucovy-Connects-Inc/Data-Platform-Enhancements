from typing import List, Optional
from datetime import date

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from . import models, schemas
from .etl import run_expense_summary_etl

# Create tables on startup (for demo); in prod use migrations
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Expense Aggregation API",
    description="Backend aggregation layer for monthly & category-wise expense summaries.",
    version="1.0.0",
)

# CORS (relax for demo; tighten in real env)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/expenses", response_model=schemas.ExpenseRead)
def create_expense(
    expense: schemas.ExpenseCreate,
    db: Session = Depends(get_db),
):
    """Create a new raw expense with basic validation."""
    if expense.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be > 0.")
    if not expense.category.strip():
        raise HTTPException(status_code=400, detail="Category is required.")

    db_expense = models.Expense(
        date=expense.date,
        category=expense.category.strip(),
        description=expense.description,
        amount=expense.amount,
    )
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    return db_expense


@app.get("/expenses", response_model=List[schemas.ExpenseRead])
def list_expenses(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """Return paginated raw expenses."""
    q = (
        db.query(models.Expense)
        .order_by(models.Expense.date.desc(), models.Expense.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return q.all()


@app.post("/summary/refresh")
def trigger_summary_refresh(
    full_refresh: bool = False,
    db: Session = Depends(get_db),
):
    """
    Trigger ETL aggregation.
    - full_refresh = True → rebuild summary from scratch.
    - Otherwise → incremental.
    """
    try:
        run_expense_summary_etl(db, full_refresh=full_refresh)
        return {"status": "ok", "mode": "full" if full_refresh else "incremental"}
    except Exception as e:
        # Basic logging; in real env use structured logging
        raise HTTPException(status_code=500, detail=f"Aggregation failed: {e}")


@app.get("/summary", response_model=List[schemas.ExpenseSummaryRead])
def get_summary(
    db: Session = Depends(get_db),
    category: Optional[str] = None,
    month: Optional[date] = None,
):
    """
    Fetch aggregated monthly summaries.

    - Optional filter by category.
    - Optional filter by specific summary_month (use first day of month).
    """
    q = db.query(models.ExpenseSummary)

    if category:
        q = q.filter(models.ExpenseSummary.category == category)

    if month:
        # Normalize to first of month
        month = date(month.year, month.month, 1)
        q = q.filter(models.ExpenseSummary.summary_month == month)

    q = q.order_by(
        models.ExpenseSummary.summary_month.desc(),
        models.ExpenseSummary.category,
    )
    return q.all()
