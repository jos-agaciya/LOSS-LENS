# API contract 1.1

Base path /api/v1. See [generated OpenAPI](openapi.json) for each JSON, form, multipart and response schema. Use POST /auth/login with username and password, then send Authorization Bearer with the JWT. All data routes require an active account. GET /health and login are public. Swagger and schema discovery remain public. HTTP 401 means authentication failed. HTTP 403 indicates a role or team denial. Other errors include 404 for missing resources, 409 for stale versions, invalid transitions, integrity failures or insufficient verification, 413 for large evidence, 422 for invalid inputs and 503 for unavailable integrations. Errors contain detail or the existing application error envelope.

## Permissions

The previous documentation specified transitions but no full role matrix. The following conservative policy needs product-owner confirmation. Each officer column applies independently to DESK_OFFICER, ENGINEERING_OFFICER, REGISTRY_OFFICER and VIGILANCE_OFFICER, matching the user's persisted team.

| Operation | Admin | Analyst | Officer | Auditor | Viewer |
|---|---|---|---|---|---|
| Own profile, feeder and transformer analytics, inspections, meter-next, evaluation, quality and adjusted loss | Yes | Yes | Yes | Yes | Yes |
| Pipeline list, detail and manifest | Yes | Yes | Yes | Yes | Yes |
| Start pipeline | Yes | Yes | No | No | No |
| Tickets, queues, evidence metadata and bytes | All | All | Own team | All | No |
| Create, assign, change status or priority, record intervention, upload, request verification | All | All | Own team | No | No |
| Close or reopen | Yes | Yes | No | No | No |
| Audit list and resource history | Yes | No | No | Yes | No |
| Demo configuration status | Yes | No | No | No | No |
| Modify audit history or manage accounts through API | No | No | No | No | No |

Sensitive denials go to the application log with route template, actor when available, status and generated X-Request-ID. No business writes occur. Successful mutations and worker events have persisted audit records. Keep free-text reasons free of secrets.

## Workflow

Success JSON uses success, data and optional meta. File downloads return binary attachments. Page and page_size are one-based and capped at 100 for runs, feeders, transformers and meter-next. Inspections support limit up to 200. All energy fields use kWh. Timestamps are ISO 8601 UTC. Explicit input times require offsets.

POST /pipeline/run accepts simulated, mock, demo-1.0, integer seed and optional analysis_start and analysis_end. Omitted dates use the preceding 30 days. A 202 response indicates PENDING. Poll /pipeline/runs/{run_id} for RUNNING, COMPLETED or FAILED. CANCELLED is reserved. Only completed, integrity-checked results serve analytics. The run ID identifies an execution. Dataset and module provenance distinguish synthetic output.

Use the returned ticket version in If-Match as an integer on every mutation. PATCH also accepts version in JSON. Omitting both preserves older clients but cannot detect a stale client snapshot. SQLAlchemy always checks concurrent writes. Duplicate scopes return the existing ticket. Manual tickets without a linked finding lack a verified baseline and do not enter reconciliation accounting.

| From | Allowed PATCH status |
|---|---|
| OPEN, REOPENED | ASSIGNED, IN_PROGRESS, BLOCKED, REJECTED |
| ASSIGNED | IN_PROGRESS, BLOCKED, REJECTED |
| IN_PROGRESS | BLOCKED, REJECTED |
| BLOCKED | IN_PROGRESS, REJECTED |

Assignment requires an active officer on the owning team. All actions below use POST under /tickets/{ticket_id}. Record intervention with form reason while IN_PROGRESS. Upload evidence after intervention with multipart file, optional description and evidence_type PHOTO, REPORT, DOCUMENT, NOTE, OTHER or METER_READING. JPEG, PNG, PDF and UTF-8 .txt are supported up to MAX_UPLOAD_SIZE_MB (10 by default). Files are signature checked, not malware scanned. Restrict the data directory to the service account.

Use /verify to enter PENDING_VERIFICATION. Use /close with form reason and verification_run_id to enter CLOSED. Use /reopen with reason on pending, rejected or closed cases to enter REOPENED. Reopening removes active credit, retains audit and evidence and requires another intervention and fresh evidence.

## Recovery assumptions

Both runs must be complete, intact and from matching data, seed, schema and module versions. Require an equal-duration baseline ending before intervention and a post window entirely after it and before execution. The subject, cause, team and group membership must match. Require aligned quality, positive record count, zero invalid and duplicate records, explicit quality approval and distinct observed samples. A later execution alone is insufficient.

Credit equals max(0, baseline gap minus post gap). Require strictly separated uncertainty intervals and full support from both attribution limits. Ambiguous or overlapping attributions fail closed. A unique ledger entry per subject and observation records active credit. Audit history prevents reuse of a credited observation. Current ticket state is applied to baseline scopes available by the selected run, with the earliest baseline taking precedence on overlap. Original AT&C stays separate. Identified energy includes closed baselines, and only active ledger credit reduces unresolved kWh. This is intervention accounting, not official AT&C reduction.
