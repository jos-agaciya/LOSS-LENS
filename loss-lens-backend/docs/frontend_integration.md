# Frontend Integration

Use base URL `http://localhost:8000/api/v1`. Poll pipeline runs after a `202` response. Successful and paginated responses expose `run_id`, dataset and mock provenance.

Recommended dashboard calls:
- `/feeders`
- `/transformers/{dtr_id}/explanations`
- `/queues/{team}`
- `/inspections`
- `/meter-next`
- `/evaluation`
- `/data-quality`
- `/tickets`

CORS allows `http://localhost:3000` and `http://localhost:5173` by default. Configure origins through `CORS_ORIGINS`.
