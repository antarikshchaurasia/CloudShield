# CloudShield Telemetry Monitoring & Simulation Architecture (Member 4)

## 1. Instrumented Microservice (`test-app`, Port 8001)
`test-app/app.py` simulates a production cloud service exposing `/health` and `/metrics` for Prometheus scraping.

### Exported Prometheus Metrics
| Metric | Type | Purpose |
| :--- | :--- | :--- |
| `app_health_status` | Gauge | Service health (`1` healthy, `0` outage) |
| `app_cpu_usage_percent` | Gauge | Simulated CPU utilization |
| `app_memory_usage_percent` | Gauge | Simulated memory utilization |
| `app_request_latency_ms` | Gauge | Request response latency in ms |
| `http_requests_total` | Counter | Request count labeled by `endpoint`, `status` |
| `http_errors_total` | Counter | Total HTTP 500 / simulated error responses |


### Week 1 Telemetry Target Layout
- Monitored service binds on `0.0.0.0:8001` (`TEST_APP_URL=http://localhost:8001`).
- Prometheus scrapes `test-app:8001` and `cloudshield-backend:8000` with rules defined in `monitoring/alert_rules.yml`.


## 2. Failure Simulation Modes (Week 2)
Supported modes via `POST /simulate/failure` (plus shortcuts `/fail/cpu` & `/fail/memory`):
- `healthy`, `unhealthy`, `high_cpu`, `high_memory`, `high_error_rate`, `high_latency`
- Prometheus rules trigger on 5s scrape / 10s sustained evaluation thresholds (`monitoring/alert_rules.yml`).


## 3. Fingerprint-Based Incident Deduplication (Week 3)
`backend/app/services/monitoring_service.py` computes deterministic fingerprints (`<AlertName>:<resource_id>`) inside `_upsert_incident()`. Sustained scrapes or duplicate Alertmanager webhook deliveries update evidence on the active open/acknowledged incident rather than spawning duplicate alerts.


## 4. Empirical Evaluation & Benchmarks (Week 4)
Run Member 4's reproducible telemetry and deduplication evaluation suite:
```bash
python scripts/run_evaluation.py
pytest backend/tests/test_monitoring_dedup.py -v
```
Outputs are written directly to `docs/evaluation-results.md` covering MTTD, 25-burst Deduplication Ratio (96.0% alert suppression), Prometheus exposition parsing, and webhook processing.
