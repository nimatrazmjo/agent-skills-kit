---
name: observability
description: Observability best practices — OpenTelemetry instrumentation (traces, metrics, logs) and Collector, semantic conventions, structured logging with trace correlation, Prometheus metrics and naming, RED/USE methods, SLOs with burn-rate alerting, Grafana dashboards, cardinality control. Use when adding instrumentation, metrics, logging, tracing, dashboards, or alerts to services or infrastructure.
---

# Observability

## Existing code first
Reuse the current logger and metrics stack; no parallel system. Do not rename metrics or labels without updating dashboards and alerts. No manual spans duplicating auto-instrumentation.

## Instrumentation (apps)
- **OpenTelemetry** SDK + auto-instrumentation for the language/framework (Node: `@opentelemetry/sdk-node` + auto-instrumentations; Python: `opentelemetry-distro` / `opentelemetry-instrument`; NestJS/FastAPI/Django via their instrumentation packages).
- **Load order**: the SDK starts before app imports. Node: `node --import ./instrumentation.mjs` (CommonJS: `--require`); ESM also needs `--experimental-loader=@opentelemetry/instrumentation/hook.mjs`.
- Python pre-fork (Gunicorn, Uvicorn `--workers`): initialize per worker, after fork (`post_fork`); auto-instrumentation with several workers can break metrics.
- uv projects: `uv run opentelemetry-bootstrap -a requirements | uv add --requirement -` (not `-a install`: `uv sync` removes those).
- Export OTLP to an **OpenTelemetry Collector** (agent/gateway), not directly to a vendor; vendor choice stays in Collector config.
- Configure with standard env vars: `OTEL_SERVICE_NAME`, `OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=prod,service.version=1.2.3`, `OTEL_EXPORTER_OTLP_ENDPOINT`.
- Follow OTel **semantic conventions** for attribute names (`http.request.method`, `http.response.status_code`, `db.system.name`...). Python instrumentations still emit legacy names (`http.method`, `db.system`) unless `OTEL_SEMCONV_STABILITY_OPT_IN=http,database`: check what is emitted before writing queries (changing it on a live service breaks existing dashboards).
- Collector baseline: `memory_limiter` first, `batch` (or exporter batching), redaction of secrets/PII, health check, its own metrics scraped.
- Sampling: set it on purpose. Head (parent-based ratio) in SDKs; tail sampling in a Collector gateway to keep errors and slow traces.
- Propagate W3C `traceparent` across HTTP/messaging; FE (browser) can start traces too.
- Exposure: OTLP receivers on private interfaces with TLS/auth. Browser telemetry goes through a rate-limited, CORS-restricted gateway. At a public edge, do not trust inbound `traceparent`/`baggage`.

## Logs
- Structured JSON, one event per line, fields: `timestamp`, `level`, `message`, `service`, `trace_id`, `span_id`, request id. No secrets/PII.
- Levels: ERROR (needs action), WARN (unexpected, handled), INFO (business events), DEBUG (off in prod).
- Retention set per environment.

## Metrics
- Services: **RED** — Rate, Errors, Duration (histograms, not averages). Resources: **USE** — Utilization, Saturation, Errors.
- Prometheus naming: `snake_case`, base units + suffix (`http_server_request_duration_seconds`, `_bytes`, `_total` for counters).
- **Cardinality**: no user ids, emails, raw URLs, or request ids as labels; use route templates (`/orders/{id}`).
- Kubernetes: kube-state-metrics + node-exporter (or cloud equivalent); scrape via ServiceMonitor/PodMonitor if Prometheus Operator is used.

## SLOs and alerting
- Define SLIs from user-facing signals (availability = good/valid requests, latency = % under threshold) and SLO targets (e.g. 99.9% / 30d).
- Alert on **error-budget burn rate** (multi-window), not on CPU or single errors. Starting point (30d window, from the Google SRE workbook):

| Burn rate | Long / short window | Action |
|---|---|---|
| 14.4x | 1h / 5m | page |
| 6x | 6h / 30m | page |
| 1x | 3d / 6h | ticket |

Both windows must exceed `burn rate x (1 - SLO)`; cover with `promtool test rules`:
```promql
job:slo_errors:ratio_rate1h > (14.4 * 0.001) and job:slo_errors:ratio_rate5m > (14.4 * 0.001)
```

- Every page-level alert: actionable, has runbook link, owner, severity. Non-urgent -> ticket, not page.

## Dashboards
- One overview per service: RED + SLO + saturation + deploy markers. Dashboards as code (Grafana JSON/Terraform/Jsonnet) in Git.

## Verify (paste the output)
- Send one request; with a console exporter or Collector `debug` exporter confirm the span, the metric (and its name) and a log with the same `trace_id` arrive.
- `otelcol validate --config=<file>`; `promtool check rules <file>`; `promtool test rules <tests>`.

## Do not
High-cardinality labels · unstructured logs in prod · logging secrets/PII · alerting on causes instead of symptoms · averages for latency · vendor SDK lock-in when OTel works · alerts without runbooks.
