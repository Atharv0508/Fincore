<div align="center">

# FinCore

**PayPal reconciliation you can trust.** AI suggests the matches, you approve every change, and every decision is logged.

[**Live demo → fin-core.live**](https://fin-core.live) · click **Try the demo** (no sign-up, read-only sample data)

</div>

<!-- Add screenshots to docs/screenshots/ and uncomment:
![Dashboard](docs/screenshots/dashboard.png)
![Match review](docs/screenshots/review.png)
![Assistant](docs/screenshots/assistant.png)
-->

## What it does

Small businesses collect money through PayPal invoices, but invoices, payments, fees and refunds live in different places and rarely line up by themselves. FinCore connects to a PayPal account, pulls invoices and transactions, and works out which payment settles which invoice.

- **Matching engine.** A pure, weighted scorer (amount 0.5, payer email 0.3, date 0.2). Exact amount + email + date matches are confirmed automatically; weaker candidates become *suggestions* for a human to review.
- **Reconciliation states.** Each invoice is `unpaid`, `partial`, `paid`, `exception` or `refunded`, including refunds and chargebacks with fee adjustments.
- **AI assistant.** A tool-calling agent answers questions about your data (invoices, payments, unmatched items) and can *propose* actions. Proposals do nothing until a human approves them.
- **Audit log.** Every automatic and human decision is written to an append-only log.
- **Sync.** A scheduled worker refreshes each connection every 15 minutes, and signed PayPal webhooks trigger a debounced refresh. A database lease prevents two workers syncing the same connection.
- **Auth.** Google sign-in and email + password (argon2), plus a read-only demo account enforced on the server.

## Design decisions worth reading

| Decision | Why |
|---|---|
| **The AI never writes directly.** It can only create *proposals*; approving one runs the same service code a button click would. | Keeps a human accountable for every change and makes prompt injection low-impact. |
| **Matching is a pure function** (`propose_matches`) with no I/O. | Easy to test exhaustively; the database layer applies the result. |
| **Money is `NUMERIC`, never float**, and travels as strings in the API. | No rounding drift. |
| **Append-only audit log** written in the same transaction as the change. | The history can't disagree with the data. |
| **Per-connection DB lease** instead of a queue. | One scheduler, one webhook path, no duplicate syncs, nothing extra to run. |
| **Data isolation in one dependency** (`OwnedConnection`), returning 404 for other users' connections. | A route can't forget the ownership check, and IDs don't leak. |
| **Demo account is read-only on the server**, not just hidden buttons. | A visitor can read everything and chat (capped) but can never change data. |

## Architecture

```mermaid
flowchart LR
  U[Browser] -->|HTTPS| CF[CloudFront]
  CF -->|static| S3[(S3: React app)]
  CF -->|/api/*| ALB[ALB<br/>locked to CloudFront]
  ALB --> API[FastAPI on ECS Fargate]
  API --> DB[(RDS Postgres 16)]
  W[Worker on ECS Fargate<br/>scheduled sync] --> DB
  API & W -->|OAuth + REST| PP[PayPal API]
  API -->|tool calls| LLM[LLM: Groq, OpenAI-compatible]
  PP -.->|signed webhooks| API
```

- **Backend:** Python 3.12, FastAPI (async), SQLAlchemy 2.0 + asyncpg, Alembic, Pydantic v2. Layers: `api → services → repositories → models`; PayPal and LLM clients live in `integrations/`.
- **Frontend:** React 19, TypeScript, Vite, Tailwind v4, TanStack Query.
- **Infra:** Terraform (separate stacks for the app, DNS and CI), ECS Fargate, RDS in private subnets, no NAT gateway, secrets in SSM Parameter Store, Route 53 + ACM.
- **CI/CD:** GitHub Actions runs ruff, mypy, pytest (against real Postgres), the frontend build, a Docker build and `terraform validate`. Pushes to `main` deploy through an OIDC role (no long-lived AWS keys): build and push the image, run migrations, roll out the services, publish the frontend, invalidate the CDN and smoke-test.

## Run it locally

Requires Docker and Node 20+.

```bash
cp .env.example .env            # fill in the values (see comments in the file)
docker compose up -d            # API + Postgres
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_demo   # optional: demo data

cd frontend
cp .env.example .env.local      # VITE_GOOGLE_CLIENT_ID, VITE_API_URL
npm ci && npm run dev
```

Tests and checks:

```bash
cd backend
pytest              # needs TEST_DATABASE_URL pointing at a Postgres
ruff check . && mypy app
python scripts/run_evals.py     # scores the assistant against fixed scenarios
```

## Security notes

- PayPal client secrets are encrypted at rest (Fernet) and never returned by the API.
- Passwords are hashed with argon2; login does the same work whether or not the email exists.
- Google ID tokens are verified for signature, expiry, audience and verified email.
- The load balancer only accepts traffic from CloudFront (managed prefix list plus a secret origin header).
- Webhook requests are verified against PayPal before anything is stored.

## Project status

Built as a portfolio project against the **PayPal sandbox**. Not yet implemented: payout/settlement reconciliation, email verification and exports, per-user roles and shared connections.

## Author

Atharv Kulkarni · [GitHub](https://github.com/Atharv0508) · [LinkedIn](https://linkedin.com/in/atharv-kulkarni04)