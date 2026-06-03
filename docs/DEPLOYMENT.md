# Production Deployment & SRE Runbook (Y2K Techy Style)

This document outlines the production deployment strategy, container configurations, live cutover timelines, SRE observability metrics, and emergency response guidelines for the **SoloScout Autonomous Market Intelligence Engine**.

---

## 1. Production Infrastructure Design

SoloScout is designed to run in a scale-to-zero serverless container environment to optimize cloud compute costs while maintaining high-availability data collection services:

* **Compute Platform:** Google Cloud Run (Containerized Microservice)
* **Database Platform:** Fully Managed Cloud PostgreSQL Database
* **Caching Platform:** Managed Redis Instance for 24-hour Sliding Window Deduplication
* **Secret Storage:** Google Cloud Secret Manager (API keys and database credentials are auto-injected at container startup)

---

## 2. Go-Live Cutover Timeline (v1.0.0-PROD)

When executing a live production release or rolling update, adhere to this strict step-by-step cutover timeline:

```text
 [ T-Minus 60 Min ] =======> Freeze staging branch & lock container definition image.
                                    |
                                    v
 [ T-Minus 15 Min ] =======> Deploy database migrations to the live PostgreSQL cluster.
                                    |
                                    v
 [  T-Zero Point  ] =======> Route 100% of client traffic to updated Google Cloud Run container.
                                    |
                                    v
 [ T-Plus 30 Min  ] =======> Execute live verification scan and review structured JSON logs.
```

### Backout / Rollback Strategy
If deployment health checks fail or connection drop rates spike:
1. **Traffic Routing Rollback:** Immediately route traffic back to the prior stable container image via the Cloud Run console (takes under 10 seconds).
2. **Schema Compatibility:** All database schema changes must be backward-compatible (e.g. adding nullable columns or new tables) to allow safe app rollbacks without needing database restores.

---

## 3. SRE Observability: The RED Framework Dashboard

We monitor the health of our scanning engine using the **RED** (Rate, Errors, Duration) framework.

### Ingestion & API Health Metrics

| Metric | Target Boundary | Alerting Trigger | Resolution Runbook |
| :--- | :--- | :--- | :--- |
| **Rate** | 30+ raw posts fetched/hr | Ingest rate drops to 0 for a continuous 2-hour window | Runbook 02 (API Throttle) |
| **Errors** | < 1% parsing errors | Parsing or JSON formatting errors exceed 5% in a batch | Runbook 01 (Database Loss) |
| **Duration** | < 15s scan duration | Background pipeline run exceeds 60 seconds | Runbook 02 (API Throttle) |

---

## 4. Emergency Incident Response Runbooks

When automated system alerts fire, SREs must immediately follow these incident logs and remediation steps:

### Runbook 01: PostgreSQL Database Connection Lost
* **Incident Alert:** Engine logs report `CRITICAL_DATABASE_CONN_LOST` or connection timeouts.
* **Diagnostic Steps:**
  1. Ping the database host from a secure developer shell.
  2. Check database engine CPU and memory utilization to ensure the node isn't exhausted.
  3. Verify connection string format and credentials in GCP Secret Manager.
* **Resolution Path:**
  1. Restart database cluster nodes if unresponsive.
  2. If credentials expired, rotate secrets in GCP Secret Manager and restart the Cloud Run container to force re-injection.
  3. Verify data pipeline consistency by running a manual API check: `GET /api/v1/scout/status`.

### Runbook 02: Upstream API Rate Limit Exceeded
* **Incident Alert:** Log records display `UPSTREAM_RATE_EXCEEDED` (HTTP 429 Too Many Requests).
* **Diagnostic Steps:**
  1. Identify which community stream (e.g., Reddit, YouTube) is throwing the rate limit error.
  2. Inspect current traffic frequencies and batch polling depths in the logs.
* **Resolution Path:**
  1. The system's rate throttler will automatically set the dashboard status to `NODE PAUSED` and trigger an exponential cooling-off delay.
  2. If the ban persists, increase the pipeline's rate-limiter delay (in `app/scheduler.py`'s rate-limiter step, increase the default `5.0` seconds wait step to `10.0` or `15.0` seconds).
  3. Deploy the updated config using hotfix container redeployment.
