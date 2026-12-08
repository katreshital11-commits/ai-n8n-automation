# Cloudflare Durable Object — Concurrency & Idempotency Demo

An isolated Cloudflare Worker that uses a SQLite-backed Durable Object to demonstrate atomic reservation, duplicate suppression, retry after release, and reservation-token fencing.

This is a technical reliability demonstration. It is **not** the contact form backend for the OmniEngine website and is not presented as a production client deployment.

## Deployment

- Worker: `omniengine-contactguard-test`
- Live health endpoint: https://omniengine-contactguard-test.omni-engine-ai.workers.dev/health
- Durable Object binding: `TEST_GUARD`
- Durable Object class: `TestGuard`
- Storage: Cloudflare SQLite-backed Durable Object storage

The Worker is isolated from the website Worker and its `CONTACT_GUARD` namespace. It has no Resend/email integration and does not use website secrets.

## Architecture

```text
Test client
   |
   | HTTPS + Bearer TEST_TOKEN
   v
Cloudflare Worker
   |
   | TEST_GUARD binding
   v
SQLite-backed Durable Object (TestGuard)
   |
   +-- atomic reservation
   +-- completion / duplicate protection
   +-- release / retry
   +-- reservation-token fencing
```

State transitions are performed inside `ctx.storage.transaction(...)`. For SQLite-backed Durable Objects, storage operations are made through `ctx.storage` within the transaction callback.

## Verified live test results

The deployed isolated Worker was tested using `npm run test:live`.

| Scenario | Observed result |
|---|---|
| 100 concurrent requests with the same key | 1 accepted; 99 HTTP 409 duplicate conflicts |
| Reserve after completion | Duplicate rejected |
| Retry after release | Accepted |
| Complete using stale reservation token | Rejected |
| Complete using current reservation token | Accepted |
| Call protected endpoint without bearer token | HTTP 401 rejected |

**All five live test scenarios passed.** The concurrency test observed exactly one accepted reservation among 100 simultaneous same-key requests.

The local unit test suite was also run after aligning its storage mock with the SQLite Durable Object transaction API: **3 tests passed, 0 failed**.

## Test coverage

- Atomic same-key reservation under concurrent requests.
- Duplicate protection after completion.
- Explicit release followed by a successful retry.
- Fencing of stale reservation tokens.
- Bearer-token protection for test endpoints.
- Request method, content type, JSON body, body-size, and key validation.

## Run locally

Requirements: Node.js and npm.

```powershell
npm install
npm run test:unit
```

To deploy an isolated instance, authenticate Wrangler and deploy:

```powershell
npx wrangler login
npx wrangler deploy
```

Generate a random test-only token and store it as a Worker secret. Keep the token private:

```powershell
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$bytes = New-Object byte[] 32
$rng.GetBytes($bytes)
$rng.Dispose()
$env:TEST_TOKEN = [Convert]::ToBase64String($bytes)
$env:TEST_TOKEN | npx wrangler secret put TEST_TOKEN
```

Set `TEST_BASE_URL` to the exact HTTPS `workers.dev` URL printed by Wrangler, then run:

```powershell
$env:TEST_BASE_URL = "https://YOUR-WORKER.YOUR-SUBDOMAIN.workers.dev"
npm run test:live
```

Do not publish the test token or any Cloudflare credentials.

## Security and isolation

- Test endpoints require the `TEST_TOKEN` bearer secret.
- `/health` is public and returns only a basic service status.
- No API keys, `.env` files, or real customer data are required.
- All test state is stored in this demo's separate `TestGuard` namespace.
- Do not reuse this test Worker as an application backend.
- Do not run `wrangler delete` or change the production website Worker as part of this demo.

## Limitations

- Actual Worker process crash/restart recovery was not tested.
- Independent worker-process failure and restart behaviour was not tested.
- Production website/contact-form integration was not tested.
- Production-scale load, soak, and regional failover testing were not performed.
- The tests demonstrate the isolated Cloudflare SQLite Durable Object only; they do not establish production readiness.

## Repository contents

- `src/worker.js` — Worker routes, validation, and Durable Object implementation.
- `wrangler.toml` — isolated Worker and Durable Object configuration.
- `scripts/live-test.mjs` — live HTTP test harness.
- `tests/guard.unit.test.mjs` — local unit tests.
- `package.json` — npm scripts and Wrangler development dependency.
- `.gitignore` — excludes local dependencies, Wrangler state, environment files, and backups.
