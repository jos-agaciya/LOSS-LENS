# Architecture

```mermaid
flowchart LR
  API[FastAPI Routes] --> S[Services and Repositories]
  S --> DB[(SQLite)]
  API --> P[Pipeline Orchestrator]
  P --> D[Data Adapter]
  P --> SIM[Simulator]
  P --> PHY[Physics Adapter]
  P --> AI[AI Adapter]
  P --> R[Parquet and JSON Result Store]
  R --> API
```

The backend is a layered modular monolith. Routes are thin, repositories own SQLAlchemy operations, pipeline adapters isolate teammate modules, and completed analytical outputs are stored outside SQLite in versioned run directories.
