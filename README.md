# Data-Platform-Enhancements
Service for ingesting, aggregating, and visualizing expense data using Python, FastAPI, Streamlit, and ETL workflows
Expense Summary Aggregation – Backend Service

This project implements the backend logic for generating monthly and category-wise expense summaries.
It includes the data model, ETL aggregation workflow, incremental processing support, FastAPI endpoints, and unit tests.

🚀 Features

Raw expense ingestion

Monthly & category-wise aggregation

Incremental ETL based on updated_at timestamps

FastAPI endpoints for summaries and ETL triggers

SQLAlchemy-based data models

Unit tests with ≥80% coverage

Sample dataset for testing (Excel format)

📂 Project Structure
backend/
├─ app/
│  ├─ database.py
│  ├─ models.py
│  ├─ schemas.py
│  ├─ etl.py
│  └─ main.py
└─ tests/
   └─ test_expense_summary.py
expense_aggregation_sample.xlsx
README.md

🗄️ Database Schema
expenses Table
Column	Type
id	int
date	date
category	string
description	string
amount	float
created_at	timestamp
updated_at	timestamp
expense_summary Table
Column	Type
id	int
summary_month	date (YYYY-MM-01)
category	string
total_amount	float
last_aggregated_at	timestamp

Includes:

Unique constraint on (summary_month, category)

Index on summary_month

Index on category

🔄 ETL Pipeline

The ETL performs:

Full Refresh

Recomputes all month/category summaries from scratch.

Incremental Refresh

Fetches latest aggregation timestamp

Queries expenses updated after this timestamp

Identifies affected (month, category) pairs

Recomputes only those summaries

Upserts into expense_summary

Command is triggered via API:

POST /summary/refresh?full_refresh=false

🧪 Running Tests

Run all tests:

pytest


Run tests with coverage:

pytest --cov=app

▶️ Running the API

Install dependencies:

pip install -r requirements.txt


Start FastAPI:

uvicorn app.main:app --reload


API will be available at:

http://localhost:8000


Swagger docs:

http://localhost:8000/docs

📊 Summary API
GET /summary

Returns monthly/category totals.
Supports filters:

/summary?category=Food
/summary?month=2025-01-01

POST /summary/refresh

Triggers ETL.


Included file:

expense_aggregation_sample.xlsx


Contains:

raw_expenses sheet

expense_summary sheet

Useful for validation and demos.

✅ Status

This service fully supports:

Data aggregation

Incremental refresh

API integration

Dashboard consumption

Unit testing
