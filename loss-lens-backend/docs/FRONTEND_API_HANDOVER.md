# LOSS-LENS | Frontend API handover

For Jagadesh · verified 23 December 2026 · FastAPI 1.1.0 application · [Quick start](FRONTEND_QUICK_START.md) · [HTTP captures](frontend_api_samples.json) · [OpenAPI](openapi.json)

**The dashboard can use the API today for a labelled demo.** Seed 42 returned four feeders, 24 DTRs and 16 inspection rows. The backend created 16 persistent tickets. No utility feed, validated AI ranking or measured evaluation is connected. Do not use these values to dispatch staff or accuse customers.

## Connect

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

Entry point `app.main:app` under loss-lens-backend, mounted via app/api/router.py. Ignore the repository root main.py for this handover. Uvicorn defaults to 127.0.0.1 port 8000, API_PREFIX=/api/v1. On Linux/macOS export equivalent variables and use `bash scripts/start.sh`. Windows was verified. For manual installation use `python -m pip install -r requirements.txt` and for tests requirements-dev.txt. Pins from this checkout follow.

```text
fastapi==0.115.6 uvicorn[standard]==0.34.0 pydantic==2.10.4
pydantic-settings==2.7.1 sqlalchemy==2.0.36 alembic==1.14.0
pandas==2.2.3 pyarrow==18.1.0 pyjwt==2.10.1
argon2-cffi==23.1.0 python-multipart==0.0.20
dev adds pytest==8.3.4 pytest-asyncio==0.24.0 httpx==0.28.1
```

Settings read the backend .env and environment. APP_ENV defaults to development, DEMO_MODE defaults false (.env.example enables it). Outside demo, startup needs a private JWT_SECRET_KEY of at least 32 characters distinct from the demo default. Production requires APP_ENV=production, DEMO_MODE=false, dedicated DATABASE_URL and DATA_DIR, explicit trusted origins and separately provisioned active accounts. Use one SQLite worker. Demo is restricted to development/demo/test. Default paths ./data and sqlite:///./data/database/loss_lens.db are shared across launches unless overridden. Production configuration alone cannot activate integrated analytics.

Local README logins tested with /auth/me include admin/Admin@123, analyst/Analyst@123, desk/Desk@123, engineering/Engineering@123, registry/Registry@123, vigilance/Vigilance@123, auditor/Auditor@123 and viewer/Viewer@123. Demo only. JWT_ALGORITHM defaults HS256, ACCESS_TOKEN_EXPIRE_MINUTES=60. Login returns token_type and expires_in_minutes alongside access_token. Server checks exp, sub, active account and current persisted permissions. No refresh or logout endpoint. Clear the in-memory token on logout.

CORS_ORIGINS defaults to `["http://localhost:3000","http://localhost:5173"]`. GET, POST, PATCH and OPTIONS are allowed with Authorization, Content-Type and If-Match. Credentials are enabled, X-Request-ID exposed. Match protocol, hostname and port exactly. Vite config has no API proxy. If Vite moves ports, configure the actual origin and restart the backend. Swagger assets use a CDN.

## Inventory and access

40 method/path operations. Braced path parameters are required strings. Other parameters are optional queries except marked headers and bodies. Send a body where listed. Success column gives HTTP code and schema inside data. See the typed dictionary below. Observed codes include intentional negative tests. All operations are implemented and reached. Close was verified only as a rejection. Create exercised duplicate handling. Download returned bytes.

Public needs no token. All means every authenticated role. Readers means all except VIEWER. Writers means ADMIN, ANALYST and the four officers. Officer roles are DESK_OFFICER, ENGINEERING_OFFICER, REGISTRY_OFFICER and VIGILANCE_OFFICER. Ticket and queue access is restricted to their own matching Team. Analytical reads are broader. All protected routes can return 401 or 403. Missing resources can return 404, state conflicts 409 and invalid inputs 422. Upload can return 413 and unsupported pipeline modes 503.

| Method and full path | Purpose | Access | Query, header or body | Success | Observed |
|---|---|---|---|---|---|
| GET /api/v1/health | Health | Public | — | 200 Health | 200 |
| GET /api/v1/feeders | List Feeders | All | run_id string or null, page integer=1, page_size integer=20, sort string=rank | 200 FeederRead[] | 200, 401, 404 |
| GET /api/v1/feeders/{feeder_id} | Feeder Detail | All | run_id string or null | 200 FeederRead | 200 |
| GET /api/v1/feeders/{feeder_id}/transformers | Feeder Transformers | All | run_id string or null | 200 TransformerRead[] | 200 |
| GET /api/v1/feeders/{feeder_id}/trend | Feeder Trend | All | run_id string or null | 200 Trend[] | 200 |
| GET /api/v1/transformers | List Transformers | All | run_id string or null, feeder_id string or null, page integer=1, page_size integer=20 | 200 TransformerRead[] | 200 |
| GET /api/v1/transformers/{dtr_id} | Transformer Detail | All | run_id string or null | 200 TransformerRead | 200 |
| GET /api/v1/transformers/{dtr_id}/history | Transformer History | All | — | 200 TransformerRead[] | 200 |
| GET /api/v1/transformers/{dtr_id}/explanations | Transformer Explanations | All | run_id string or null | 200 Explanation | 200 |
| GET /api/v1/queues | Queues | Readers | team string or null, run_id string or null | 200 Queue[] | 200 |
| GET /api/v1/queues/{team} | Queue Team | Readers | run_id string or null | 200 Queue[] | 200, 403 |
| GET /api/v1/inspections | Inspections | All | run_id string or null, feeder_id string or null, minimum_expected_value number or null, minimum_confidence number or null, include_abstained boolean=True, limit integer=50 | 200 InspectionRead[] | 200 |
| GET /api/v1/meter-next | Meter Next | All | feeder_id string or null, run_id string or null, page integer=1, page_size integer=20 | 200 MeterNextRead[] | 200 |
| GET /api/v1/evaluation | Evaluation | All | run_id string or null | 200 EvaluationRead | 200 |
| GET /api/v1/evaluation/baselines | Baselines | All | run_id string or null | 200 Baselines | 200 |
| GET /api/v1/evaluation/coverage | Coverage | All | run_id string or null | 200 Coverage | 200 |
| GET /api/v1/data-quality | Data Quality | All | run_id string or null | 200 DataQualityRead[] | 200 |
| GET /api/v1/data-quality/{feeder_id} | Feeder Quality | All | run_id string or null | 200 DataQualityRead | 200 |
| POST /api/v1/pipeline/run | Start Pipeline | ADMIN, ANALYST |  JSON PipelineRunRequest | 202 Accepted | 202, 403, 503 |
| GET /api/v1/pipeline/runs | List Runs | All | page integer=1, page_size integer=20 | 200 PipelineRunRead[] | 200 |
| GET /api/v1/pipeline/runs/{run_id} | Run Detail | All | — | 200 PipelineRunRead | 200 |
| GET /api/v1/pipeline/runs/{run_id}/manifest | Run Manifest | All | — | 200 Manifest | 200 |
| GET /api/v1/tickets | List Tickets | Readers | status string or null, team string or null | 200 TicketRead[] | 200, 403 |
| POST /api/v1/tickets | Create Ticket | Writers |  JSON TicketCreate | 201 TicketRead | 201 |
| GET /api/v1/tickets/{ticket_id} | Get Ticket | Readers | — | 200 TicketRead | 200 |
| PATCH /api/v1/tickets/{ticket_id} | Update Ticket | Writers | if-match (header) integer or null JSON TicketUpdate | 200 TicketRead | 200 |
| POST /api/v1/tickets/{ticket_id}/intervention | Intervene | Writers | if-match (header) integer or null application/x-www-form-urlencoded reason: string | 200 TicketRead | 200 |
| POST /api/v1/tickets/{ticket_id}/evidence | Upload Evidence | Writers | if-match (header) integer or null multipart/form-data evidence_type?: string=PHOTO, description?: string or null, file: binary | 200 Attachment | 200 |
| GET /api/v1/tickets/{ticket_id}/evidence | Evidence List | Readers | — | 200 Attachment[] | 200 |
| GET /api/v1/tickets/{ticket_id}/evidence/{evidence_id} | Download Evidence | Readers | — | 200 bytes | 200 |
| POST /api/v1/tickets/{ticket_id}/verify | Request Verification | Writers | if-match (header) integer or null | 200 TicketRead | 200 |
| POST /api/v1/tickets/{ticket_id}/close | Close Ticket | ADMIN, ANALYST | if-match (header) integer or null application/x-www-form-urlencoded reason: string, verification_run_id?: string or null | 200 TicketRead | 409 |
| POST /api/v1/tickets/{ticket_id}/reopen | Reopen Ticket | ADMIN, ANALYST | if-match (header) integer or null application/x-www-form-urlencoded reason: string | 200 TicketRead | 200 |
| GET /api/v1/adjusted-loss | Adjusted Loss | All | run_id string or null | 200 AdjustedLossRead | 200 |
| GET /api/v1/adjusted-loss/{feeder_id} | Feeder Adjusted Loss | All | run_id string or null | 200 AdjustedLossRead | 200 |
| GET /api/v1/audit | Audit List | ADMIN, AUDITOR | resource_type string or null, resource_id string or null | 200 AuditRead[] | 200 |
| GET /api/v1/audit/{resource_type}/{resource_id} | Audit Resource | ADMIN, AUDITOR | — | 200 AuditRead[] | 200 |
| POST /api/v1/auth/login | Login | Public |  JSON LoginRequest | 200 Token | 200 |
| GET /api/v1/auth/me | Me | All | — | 200 UserRead | 200 |
| GET /api/v1/demo/status | Demo Status | ADMIN | — | 200 Demo | 200, 403 |

FastAPI also serves public GET /docs, /docs/oauth2-redirect and /redoc (HTML), plus GET /api/v1/openapi.json (schema). All four returned 200 without parameters. These and middleware preflight are outside the business operation count.

## Integration status

| Dashboard Module | API Available | Runtime Verified | Data Source | Actual Algorithm Integrated | Real Utility Data Available | Remaining Work |
|---|---|---|---|---|---|---|
| Feeder analytics | Yes | 200 | MockAI + MockPhysics | Fixture arithmetic only | No | Ingest readings and agree rank |
| Transformer analytics | Yes | 200 | MockAI | No | No | Map assets, billing and meter inputs |
| Virtual DTR estimation | Embedded | 200 | Mock point and bounds | No | No | Reconcile and calibrate intervals |
| Loss attribution | Partial | 200 | Mock causes and findings | No | No | Validate causes and evidence |
| Inspection prioritization | Yes | 200 | Mock probabilities, costs and order | Formula only | No | Validate actions and ranking |
| Meter-next | Yes | 200 | Mock widths and costs | Ratio sort only | No | Compute placement gains |
| Evaluation | Yes | 200 | Null metrics and fixed baselines | No | No | Connect ground truth and scoring |
| Data quality | Yes | 200 | MockAI | No | No | Map Swetha’s report |
| Operational queues | Yes | 200 | Mock findings plus live tickets | Yes, join and scope | No | Supply genuine findings |
| Ticket management | Yes | 2xx, close 409 | SQLite and local evidence | Yes, workflow | No | Supply comparable observations |
| Adjusted-loss analytics | Yes | 200 | Mock baselines plus current ticket ledger | Yes, accounting | No | Verify actual reductions |

Trace from app/pipeline/orchestrator.py through app/integrations/factory.py and integrations/mocks:

1. MockSimulator.generate supplies references including a mock ground-truth URI. Bala’s separate simulator/gridsim exposes generate(config, out_root), technical_loss, technical_loss_table and expected_unmetered_energy. Its A/B Parquet outputs are never loaded here. MockPhysics supplies feeder-index constants.
2. MockDataAdapter.process passes through reference and window only. Swetha’s docs/integration_contract.md describes transformer_id, prorated_kwh, partitioned files and feeder_quality_report.json. None are read. Mapping to dtr_id and carrying alignment, topology, proration and uncertainty into this API are pending.
3. MockAI.analyse generates all dashboard rows from fixed arrays and formulas. Nithesh’s AI reconciliation, attribution and ranking are absent from this execution path. Seed appears in identifiers and metadata. Varying seed does not establish model performance.
4. Orchestration, validation, result publishing, integrity checks, database writes, role checks and audit are real backend operations. Run module_versions shows mock-1.0 for simulator, data, physics and ai. Both real dataset and integrated mode requests returned 503. No genuine teammate algorithm running on simulated data was demonstrated.

### Label rules

- **Demo Data** when admin-visible /demo/status data.demo_mode is true or the deployment is explicitly identified as demo. Non-admin clients cannot infer this flag from /auth/me.
- **Simulated Data** for run detail data.dataset_mode = simulated. **Mock Result** additionally for data.integration_mode = mock, meta.is_mock true, data.is_mock true or finding.is_mock true. Preserve both labels. Health reports server configuration. Use selected run metadata for analytical context.
- **Real Data** is unsupported today. Require confirmed utility lineage, real mode and genuinely non-mock processing before using it. Missing fields, login/audit meta.is_mock=false, MEASURED and a successful HTTP status establish no utility origin. Missing or contradictory provenance should show unknown source and retain any known mock warning.
- **Estimated Value** for ESTIMATED. GROUP_ESTIMATED means group only. Show group_id and GROUP_RESOLVABLE without an individual estimate. **Not Resolvable** for NOT_RESOLVABLE. **Data Unavailable** for missing/null metrics or UNAVAILABLE. Keep zero distinct. A mock MEASURED value still belongs to a mock run.

## App.jsx replacement map

Paths relative to /api/v1. All reads below use GET. Fields after data[] share the same row. App.jsx contains tables, cards and a schematic, with no rendered Recharts series. Replace entire arrays by IDs, never by matching index. Retain visual menu, branding and navigation as UI configuration.

| Frontend Component or Variable | Current Hardcoded Value | Backend Endpoint | Exact JSON Field Path | Transformation Required | Integration Status |
|---|---|---|---|---|---|
| Overview monitored / system feeders | 24 / 4 | /feeders | meta.total | Count across pages | Ready |
| Aggregate energy gap | 1,284 MWh | /feeders | data[].input_energy_kwh, data[].billed_energy_kwh | If gross gap intended, sum differences /1000, 6.9095 MWh here. Label gross. For residual use data[].unresolved_energy_kwh separately | Definition required |
| High priority | 06 | /feeders | data[].risk_level | Count HIGH across pages if labelled high risk | Derived, no priority threshold |
| Coverage | 18.6% | /feeders | data[].metered_dtr_count, data[].dtr_count | 100 × sums ratio, guard zero denominator | Derived DTR coverage |
| System DTRs / queues / modules | 4 / 4 / 10 | /transformers, /queues | meta.total, data[].finding.assigned_team | 24 DTRs, distinct visible teams only. Use Team for configured queues and menu.length for tabs | Mixed |
| feeders, both ranking and monitoring | FD-001…004 Avadi Central, Pattabiram East, Ambattur Industrial, Thirumullaivoyal. Loss 18.6/14.2/11.8/9.7% | /feeders | data[].feeder_id, feeder_name, atc_loss_pct, rank | Use server rank and label AT&C | Ready |
| feeders trend/status | +2.1/−0.8/−1.4/+0.3%, High/Review/Normal/Normal | /feeders | data[].trend, risk_level | Display categorical trend and risk. No numeric trend or Review mapping | Partial |
| transformers and selected | DTR-1042/1088/2031/3094, feeder names | /transformers and /feeders | data[].dtr_id, feeder_id and data[].feeder_name | Join by feeder_id. Reset selected on run/filter change | Ready |
| Gap and detail interval | 51.4/41.1/33.7/33.7 MWh, low 34.2/25.4/0/12.1, high 68.6/56.8/58.2/49.3 | /transformers | data[].measured_input_energy_kwh, estimated_input_energy_kwh, lower_bound_kwh, upper_bound_kwh | Rename to input and input interval. Divide by 1000 for MWh. No gap interval | Partial |
| Confidence and resolution | 82/71/38/76%, true/true/false/true, 90% | /transformers | data[].interval_confidence, resolvability_status, resolvability_reason | ×100 for interval level only. Use three resolution states | No generic confidence |
| Cause and sign-off | mapping error, billing validation, insufficient observability, technical loss assessment, signed=false | /transformers/{dtr_id}/explanations | data.cause_hypotheses, data.explanations | Render lists. No persisted sign-off API | Partial |
| Network View | 33/11 kV, FD-001 and first three DTRs | /feeders/{feeder_id}/transformers | data[].dtr_id, latitude, longitude | Show children of selected feeder only. No substation or edges | Partial |
| Work Queues tickets | T-2401…2404, Registry/Desk/Engineering/Vigilance, mapping/billing/metering/field issues, Open/In review/Open/Pending | /queues | data[].finding.assigned_team, finding.dtr_id, finding.description, ticket.ticket_number, ticket.status | Group by team, allow null ticket. Use ticket.id for detail | Ready by role |
| Inspections | ₹48000/31000/0/18000, Inspect/Below threshold/Abstain | /inspections | data[].rank, dtr_id, expected_net_value_inr, recommendation, abstain_reason | Use server recommendation. Format INR including negatives | Ready mock |
| threshold | ₹25000, range 5000…100000 step 5000 | /inspections | data[].expected_net_value_inr | Optional minimum_expected_value query. Default off, retain human review warning | UI control |
| Meter Next | index+1, 31.4/24.8/18.2/12.6%, ₹18000/16500/19000/17500 | /meter-next | data[].rank, dtr_id, expected_uncertainty_reduction_kwh, estimated_meter_cost_inr | Replace variance % heading with uncertainty reduction kWh | Partial |
| Evaluation GridSight | 91.2%, 0.78 @5, 8.4 MWh | /evaluation | data.empirical_90_interval_coverage, data.precision_at_k, data.transformer_input_mae_kwh | Null here. K unspecified. MAE /1000 if present | Pending |
| Proportional-share and historical | 76.5%/0.52/15.8 and 72.1%/0.46/18.2 | /evaluation/baselines | data.proportional_allocation_baseline.mae_kwh, data.feeder_balance_baseline.mae_kwh, data.random_inspection_baseline.hit_rate | Use exact baseline names. No historical series or baseline precision/coverage | Mock only |
| Quality | estimated reads 14.2/18.6/7.4/11.1%, suspects 3/2/1/1, coverage 82/76/94/88% | /data-quality and /feeders | data[].feeder_id, estimated_bill_count, mapping_issue_count, dtr_metering_coverage_pct | Join names. Relabel estimated bills as count. No estimated-read rate | Partial |
| Audit Trail | repeats tickets | /audit | data[].timestamp, actor_id, action, resource_type, resource_id, previous_state, new_state, request_id | Render events. Optional ticket detail by resource_id for ticket events | Admin/auditor |
| Header, sidebar, footer | SIMULATED DATA, DEMO MODE, illustrative, offline-ready, synthetic only | /pipeline/runs/{run_id}, /demo/status | data.dataset_mode, data.integration_mode, data.demo_mode (status only) | Apply label rules. No offline capability flag | Partial |

## Reading the contracts

Successful JSON uses success and data. Treat meta and its members as optional because routes exclude unset values. The sample file keys are exact inventory method/path strings, each mapping to an array of HTTP captures. Read parameters.path/query/json/form/file, actor, http_status, verification, provenance and response. Successes with populated data are placed first where available. Requests were made at different workflow stages. Passwords and JWT values are replaced with [redacted]. Only synthetic IDs appear. Evidence download is UTF-8 decoded demo text, not JSON on the wire.

- Run queries default to the most recently started COMPLETED run. An unknown ID or no completed run gives 404, incomplete or integrity conflict gives 409. Detail, list and manifest describe the execution, timestamps, progress, dataset hash, module versions and published artifacts. Manifest requires completion. Submit optional timezone-aware analysis_start and analysis_end only at creation, start before end, end no later than now. Default is 30 days ending now. dataset_version must be demo-1.0. A concurrent start returns 409. No cancel route.
- List pages start at 1 with page_size 1–100, default 20. Use meta.total and total_pages. Empty collections and unmatched filters generally give data=[] including out-of-range pages. Unknown individual feeder, quality, DTR and ticket details return 404. History scans up to ten latest completed non-1.0 runs without run_id and may be empty. Feeder trend returns one selected window. Feeder children may be empty even for an unknown ID.
- Feeder sort is ascending rank, feeder_id, atc_loss_pct, input_energy_kwh, unresolved_energy_kwh or ranking_score. Use rank for the intended order. ranking_basis and ranking_factors disclose descending input kWh. Billing efficiency compares billed to input, collection efficiency is a fixture, AT&C combines both. Residual subtracts billed, technical and legitimate unmetered amounts from input with a zero floor. Data quality and risk scores are unitless. Fixture trends WORSENING/STABLE/IMPROVING and risks HIGH/MEDIUM/LOW are strings.
- DTR capacity is kVA. Coordinates are illustrative. METERED/UNMETERED describe instrumentation. Input point, interval, billed amount, technical loss, legitimate unmetered, proration allowance and conservative excess are kWh. Excess uses the lower bound after allowances. It is distinct from gross gap and ticket energy. DTR-017 is group-only, DTR-024 unresolved. Both have null points, bounds, interval level and excess. There is no group total endpoint.
- Cause strings include BILLING_ERROR, MAPPING_ERROR, TECHNICAL_LOSS, HUMAN_REVIEW and COLLECTION_INEFFICIENCY. These are hypotheses. No separate theft score, confirmed theft, metering fault amount, per-DTR collection loss amount or validated attribution breakdown. SUSPECTED_NTL publication is blocked. No separate virtual input, attribution or findings API.
- Inspections use minimum_confidence against recovery_probability (fraction), minimum_expected_value against INR, include_abstained=true and limit 1–200 default 50. No paging past the cap. Mock net = conservative recoverable kWh × tariff INR/kWh × probability − cost INR. INSPECT can coexist with negative net value. Rank follows insertion order. ABSTAIN can have abstain_reason. Join finding_id to /queues data[].finding.finding_id for assigned_team, explanation, supporting_evidence and priority when authorized. No dedicated positive recommendation reason. Do not infer approval.
- Meter candidates are unmetered DTRs. Rank is descending uncertainty_reduction_per_rupee (kWh/INR). current_uncertainty_width_kwh and expected_uncertainty_reduction_kwh are illustrative widths and benefits, with rationale. Join DTR coordinates if needed. No variance percentage, measured benefit or separate information-gain score.
- Evaluation exposes sample_counts and evaluation_period. Metric units are in metric_units. MAE and RMSE are energy errors. Coverage, precision, hit rate and placement gain are null, error_vs_metering_coverage is empty, ground_truth_available=false. There is no evaluation status field, attribution score, calibration series or synthetic truth comparison. A completed pipeline says nothing about metric validity.
- Quality counts records, missing values by field, invalids, duplicates, estimated and catch-up bills, mapping issues and warnings. missing_value_percentage and coverage are already percentages. ALIGNED and CATCH_UP_PENDING are fixture alignment strings. Keep counts separate from rates.
- Queues join current ticket summaries to run findings. finding.energy_kwh and conservative_energy_kwh are case allocations, confidence is a fraction, priority an integer. Missing ticket is null. /tickets filters current state by status/team. /audit is newest first and filters resource_type/resource_id. previous_state and new_state describe changes, request_id ties events to requests. Empty queues, tickets, evidence and audit lists are valid.
- Adjusted loss combines selected feeder energy with current ticket states for eligible baselines through that run. Earliest nonoverlapping scopes take precedence. Identified gaps, team amounts, intervention and blocked buckets can overlap conceptually. Count only active verified credits toward reduction. Aggregate ALL has null original AT&C and collection percentages. Seed 42 showed 1,560 identified kWh and zero verified reduction. Do not report this as official AT&C improvement.

### Ticket actions

Use the UUID id for paths and ticket_number for display. Choose feeder scope or one DTR/group. A linked finding must match scope and team. Duplicate creation returned 201 with meta.duplicate=true. Manual unlinked tickets lack verified baselines. Send the latest integer version in If-Match on mutations of existing tickets. PATCH also accepts version. Refresh on conflict. assigned_user_id must identify an active matching officer. No officer directory endpoint.

OPEN/REOPENED → ASSIGNED, IN_PROGRESS, BLOCKED or REJECTED. ASSIGNED → IN_PROGRESS, BLOCKED or REJECTED. IN_PROGRESS → BLOCKED or REJECTED. BLOCKED → IN_PROGRESS or REJECTED. PATCH cannot supply a non-null closure_reason. Record intervention with form reason while in progress. Upload fresh multipart evidence using file, optional description and evidence_type PHOTO, REPORT, DOCUMENT, NOTE, OTHER or METER_READING (JPEG/PNG/PDF/UTF-8 txt, default 10 MB). Use FormData and let the browser set the boundary. Read downloads with response.blob().

POST verify moves to PENDING_VERIFICATION. Close requires reason and a valid verification_run_id in practice. Matching pre/post windows, scope, quality, independent observations and conservative attribution are required. The mock run lacks these. Reopen with reason from pending, rejected or closed removes active credit and requires fresh work. See [workflow rules](api_contract.md).

## React 19 and Vite 6

Use VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1 in frontend .env.local and restart Vite. The following module uses native fetch for JSON. Keep it in documentation until implementation. It groups the six main reads and fails the group together. Load permission-dependent panels separately.

```js
import { useEffect, useState } from "react"

const base = (import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000/api/v1").replace(/\/$/, "")
let token = ""
export function logout() { token = "" }

export async function api(path, query = {}, { body, signal } = {}) {
  const url = new URL(base + path)
  for (const [key, value] of Object.entries(query)) {
    if (value != null && value !== "") url.searchParams.set(key, String(value))
  }
  const headers = {}
  if (token) headers.Authorization = "Bearer " + token
  if (body) headers["Content-Type"] = "application/json"
  const res = await fetch(url, {
    method: body ? "POST" : "GET", headers, signal,
    body: body ? JSON.stringify(body) : undefined
  })
  const result = await res.json().catch(() => null)
  if (!res.ok || !result || result.success === false) {
    if (res.status === 401) logout()
    const detail = result?.detail ?? result?.error?.message ?? res.statusText
    throw Object.assign(new Error(typeof detail === "string" ? detail : JSON.stringify(detail)),
      { status: res.status, requestId: res.headers.get("X-Request-ID") })
  }
  return result
}

export async function login(username, password) {
  logout()
  const login = await api("/auth/login", {}, { body: { username, password } })
  token = login.data.access_token
  return (await api("/auth/me")).data
}

async function pages(path, query, signal) {
  const rows = []
  for (let page = 1; ; page++) {
    const r = await api(path, { ...query, page, page_size: 100 }, { signal })
    rows.push(...r.data)
    if (page >= (r.meta?.total_pages ?? 1)) return rows
  }
}
export const listRuns = signal => pages("/pipeline/runs", {}, signal)

export async function startDemo(signal) {
  const { data } = await api("/pipeline/run", {}, { signal,
    body: { dataset_mode: "simulated", integration_mode: "mock", seed: 42 } })
  for (let n = 0; n < 90; n++) {
    const { data: run } = await api("/pipeline/runs/" + encodeURIComponent(data.run_id), {}, { signal })
    if (run.status === "COMPLETED") return run
    if (["FAILED", "CANCELLED"].includes(run.status))
      throw new Error(run.error_message || run.status)
    await new Promise(resolve => setTimeout(resolve, 1000))
  }
  throw new Error("Polling timed out. Check run " + data.run_id)
}

export async function dashboard(runId, feederId, signal) {
  const q = { run_id: runId }
  const filtered = { ...q, feeder_id: feederId }
  const [feeders, transformers, inspections, meters, evaluation, quality] =
    await Promise.all([
      pages("/feeders", q, signal),
      pages("/transformers", filtered, signal),
      api("/inspections", { ...filtered, limit: 200 }, { signal }),
      pages("/meter-next", filtered, signal),
      api("/evaluation", q, { signal }),
      api("/data-quality", q, { signal })
    ])
  return { feeders, transformers, inspections: inspections.data, meters,
    evaluation: evaluation.data, quality: quality.data }
}

export function useDashboard(run, feederId) {
  const id = run?.status === "COMPLETED" ? run.run_id : null
  const key = JSON.stringify([id, feederId])
  const [state, set] = useState(null)
  useEffect(() => {
    if (!id) { set(null); return }
    const controller = new AbortController()
    const { signal } = controller
    set({ key, loading: true })
    dashboard(id, feederId, signal).then(
      data => { if (!signal.aborted) set({ key, data }) },
      error => { if (!signal.aborted) set({ key, error }) }
    )
    return () => controller.abort()
  }, [id, feederId, key])
  if (!id) return { empty: true }
  return state?.key === key ? state : { loading: true }
}

export function inputMWh(row) {
  if (row.resolvability_status !== "RESOLVABLE") return null
  const kWh = row.measured_input_energy_kwh ?? row.estimated_input_energy_kwh
  return kWh == null ? null : kWh / 1000
}
```

Suggested component wiring after importing the functions above. Call hooks unconditionally inside the component. Bind signIn to form submission, execute to an authorized button and setFeederId to the selected row’s feeder_id.

```js
const [user, setUser] = useState(null)
const [run, setRun] = useState(null)
const [feederId, setFeederId] = useState(null)
const [problem, setProblem] = useState(null)
const [busy, setBusy] = useState(false)
const view = useDashboard(run, feederId)

async function signIn(username, password) {
  setBusy(true)
  setProblem(null)
  setUser(null)
  setRun(null)
  setFeederId(null)
  try {
    setUser(await login(username, password))
    setRun((await listRuns()).find(r => r.status === "COMPLETED") ?? null)
  } catch (e) { setProblem(e) }
  finally { setBusy(false) }
}

async function execute() {
  if (busy || !["ADMIN", "ANALYST"].includes(user?.role)) return
  setBusy(true)
  setProblem(null)
  try {
    const completed = await startDemo()
    setFeederId(null)
    setRun(completed)
  } catch (e) { setProblem(e) }
  finally { setBusy(false) }
}
```

1. Render sign-in, then a run selector from listRuns(). Check busy, problem and view.error before empty states. Disable concurrent actions. Keep the old run visibly identified while polling. On changing runs clear selected DTR, feeder and stale detail. Refresh queues, accounting and tickets after execution or mutation.
2. Render view.loading, then view.data.feeders and filtered view.data.transformers. Use view.data.quality by feeder_id. The hook leaves overview and evaluation run-wide. Handle empty arrays without indexing row zero. Use null guards before formatting. Show run provenance next to results.
3. Load authorized panels with api("/queues", {run_id: run.run_id}), api("/tickets"), api("/adjusted-loss", {run_id: run.run_id}) and api("/audit"). Hide unauthorized actions. On 401 clear user, run and cached data and return to login. On 403 show restricted access. On 404 check run or selection. On 409 reload state and inspect detail before retry. On 422 show field locations. On 503 explain unsupported adapters. Check CORS and server reachability for network failures. Preserve X-Request-ID for support. Never auto-retry mutations.
4. Replace overview and feeder rows first, then DTRs and quality, inspections and meter placement, evaluation availability, then operational panels. Leave topology, sign-off and measured performance pending.

## Verification and documentation differences

- Isolated temporary backend copy, separate SQLite and data directory, Python 3.11.6 with installed packages inherited by a temporary virtual environment. Ran scripts/start.bat with stop-file support and PORT=18543 on loopback. No dependency bootstrap or Linux/production test. Uvicorn logged completed shutdown. The PowerShell wrapper reported exit 1 with native stderr logging. The HTTP results and shutdown were independently observed.
- python -m pytest -q ran 93 tests, 93 passed, 0 failed, 0 skipped in 9.80 s. Tests include synthetic verification scenarios unavailable through live mock inputs. No implementation edits. HTTP captures cover 74 requests across 40 operations, 39 with a 2xx response. Close returned 409 only. No successful recovery claim. Viewer read feeders but received 403 on tickets and run start. Analyst started a run but received 403 on demo status. Desk could read DESK and was denied ENGINEERING. Auditor read audit. No bearer returned 401 on feeders. CORS preflights from localhost:5173 and 127.0.0.1:5173 returned 200 and 400 respectively.
- Live OpenAPI parsed equal to docs/openapi.json. Treat generic documented error listings as possibilities. Validation handler returns detail entries with loc and type only. frontend_integration.md overstates uniform provenance. Login and audit can report is_mock=false, demo status can omit meta, run detail carries modes inside data, and some routes hardcode mock flags. Meta schema defaults are not guaranteed wire fields. The README example directory differs from this checkout. The architecture diagram is conceptual, routes also query SQLAlchemy and storage directly. Team file contracts are not HTTP integrations.
- This was HTTP and source verification. No live React application changes, production run or user database access.

## Typed field dictionary

Generated from live OpenAPI. Each list suffix [] means array. A question mark marks an optional property, “or null” permits explicit JSON null. Objects with unspecified keys are shown in the samples. Dates are ISO date-time strings. IDs are strings, _pct is percentage points, _kwh energy, _inr rupees. Rank starts at 1. String categories described above are observed values unless schema-constrained.

- **Accepted** run_id: string, status: PipelineStatus
- **AdjustedLossRead** feeder_id: string, original_atc_loss_pct: number or null, original_input_energy_kwh: number, original_billed_energy_kwh: number, original_collection_efficiency_pct: number or null, identified_energy_gaps_kwh: number, desk_energy_kwh: number, engineering_energy_kwh: number, registry_energy_kwh: number, open_vigilance_energy_kwh: number, energy_under_intervention_kwh: number, blocked_energy_kwh: number, unresolved_energy_kwh: number, verified_gap_reduction_kwh: number, remaining_unresolved_kwh: number, tickets_by_status: object, tickets_by_team: object, warning?: string or null
- **Artifact** file: string, sha256: string, rows?: integer or null, schema_version?: string or null
- **Attachment** id: string, sha256: string, original_filename: string, uploaded_at?: date-time or null, evidence_type?: string or null, version?: integer or null
- **AuditRead** id: string, actor_id: string or null, action: string, resource_type: string, resource_id: string, previous_state: object or null, new_state: object or null, request_id: string or null, timestamp: date-time
- **Baselines** feeder_balance_baseline: object, proportional_allocation_baseline: object, random_inspection_baseline: object
- **Coverage** empirical_90_interval_coverage: number or null, error_vs_metering_coverage: object[], ground_truth_available: boolean
- **DataQualityRead** feeder_id: string, record_count: integer, missing_value_counts?: object={}, missing_value_percentage: number, invalid_records: integer, duplicate_records: integer, billing_alignment_status: string, estimated_bill_count: integer, catch_up_bill_count: integer, mapping_issue_count: integer, dtr_metering_coverage_pct: number, quality_score: number, warnings?: string[], run_id: string
- **Demo** demo_mode: boolean, dataset_mode: string, integration_mode: string, is_mock: boolean, demo_seed: integer
- **EvaluationRead** transformer_input_mae_kwh?: number or null, transformer_input_rmse_kwh?: number or null, empirical_90_interval_coverage?: number or null, precision_at_k?: object or null, inspection_hit_rate?: number or null, meter_placement_gain?: number or null, error_vs_metering_coverage?: object[], feeder_balance_baseline?: object or null, proportional_allocation_baseline?: object or null, random_inspection_baseline?: object or null, sample_counts?: object={}, evaluation_dataset_id: string, evaluation_period: object, metric_units?: object={}, ground_truth_available: boolean, is_mock: boolean, provenance: string
- **Explanation** dtr_id: string, cause_hypotheses: string[], explanations: string[]
- **FeederRead** feeder_id: string, feeder_name: string, division: string, subdivision: string, analysis_start: date-time, analysis_end: date-time, input_energy_kwh: number, billed_energy_kwh: number, billing_efficiency_pct?: number or null, collection_efficiency_pct?: number or null, atc_loss_pct?: number or null, technical_loss_kwh: number, legitimate_unmetered_energy_kwh: number, unresolved_energy_kwh: number, dtr_count: integer, metered_dtr_count: integer, dtr_metering_coverage_pct: number, risk_level: string, rank: integer, trend?: string=STABLE, data_quality_score: number, run_id: string, ranking_score?: number or null, ranking_basis?: string or null, ranking_factors?: object or null
- **FindingRead** finding_id: string, run_id: string, feeder_id: string, dtr_id?: string or null, group_id?: string or null, cause_category: string, description: string, confidence: number, energy_kwh: number, conservative_energy_kwh: number, assigned_team: string, priority: integer, supporting_evidence?: string[], explanation?: string=, analysis_start: date-time, analysis_end: date-time, created_at: date-time, is_mock?: boolean=True, source_module?: string=mock-ai, unit?: string or null, observed?: boolean=False, quality_valid?: boolean=False, gap_lower_kwh?: number or null, gap_upper_kwh?: number or null, attribution_limit_kwh?: number or null, observation_id?: string or null
- **Health** status: string, version: string, database: string, integration_mode: string, is_mock: boolean
- **InspectionRead** rank: integer, finding_id: string, feeder_id: string, dtr_id?: string or null, conservative_recoverable_energy_kwh: number, tariff_inr_per_kwh: number, recovery_probability: number, inspection_cost_inr: number, expected_net_value_inr: number, recommendation: string, abstain_reason?: string or null, run_id: string
- **LoginRequest** username: string, password: string
- **Manifest** run_id: string, schema_version: string, files: object, manifest_sha256: string, manifest_file_sha256?: string or null
- **Meta** duplicate?: boolean or null, run_id?: string or null, dataset_mode?: string or null, integration_mode?: string or null, is_mock?: boolean=False, schema_version?: string=1.0, page?: integer or null, page_size?: integer or null, total?: integer or null, total_pages?: integer or null
- **MeterNextRead** rank: integer, dtr_id: string, feeder_id: string, current_uncertainty_width_kwh: number, expected_uncertainty_reduction_kwh: number, estimated_meter_cost_inr: number, uncertainty_reduction_per_rupee: number, rationale: string, run_id: string
- **PipelineRunRead** run_id: string, dataset_mode: string, integration_mode: string, dataset_version: string, dataset_hash: string, schema_version: string, module_versions: object, analysis_start: date-time, analysis_end: date-time, status: PipelineStatus, current_stage: string or null, progress_pct: number, started_at: date-time, completed_at: date-time or null, error_message: string or null, output_manifest: Manifest or null, created_by: string or null
- **PipelineRunRequest** dataset_mode?: string=simulated, integration_mode?: string=mock, dataset_version?: string=demo-1.0, analysis_start?: date-time or null, analysis_end?: date-time or null, seed?: integer=42
- **PipelineStatus** PENDING, RUNNING, COMPLETED, FAILED, CANCELLED
- **Queue** finding: FindingRead, ticket: Summary or null
- **Summary** id: string, ticket_number: string, status: string
- **Team** DESK, ENGINEERING, REGISTRY, VIGILANCE
- **TicketCreate** feeder_id: string, dtr_id?: string or null, group_id?: string or null, owner_team: Team, finding_id?: string or null, priority?: integer=3, baseline_gap_kwh?: number=0
- **TicketRead** id: string, ticket_number: string, stable_case_key: string, feeder_id: string, dtr_id: string or null, group_id: string or null, owner_team: string, assigned_user_id: string or null, status: string, priority: integer, baseline_gap_kwh: number, latest_gap_kwh: number or null, attached_energy_kwh: number, verified_gap_reduction_kwh: number, created_at: date-time, updated_at: date-time, intervention_at: date-time or null, closed_at: date-time or null, closure_reason: string or null, baseline_run_id: string or null, verification_run_id: string or null, version: integer
- **TicketUpdate** version?: integer or null, status?: string or null, assigned_user_id?: string or null, priority?: integer or null, closure_reason?: string or null
- **Token** access_token: string, token_type: string, expires_in_minutes: integer
- **TransformerRead** dtr_id: string, feeder_id: string, dtr_name: string, capacity_kva: number, metering_status: string, input_energy_source: string, measured_input_energy_kwh?: number or null, estimated_input_energy_kwh?: number or null, lower_bound_kwh?: number or null, upper_bound_kwh?: number or null, interval_confidence?: number or null, billed_energy_kwh?: number or null, technical_loss_kwh?: number or null, legitimate_unmetered_energy_kwh?: number or null, proration_uncertainty_kwh?: number or null, conservative_excess_energy_kwh?: number or null, resolvability_status: string, resolvability_reason: string, group_id?: string or null, risk_score: number, risk_level: string, assigned_team: string, cause_hypotheses?: string[], explanations?: string[], latitude?: number or null, longitude?: number or null, analysis_start: date-time, analysis_end: date-time, run_id: string
- **Trend** analysis_start: date-time, analysis_end: date-time, atc_loss_pct: number or null, trend: string, run_id: string
- **UserRead** id: string, username: string, role: string, team: string or null, is_active: boolean


## Actual dashboard payloads

These are individual data rows or data objects from the recorded GETs, using the fifth DTR to illustrate estimation. For exact query/path values, full arrays, envelopes, other endpoints and errors open [the companion JSON](frontend_api_samples.json).

#### GET /api/v1/feeders · 200

```json
{
  "feeder_id": "FDR-001",
  "feeder_name": "Urban Central",
  "division": "Bhubaneswar",
  "subdivision": "Zone-1",
  "analysis_start": "2026-11-23T07:11:24.368548Z",
  "analysis_end": "2026-12-23T07:11:24.368548Z",
  "input_energy_kwh": 9200.0,
  "billed_energy_kwh": 7360.0,
  "billing_efficiency_pct": 80.0,
  "collection_efficiency_pct": 94.0,
  "atc_loss_pct": 24.8,
  "technical_loss_kwh": 215.0,
  "legitimate_unmetered_energy_kwh": 340.0,
  "unresolved_energy_kwh": 1285.0,
  "dtr_count": 6,
  "metered_dtr_count": 4,
  "dtr_metering_coverage_pct": 66.7,
  "risk_level": "HIGH",
  "rank": 1,
  "trend": "WORSENING",
  "data_quality_score": 92.0,
  "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0",
  "ranking_score": 9200.0,
  "ranking_basis": "Mock: descending input energy (kWh)",
  "ranking_factors": {
    "input_energy_kwh": 9200.0
  }
}
```

#### GET /api/v1/transformers · 200

```json
{
  "dtr_id": "DTR-005",
  "feeder_id": "FDR-001",
  "dtr_name": "Anonymised DTR 5",
  "capacity_kva": 250.0,
  "metering_status": "UNMETERED",
  "input_energy_source": "ESTIMATED",
  "measured_input_energy_kwh": null,
  "estimated_input_energy_kwh": 540.0,
  "lower_bound_kwh": 465.0,
  "upper_bound_kwh": 635.0,
  "interval_confidence": 0.9,
  "billed_energy_kwh": 400.0,
  "technical_loss_kwh": 35.0,
  "legitimate_unmetered_energy_kwh": 20.0,
  "proration_uncertainty_kwh": 30.0,
  "conservative_excess_energy_kwh": 0.0,
  "resolvability_status": "RESOLVABLE",
  "resolvability_reason": "Illustrative mock reconciliation",
  "group_id": null,
  "risk_score": 35.0,
  "risk_level": "MEDIUM",
  "assigned_team": "DESK",
  "cause_hypotheses": [
    "COLLECTION_INEFFICIENCY"
  ],
  "explanations": [
    "Illustrative mock result; not a consumer accusation or validated finding."
  ],
  "latitude": 20.29,
  "longitude": 85.82,
  "analysis_start": "2026-11-23T07:11:24.368548Z",
  "analysis_end": "2026-12-23T07:11:24.368548Z",
  "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0"
}
```

#### GET /api/v1/inspections · 200

```json
{
  "rank": 1,
  "finding_id": "e7919c4d-45c6-5108-87c8-aff0d2ef328b",
  "feeder_id": "FDR-001",
  "dtr_id": "DTR-001",
  "conservative_recoverable_energy_kwh": 120.0,
  "tariff_inr_per_kwh": 7.5,
  "recovery_probability": 0.75,
  "inspection_cost_inr": 5000.0,
  "expected_net_value_inr": -4325.0,
  "recommendation": "INSPECT",
  "abstain_reason": null,
  "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0"
}
```

#### GET /api/v1/meter-next · 200

```json
{
  "rank": 1,
  "dtr_id": "DTR-021",
  "feeder_id": "FDR-004",
  "current_uncertainty_width_kwh": 150.0,
  "expected_uncertainty_reduction_kwh": 104.0,
  "estimated_meter_cost_inr": 18000.0,
  "uncertainty_reduction_per_rupee": 0.0057777777777777775,
  "rationale": "Highest uncertainty reduction among the relevant mock unmetered assets",
  "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0"
}
```

#### GET /api/v1/evaluation · 200

```json
{
  "transformer_input_mae_kwh": null,
  "transformer_input_rmse_kwh": null,
  "empirical_90_interval_coverage": null,
  "precision_at_k": null,
  "inspection_hit_rate": null,
  "meter_placement_gain": null,
  "error_vs_metering_coverage": [],
  "feeder_balance_baseline": {
    "mae_kwh": 310.0,
    "is_mock": true
  },
  "proportional_allocation_baseline": {
    "mae_kwh": 260.0,
    "is_mock": true
  },
  "random_inspection_baseline": {
    "hit_rate": 0.18,
    "is_mock": true
  },
  "sample_counts": {
    "transformers": 24,
    "feeders": 4
  },
  "evaluation_dataset_id": "MOCK-SIM-42",
  "evaluation_period": {
    "start": "2026-11-23T07:11:24.368548+00:00",
    "end": "2026-12-23T07:11:24.368548+00:00"
  },
  "metric_units": {
    "energy": "kWh",
    "cost": "INR"
  },
  "ground_truth_available": false,
  "is_mock": true,
  "provenance": "Illustrative mock evaluation; not experimentally validated"
}
```

#### GET /api/v1/data-quality · 200

```json
{
  "feeder_id": "FDR-001",
  "record_count": 1000,
  "missing_value_counts": {
    "mapping": 3,
    "meter_reading": 12
  },
  "missing_value_percentage": 1.5,
  "invalid_records": 0,
  "duplicate_records": 0,
  "billing_alignment_status": "ALIGNED",
  "estimated_bill_count": 18,
  "catch_up_bill_count": 0,
  "mapping_issue_count": 2,
  "dtr_metering_coverage_pct": 66.7,
  "quality_score": 92.0,
  "warnings": [
    "Illustrative mock data"
  ],
  "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0"
}
```

#### GET /api/v1/queues · 200

```json
{
  "finding": {
    "finding_id": "e7919c4d-45c6-5108-87c8-aff0d2ef328b",
    "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0",
    "feeder_id": "FDR-001",
    "dtr_id": "DTR-001",
    "group_id": null,
    "cause_category": "BILLING_ERROR",
    "description": "Illustrative mock reconciliation finding",
    "confidence": 0.75,
    "energy_kwh": 180.0,
    "conservative_energy_kwh": 120.0,
    "assigned_team": "DESK",
    "priority": 1,
    "supporting_evidence": [
      "mock-physics",
      "mock-data"
    ],
    "explanation": "This is synthetic demonstration evidence, not a theft accusation.",
    "analysis_start": "2026-11-23T07:11:24.368548Z",
    "analysis_end": "2026-12-23T07:11:24.368548Z",
    "created_at": "2026-11-23T07:11:24.368548Z",
    "is_mock": true,
    "source_module": "mock-ai",
    "unit": "kWh",
    "observed": false,
    "quality_valid": false
  },
  "ticket": {
    "id": "8211532e-04cf-4873-94d4-115e7b7e2da8",
    "ticket_number": "TKT-BA6591D6",
    "status": "OPEN"
  }
}
```

#### GET /api/v1/tickets · 200

```json
{
  "id": "01747832-f61f-42e2-81f7-8e8b3837c69b",
  "ticket_number": "TKT-513F883D",
  "stable_case_key": "1701a3e986170c27b8db7664",
  "feeder_id": "FDR-004",
  "dtr_id": "DTR-022",
  "group_id": null,
  "owner_team": "REGISTRY",
  "assigned_user_id": null,
  "status": "OPEN",
  "priority": 1,
  "baseline_gap_kwh": 75.0,
  "latest_gap_kwh": 75.0,
  "attached_energy_kwh": 75.0,
  "verified_gap_reduction_kwh": 0.0,
  "created_at": "2026-12-23T07:11:24.746753Z",
  "updated_at": "2026-12-23T07:11:24.746753Z",
  "intervention_at": null,
  "closed_at": null,
  "closure_reason": null,
  "baseline_run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0",
  "verification_run_id": null,
  "version": 1
}
```

#### GET /api/v1/adjusted-loss · 200

```json
{
  "feeder_id": "ALL",
  "original_atc_loss_pct": null,
  "original_input_energy_kwh": 28300.0,
  "original_billed_energy_kwh": 21390.5,
  "original_collection_efficiency_pct": null,
  "identified_energy_gaps_kwh": 1560.0,
  "desk_energy_kwh": 390.0,
  "engineering_energy_kwh": 390.0,
  "registry_energy_kwh": 390.0,
  "open_vigilance_energy_kwh": 390.0,
  "energy_under_intervention_kwh": 0.0,
  "blocked_energy_kwh": 0.0,
  "unresolved_energy_kwh": 1560.0,
  "verified_gap_reduction_kwh": 0.0,
  "remaining_unresolved_kwh": 1560.0,
  "tickets_by_status": {
    "OPEN": 16
  },
  "tickets_by_team": {
    "DESK": 4,
    "ENGINEERING": 4,
    "REGISTRY": 4,
    "VIGILANCE": 4
  },
  "warning": "Intervention accounting is not an official AT&C loss reduction."
}
```

#### GET /api/v1/audit · 200

```json
{
  "id": "fc74f2ce-0b42-4db3-9d18-43401f0ec164",
  "actor_id": "a9d2c65c-f2ae-4fb6-9516-038934938123",
  "action": "PIPELINE_COMPLETED",
  "resource_type": "pipeline",
  "resource_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0",
  "previous_state": {
    "status": "RUNNING"
  },
  "new_state": {
    "status": "COMPLETED"
  },
  "request_id": "5e0d9c0c-a21f-40ed-b790-d549decaba35",
  "timestamp": "2026-12-23T07:11:24.747803Z"
}
```

#### GET /api/v1/pipeline/runs · 200

```json
{
  "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0",
  "dataset_mode": "simulated",
  "integration_mode": "mock",
  "dataset_version": "demo-1.0",
  "dataset_hash": "7c3446b1cc78a79a3080d1dd7a7ffef986d845d159e9d29620bc21e0583c987a",
  "schema_version": "1.1",
  "module_versions": {
    "seed": "42",
    "data": "mock-1.0",
    "simulator": "mock-1.0",
    "physics": "mock-1.0",
    "ai": "mock-1.0"
  },
  "analysis_start": "2026-11-23T07:11:24.368548Z",
  "analysis_end": "2026-12-23T07:11:24.368548Z",
  "status": "COMPLETED",
  "current_stage": "completed",
  "progress_pct": 100.0,
  "started_at": "2026-12-23T07:11:24.369547Z",
  "completed_at": "2026-12-23T07:11:24.747803Z",
  "error_message": null,
  "output_manifest": {
    "run_id": "b8c4307b-a143-40f8-b55c-225d5bfffbd0",
    "schema_version": "1.1",
    "files": {
      "feeders": {
        "file": "feeders.parquet",
        "sha256": "ede04ec5bfb777b6f0a3df33ca3acb9691011b3e308297070f5c270f8785e527",
        "rows": 4
      },
      "transformers": {
        "file": "transformers.parquet",
        "sha256": "96ddef9ecf61a51e26416eac063e806d01023670d6b53dc7a15f06a9818b5e70",
        "rows": 24
      },
      "findings": {
        "file": "findings.parquet",
        "sha256": "927b74a6783356584905a85b55554afa99d1ebd36784cae47c5d4256129811c3",
        "rows": 16
      },
      "inspections": {
        "file": "inspections.parquet",
        "sha256": "90eb3f09741ec13dc85c3eff6b998f5448bb6edb644c95d855dc3718fb65df2f",
        "rows": 16
      },
      "meter_next": {
        "file": "meter_next.parquet",
        "sha256": "4271381f6aa94e201d69132516be8b7786386351a88f07acb0b756bc4fb297b0",
        "rows": 10
      },
      "data_quality": {
        "file": "data_quality.parquet",
        "sha256": "158ba1036d832515ba633950b41b1cdec6a147feb602e3ea659caac9ddf5c47e",
        "rows": 4
      },
      "evaluation": {
        "file": "evaluation.json",
        "sha256": "0601891150d58f6eed3fb36c199289b1388be5d9de545d8eda544149165c223b",
        "schema_version": "1.0"
      }
    },
    "manifest_sha256": "8a46780014236ecc1777dc26a5d119e8c314f19d5877ff18cdda5e0c8abe9ad7",
    "manifest_file_sha256": "c05bb9b07f0f9dcf7a4b8a7daebb4405fdab3d9b7ae25f1c90542e7ce0f95dae"
  },
  "created_by": "a9d2c65c-f2ae-4fb6-9516-038934938123"
}
```

