# LOSS-LENS Odisha Backend

Production-oriented local FastAPI backend for distribution-loss intelligence.

## Responsibilities
Pipeline orchestration, shared contracts, persistent SQLite state, Parquet analytical results, tickets, evidence, authentication, RBAC, audit logging, and mock integrations.

## Local demo on Windows

Run from PowerShell. Stop any previous instance before starting this one. These commands use fresh storage and leave QA history separate.

```powershell
Set-Location C:\Projects\LOSS-LENS\loss-lens-backend
$env:APP_ENV="development"
$env:DEMO_MODE="true"
$env:DATA_DIR="./data/local-demo"
$env:DATABASE_URL="sqlite:///./data/local-demo/database/loss_lens.db"
.\scripts\start.bat
```

The script uses the existing Python 3.11 virtual environment or creates one and installs requirements on first use. It seeds missing demo users before serving. Set HOST and PORT to override 127.0.0.1 and 8000. Use separate storage paths for each environment. Swagger is at http://127.0.0.1:8000/docs. POST /api/v1/auth/login and paste the access token into Authorize. The API works offline with installed packages. Swagger UI assets use a CDN.

## Linux or macOS

```bash
cd loss-lens-backend
export APP_ENV=development DEMO_MODE=true DATA_DIR=./data/local-demo
export DATABASE_URL=sqlite:///./data/local-demo/database/loss_lens.db
bash scripts/start.sh
```

For a local Docker demo run `docker compose up --build`. Compose binds loopback and uses named volumes. Never expose demo credentials publicly. For production set APP_ENV=production, DEMO_MODE=false, a private random JWT_SECRET_KEY of at least 32 characters, dedicated storage and separately provisioned accounts. Demo seeding is disabled. Use one API worker for this SQLite deployment. Integrated execution is unavailable.

## Verification

From the backend directory, install development requirements once. For an offline install use pip with --no-index --find-links and a complete local wheelhouse.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.line_coverage
.\.venv\Scripts\python.exe -m scripts.smoke
.\.venv\Scripts\python.exe scripts/export_openapi.py
```

On Linux replace the Python path with .venv/bin/python. Tests and smoke checks override the database and storage with temporary locations. The Python 3.11 line tracer counts executable app lines and includes spawned threads. Smoke launches the startup script twice. The successful synthetic recovery scenario runs only in pytest. See [API and permissions](docs/api_contract.md), [integration boundaries](docs/module_interfaces.md) and [migration and QA recovery](docs/database_design.md).

## Demo credentials
All passwords use explicit demo values:
- `admin` / `Admin@123`
- `analyst` / `Analyst@123`
- `desk` / `Desk@123`
- `engineering` / `Engineering@123`
- `registry` / `Registry@123`
- `vigilance` / `Vigilance@123`
- `auditor` / `Auditor@123`
- `viewer` / `Viewer@123`

These are local demonstration credentials only.

