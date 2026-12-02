
# SufraCost
### Recipe Costing & Supplier Price Intelligence

SufraCost is an independent Python application for managing recipe costs and supplier prices. It helps small food businesses understand ingredient costs, compare supplier quotations, and estimate menu profitability.

The project started with a simple recipe-management idea and grew into a data-driven application with a relational database, a supplier price ingestion pipeline, and a REST API.

## Core Features

- Manage ingredients with English and Arabic names.
- Maintain recipes, serving sizes, instructions, and selling prices.
- Track supplier quotations and historical prices.
- Import supplier price lists from CSV and XLSX files.
- Validate quantities, prices, currencies, units, and dates.
- Match imported records against existing suppliers and ingredients.
- Identify the most economical available supplier.
- Calculate recipe cost, cost per serving, gross profit, and food-cost percentage.
- Expose business calculations through FastAPI endpoints.

## Architecture

```mermaid
flowchart TD
    A[Supplier CSV / Excel] --> B[File Ingestion]
    B --> C[Data Validation]
    C --> D[Supplier and Ingredient Matching]
    D --> E[Import Service]
    E --> F[(Relational Database)]
    F --> G[Supplier Price Comparison]
    F --> H[Recipe Costing Engine]
    G --> H
    H --> I[FastAPI REST API]
    I --> J[API Consumers / Dashboard]
    K[pytest] --> L[Automated Verification]
    M[GitHub Actions] --> L
```

## Technology Stack

| Area | Technologies |
|---|---|
| Language | Python 3.14 |
| API | FastAPI, Uvicorn |
| Database | SQLite for local development |
| ORM | SQLAlchemy |
| Database migration tooling | Alembic |
| Data processing | pandas |
| Excel ingestion | OpenPyXL |
| Validation | Pydantic, custom validation |
| Testing | pytest, HTTPX |
| CI | GitHub Actions |

A PostgreSQL driver is included in the dependencies, but PostgreSQL has not yet been configured or tested as the active database.

## Project Structure

```text
SufraCost/
├── app/
│   ├── api/
│   │   └── routes/
│   │       ├── health.py
│   │       ├── costing.py
│   │       └── imports.py
│   ├── core/
│   │   ├── database.py
│   │   └── dependencies.py
│   ├── ingestion/
│   │   ├── supplier_file.py
│   │   └── import_service.py
│   ├── models/
│   │   └── entities.py
│   ├── services/
│   │   └── costing.py
│   └── main.py
├── data/
│   └── sample/
├── scripts/
│   └── seed_demo.py
├── tests/
│   ├── unit/
│   └── integration/
├── .github/
│   └── workflows/
│       └── ci.yml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```powershell
git clone https://github.com/MeroSayed27/sufracost.git
cd sufracost
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

### 4. Populate the demonstration database

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_demo
```

The seed script uses fictional demonstration suppliers and prices.

### 5. Start the application

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open the interactive API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Application health |
| GET | `/api/recipes/{recipe_id}/cost` | Recipe costing report |
| POST | `/api/imports/supplier-prices` | Supplier CSV/XLSX upload |
| GET | `/` | Application welcome endpoint |

### Example: Recipe Costing

```http
GET /api/recipes/1/cost
```

The response includes:

- Ingredient quantities and costs
- Selected supplier for each ingredient
- Total recipe cost
- Cost per serving
- Gross profit per serving
- Food-cost percentage

### Example: Supplier Import

Upload a CSV or XLSX file through:

```http
POST /api/imports/supplier-prices
```

The import report includes accepted, inserted, updated, unchanged, and rejected records, with validation errors for rejected rows.

Imported suppliers and ingredients must already exist in the database.

## Costing Method

The application converts compatible measurement units into the ingredient's standard unit before calculating costs.

```text
Ingredient line cost =
    Required base quantity × Supplier price per base unit
```

```text
Recipe cost per serving =
    Total ingredient cost / Number of servings
```

```text
Food cost percentage =
    Cost per serving / Selling price per serving × 100
```

Mass, volume, and count units are treated separately. The application does not assume that grams can be converted into millilitres without ingredient-specific density information.

Decimal arithmetic is used for monetary calculations.

## Testing

Run all unit and integration tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Initial verified results:

- 5 unit tests passed.
- 3 API integration tests passed.
- 8 total tests passed.

Integration tests use an isolated in-memory SQLite database.

GitHub Actions is configured to run the test suite on pushes and pull requests targeting `main`. The remote workflow still needs to be verified after publication.

## Engineering Decisions

- Keep recipe calculations separate from HTTP routes.
- Validate supplier data before database writes.
- Use database relationships rather than storing recipe ingredients as comma-separated strings.
- Preserve supplier price history using effective dates.
- Use explicit unit conversion instead of assuming measurements are interchangeable.
- Keep monetary values in Decimal-based calculations.
- Use isolated databases for API integration tests.

## Current Limitations

This is an independent portfolio MVP, not a production-ready commercial service.

Current limitations include:

- SQLite is the tested local database.
- No user authentication or multi-tenant access control.
- No deployed production environment.
- No automated supplier identity matching beyond existing records.
- No ingredient-specific density conversion.
- No dedicated import audit-history table yet.
- Automated coverage is still developing.

Demonstration prices and supplier records are synthetic and do not represent actual market quotations.

## Planned Improvements

- PostgreSQL deployment and Alembic migration workflow.
- Persistent import audit history.
- More comprehensive API and database tests.
- Interactive business dashboard.
- User authentication and access controls.
- Docker-based deployment.
- Production logging and monitoring.

## Author

Amir Sayed

Independent Python project

Python | FastAPI | SQL | Data Engineering | Analytics

GitHub: https://github.com/MeroSayed27
