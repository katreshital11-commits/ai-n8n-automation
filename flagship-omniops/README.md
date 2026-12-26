# OmniOps — AI-Ready Business Operations Hub

**A reference implementation by OmniEngine AI Studio**

OmniOps demonstrates how a business can bring lead intake, qualification, follow-up visibility, operational reporting, and human oversight into one controlled workflow.

> Status: working reference implementation / local demo. This repository does not claim a live customer deployment, production SLA, or measured business outcome.

## Why this project exists

Businesses receive enquiries from WhatsApp, websites, email, and sales teams. Information is often copied manually between tools, follow-ups become difficult to track, and managers lack a single view of incoming work.

OmniOps provides a small, inspectable foundation for that process:

1. Capture a lead through an authenticated API.
2. Validate the request and require an idempotency key.
3. Classify the lead using transparent baseline rules.
4. Store the lead and an audit event atomically in SQLite.
5. Give the team a dashboard for lead visibility and status updates.
6. Expose a summary endpoint for operational reporting.

The rules-based classifier is deliberately transparent. An LLM provider can be added behind the same classification boundary later, with human review and confidence controls; no external AI call is represented as active in this demo.

## What is included

| Capability | Implementation in this demo |
|---|---|
| Lead intake API | FastAPI, Pydantic validation |
| Duplicate delivery protection | Required `Idempotency-Key`, unique database constraint, payload fingerprint |
| Lead prioritisation | Explainable keyword-based baseline rules |
| Lead lifecycle | New, contacted, qualified, won, lost |
| Operational dashboard | Lightweight browser UI |
| Reporting | Lead counts by status, channel, and priority |
| Auditability | Append-only status/intake events |
| Access control | API key for data endpoints |
| Persistence | SQLite for local demonstration |
| Container setup | Dockerfile and Compose |

## Architecture

```mermaid
flowchart LR
    A[Website / WhatsApp / Email / Sales] --> B[Authenticated FastAPI Intake]
    B --> C[Schema Validation]
    C --> D[Idempotency + Fingerprint]
    D --> E[Lead Rules Engine]
    E --> F[(SQLite)]
    F --> G[Operations Dashboard]
    F --> H[Audit Events]
    F --> I[Dashboard Summary API]
    J[Human Sales Team] --> G
```

## Run locally

Requirements: Python 3.11+

```bash
cd flagship-omniops
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, set a unique API key, then export the variables in your shell. The app reads environment variables directly; the example does not load a `.env` file automatically.

```bash
# macOS / Linux
export OMNIOPS_API_KEY="replace-with-a-long-random-value"
export OMNIOPS_DATABASE_PATH="./data/omniops.db"

# Windows PowerShell
$env:OMNIOPS_API_KEY="replace-with-a-long-random-value"
$env:OMNIOPS_DATABASE_PATH="./data/omniops.db"

uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Enter the same API key in the dashboard.

API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Try the API

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/leads" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: replace-with-a-long-random-value" \
  -H "Idempotency-Key: demo-enquiry-001" \
  -d '{
    "name": "Aarav Sharma",
    "email": "aarav@example.com",
    "phone": "+91-9000000000",
    "channel": "website",
    "message": "I need a 2BHK property in Raipur. Please arrange a site visit this week.",
    "contact_consent": true
  }'
```

Send the exact same request again with the same idempotency key. The API returns the existing lead with `duplicate: true`, instead of creating another record. Reusing that key with a different payload returns HTTP 409.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/` | Operations dashboard |
| POST | `/api/v1/leads` | Create or safely replay a lead |
| GET | `/api/v1/leads` | List leads |
| PATCH | `/api/v1/leads/{lead_id}/status` | Update lead status |
| GET | `/api/v1/dashboard/summary` | Operational summary |

All `/api/v1/*` endpoints require `X-API-Key`. Lead creation also requires `Idempotency-Key`.

## Test

```bash
pip install -r requirements.txt
pytest -q
```

## Security and operational boundaries

- Use a long, unique API key outside source control.
- The default development key is intentionally unsuitable for deployment.
- Do not put real customer data into a public demo.
- SQLite is suitable for this local reference implementation, not a claim of multi-instance production readiness.
- Use HTTPS, a managed database, secret management, backups, monitoring, rate limiting, and role-based access before a real deployment.
- The demo stores contact details only to illustrate the lead lifecycle. Define retention, consent, access, and deletion policies for each customer.
- Audit events are written with lead changes, but this is not a tamper-proof compliance log.
- The classifier is deterministic keyword logic, not a trained model or an LLM.
- WhatsApp, email, CRM, calendar, and voice integrations are extension points, not active integrations in this standalone demo.

## Suggested client pilot

A real engagement would begin with one clearly scoped process, for example real-estate website and WhatsApp enquiries. OmniEngine would map the customer's existing tools, confirm consent and access requirements, agree measurable acceptance criteria, then connect and test the required channels in a customer-approved environment.

**Built by [OmniEngine AI Studio](https://www.omniengineaistudio.com/)**  
Business enquiries: contact@omniengineaistudio.com
