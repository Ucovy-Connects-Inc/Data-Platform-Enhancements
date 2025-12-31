from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app import models
from app.etl import run_expense_summary_etl

# Use an in-memory SQLite DB for tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def seed_expenses(db):
    """Helper to insert some expenses for tests."""
    rows = [
        models.Expense(
            date=date(2025, 1, 2),
            category="Food",
            description="Lunch",
            amount=10.0,
        ),
        models.Expense(
            date=date(2025, 1, 10),
            category="Food",
            description="Dinner",
            amount=20.0,
        ),
        models.Expense(
            date=date(2025, 1, 5),
            category="Transport",
            description="Taxi",
            amount=15.0,
        ),
    ]
    db.add_all(rows)
    db.commit()


def test_etl_full_refresh_creates_summary():
    db = TestingSessionLocal()
    seed_expenses(db)

    # Run ETL full refresh
    run_expense_summary_etl(db, full_refresh=True)

    summaries = db.query(models.ExpenseSummary).all()
    assert len(summaries) == 2  # Food + Transport

    food_summary = next(s for s in summaries if s.category == "Food")
    assert food_summary.total_amount == 30.0

    transport_summary = next(s for s in summaries if s.category == "Transport")
    assert transport_summary.total_amount == 15.0

    db.close()


def test_summary_endpoint_returns_data():
    # Call through API to ensure everything is wired correctly
    res = client.get("/summary")
    assert res.status_code == 200
    data = res.json()
    # At least one summary row should be present from previous test
    assert len(data) >= 1
    assert "summary_month" in data[0]
    assert "category" in data[0]
    assert "total_amount" in data[0]


def test_create_expense_validation():
    # Amount must be > 0
    payload = {
        "date": "2025-01-01",
        "category": "Food",
        "description": "Invalid test",
        "amount": 0,
    }
    res = client.post("/expenses", json=payload)
    assert res.status_code == 400
