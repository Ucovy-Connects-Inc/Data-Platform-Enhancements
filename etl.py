from datetime import datetime, date
from typing import Optional, Iterable, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import func

from . import models


def _month_start(d: date) -> date:
    """Normalize any date to the first of that month."""
    return date(d.year, d.month, 1)


def get_last_expense_updated_at(db: Session) -> Optional[datetime]:
    """
    Get max(updated_at) from expenses to support incremental runs.
    """
    return db.query(func.max(models.Expense.updated_at)).scalar()


def get_last_aggregated_cutoff(db: Session) -> Optional[datetime]:
    """
    Option 1: If you track a dedicated ETL metadata table, use that.
    For simplicity here, we use max(last_aggregated_at) from ExpenseSummary.
    """
    return db.query(func.max(models.ExpenseSummary.last_aggregated_at)).scalar()


def find_affected_month_category_pairs(
    db: Session, since: Optional[datetime]
) -> Iterable[Tuple[date, str]]:
    """
    Find (summary_month, category) pairs impacted since 'since' timestamp.
    If 'since' is None, all expenses are considered (full rebuild).
    """
    query = db.query(models.Expense.date, models.Expense.category)
    if since:
        query = query.filter(models.Expense.updated_at > since)

    rows = query.all()
    pairs = {( _month_start(r.date), r.category ) for r in rows}
    return pairs


def recompute_summary_for_pairs(
    db: Session, pairs: Iterable[Tuple[date, str]]
) -> None:
    """
    For each (summary_month, category), recompute total_amount from raw expenses
    and upsert into expense_summary.
    """
    now = datetime.utcnow()

    for summary_month, category in pairs:
        # Sum all expenses for this month + category
        total = (
            db.query(func.sum(models.Expense.amount))
            .filter(models.Expense.category == category)
            .filter(models.Expense.date >= summary_month)
            .filter(
                models.Expense.date
                < date(summary_month.year + (summary_month.month // 12),
                       (summary_month.month % 12) + 1,
                       1)
            )
            .scalar()
        ) or 0.0

        if total < 0:
            # Basic validation - shouldn't be negative in this use case
            raise ValueError(
                f"Aggregated total_amount is negative for {summary_month}, {category}"
            )

        # Upsert logic
        summary = (
            db.query(models.ExpenseSummary)
            .filter(models.ExpenseSummary.summary_month == summary_month)
            .filter(models.ExpenseSummary.category == category)
            .one_or_none()
        )

        if summary is None:
            summary = models.ExpenseSummary(
                summary_month=summary_month,
                category=category,
                total_amount=total,
                last_aggregated_at=now,
            )
            db.add(summary)
        else:
            summary.total_amount = total
            summary.last_aggregated_at = now

    db.commit()


def run_expense_summary_etl(db: Session, full_refresh: bool = False) -> None:
    """
    Main ETL entry point.

    - If full_refresh = True → rebuild for all data.
    - Else → incremental: only recompute for month+category pairs
      whose expenses changed since last_aggregated_cutoff.
    """
    if full_refresh:
        since = None
    else:
        since = get_last_aggregated_cutoff(db)

    pairs = find_affected_month_category_pairs(db, since)

    # If nothing changed, just exit
    if not pairs:
        return

    recompute_summary_for_pairs(db, pairs)
