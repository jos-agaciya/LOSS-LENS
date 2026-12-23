# LOSS-LENS | Jagadesh’s dashboard quick start

**Connect the UI now. Keep Simulated Data and Mock Result visible.** Authentication, run processing, persistence, queues, ticket actions and audit work locally. Swetha’s data processing, Bala’s simulation and physics, and Nithesh’s AI are disconnected. No real utility measurements or validated model scores are served.

From the repository root in PowerShell, use Python 3.11 and a fresh local demo directory. Keep this server on loopback.

```powershell
Set-Location .\loss-lens-backend
$env:APP_ENV="development"
$env:DEMO_MODE="true"
$env:DATASET_MODE="simulated"
$env:INTEGRATION_MODE="mock"
$env:DATA_DIR="./data/demo-$([guid]::NewGuid())"
$env:DATABASE_URL="sqlite:///$($env:DATA_DIR)/database/loss_lens.db"
$env:HOST="127.0.0.1"
$env:PORT="8000"
.\scripts\start.bat
```

The script creates a missing virtual environment, installs requirements on first use and runs `python -m scripts.serve`. A fresh directory starts without runs. For a later session, reuse the same two storage settings to retain demo history.

Use **http://127.0.0.1:8000/api/v1** for requests. [Swagger](http://127.0.0.1:8000/docs) · [OpenAPI](http://127.0.0.1:8000/api/v1/openapi.json) · [Health](http://127.0.0.1:8000/api/v1/health). Serve React from `http://localhost:5173` with `npm run dev` in frontend. The numeric loopback **frontend origin** fails default CORS.

In Swagger send JSON `{"username":"admin","password":"Admin@123"}` to **POST /auth/login** (local demo only). Paste `data.access_token` into Authorize. For fetch send `Authorization: Bearer <token>`. Sign in again on 401 (default expiry 60 minutes). Check **GET /auth/me** for role and team. Never put passwords or tokens in Vite environment variables.

Select a COMPLETED row from **GET /pipeline/runs**. If none exists, an ADMIN or ANALYST can **POST /pipeline/run** with `{"dataset_mode":"simulated","integration_mode":"mock","seed":42}`. On 202 poll **GET /pipeline/runs/{run_id}** using `data.run_id` until `data.status` is COMPLETED. Stop on FAILED or CANCELLED. Pin `?run_id=...` on analytical reads.

## Replace fixtures in this order

Each example is a projection of the first returned row (evaluation uses the data object). [Complete HTTP responses](frontend_api_samples.json) include all 40 operations. See the [inventory, React client and field guide](FRONTEND_API_HANDOVER.md).

| GET after login | Actual JSON excerpts | UI action |
|---|---|---|
| /feeders | `{"feeder_id": "FDR-001", "feeder_name": "Urban Central", "atc_loss_pct": 24.8, "rank": 1}` | Overview and ranking |
| /transformers | `{"dtr_id": "DTR-001", "measured_input_energy_kwh": 450.0, "lower_bound_kwh": 415.0, "upper_bound_kwh": 485.0}` | Filter by feeder_id. Show input bounds, keep nulls |
| /data-quality | `{"feeder_id": "FDR-001", "mapping_issue_count": 2}` | Join on feeder_id |
| /inspections | `{"rank": 1, "dtr_id": "DTR-001", "expected_net_value_inr": -4325.0, "recommendation": "INSPECT"}` | Start unfiltered. ₹25,000 hides all rows |
| /meter-next | `{"rank": 1, "dtr_id": "DTR-021", "expected_uncertainty_reduction_kwh": 104.0}` | Show kWh reduction, not variance % |
| /evaluation | `{"precision_at_k": null, "ground_truth_available": false, "is_mock": true}` | Keep scores unavailable and baselines illustrative |

Use page_size=100 and follow meta.total_pages where paginated. Next integrate /queues, /tickets, /adjusted-loss and /audit according to role. Tickets and audit are current operational records without a run filter. /demo/status is admin only. Closure needs verified observations unavailable in mock runs.

Verified 40 operations over HTTP, 39 with success and one closure conflict. Backend suite passed 93/93.
