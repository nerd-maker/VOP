# VirtualPharma-India

India-specific PBPK and population simulation platform for Indian CROs and pharma teams. The platform now includes:

- India-calibrated 14-compartment PBPK simulation
- ADMET enrichment and species translation
- Monte Carlo virtual Indian populations
- CDSCO Schedule Y report generation
- RegCheck-India bridge integration
- Immutable audit trail and reproducibility snapshots

## Quick Start

### Prerequisites

- Docker Desktop
- Node.js 20+
- Python 3.11+

### Run with Docker Compose

```bash
docker-compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`
- API health: `http://localhost:8000/health`
- MinIO console: `http://localhost:9001`
- MLflow: `http://localhost:5000`
- ChromaDB: `http://localhost:8001`

### Run Tests

```bash
python -m pytest backend/tests -v --asyncio-mode=auto
python backend/tests/smoke_test.py
cd frontend && npm run build
```

## Architecture

```text
backend/
  app/
    main.py
    config.py
    database.py
    models/
    schemas/
    routers/
    services/
    workers/
    ml/
    data/
    utils/
  alembic/
  tests/
frontend/
  app/
  components/
  lib/
docker-compose.yml
docker-compose.prod.yml
```

## Core Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+asyncpg://pharma:pharma123@postgres:5432/virtualpharma` | Backend PostgreSQL |
| `REDIS_URL` | `redis://redis:6379/0` | Celery broker |
| `MINIO_ENDPOINT` | `minio:9000` | Object storage |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000,https://yourdomain.com` | Allowed frontend origins |
| `REGCHECK_API_URL` | `https://regcheck-india.vercel.app/api` | RegCheck-India bridge |
| `REGCHECK_API_KEY` | empty | Bridge authentication |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Frontend API base |
| `NEXT_PUBLIC_REGCHECK_ENABLED` | `true` | Enables RegCheck push button |

## Managed Deployment

- [render.yaml](C:\Users\Utkarsh\Desktop\VOP\render.yaml) provisions the Render backend stack for the API, Celery worker, Postgres, Redis, and a private MinIO service.
- [VERCEL.md](C:\Users\Utkarsh\Desktop\VOP\deploy\VERCEL.md) is the frontend deployment checklist for Vercel.
- [virtualpharma.conf](C:\Users\Utkarsh\Desktop\VOP\deploy\nginx\virtualpharma.conf) remains the VPS/Nginx option if you later move off managed hosting.

## Phase 5 Regulatory Layer

Phase 5 turns simulation outputs into regulatory deliverables:

- DOCX and PDF CDSCO Schedule Y reports from completed Monte Carlo batches
- ICH E5 ethnic sensitivity language and Indian population dose recommendations
- RegCheck-India push workflow with Schedule Y PK payloads and compliance checklist hints
- Immutable audit logs and simulation snapshots with SHA256 integrity checks
- Frontend report preview, download controls, and audit verification

### Key Regulatory Endpoints

- `GET /api/v1/simulation-batches/{id}/report/docx`
- `GET /api/v1/simulation-batches/{id}/report/pdf`
- `POST /api/v1/simulation-batches/{id}/push-to-regcheck`
- `GET /api/v1/simulation-batches/{id}/audit`
- `POST /api/v1/simulation-batches/{id}/verify-integrity`

## Simulation Workflow

1. Create a project and a drug version.
2. Run a PBPK or Monte Carlo batch.
3. Review Indian subgroup risk flags.
4. Open the report preview page for a completed simulation batch.
5. Download DOCX or PDF output for regulatory use.
6. Push the result to RegCheck-India when dossier workflow handoff is needed.

## Scientific Basis

VirtualPharma-India incorporates Indian population parameters from:

- IndiGen Programme pharmacogenomics
- NFHS-5 physiological distributions
- SEEK India CKD prevalence data
- Indian diabetes and special-population prevalence datasets

These corrections affect CYP2C19, CYP3A5, NAT2, renal function, and body-composition assumptions that are often misrepresented by Western-default PBPK tools.

RegCheck-India | Dombivli, Maharashtra
