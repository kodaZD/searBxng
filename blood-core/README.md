# searBxng Blood core

`blood-core/` is the Blood (`0.0.28`) implementation of searBxng's core HTTP
service. It replaces the former Rust core binary as the Docker entrypoint
and speaks the subset of the SearXNG-compatible API that `hahuy-searchapi`
consumes:

- `GET /` — status/search page (200 while serving)
- `GET /healthz` — liveness probe (`OK`)
- `GET /readyz` — readiness JSON (`engines: ["bing", "wikipedia"]`)
- `GET /metrics` — Prometheus text exposition (`searxng_search_requests_total`,
  `searxng_search_errors_total`, `searxng_search_duration_seconds`)
- `GET /search?q=...&format=json[&count=N][&language=...][&time_range=...]` — JSON results with SearXNG-compatible fields (count 1–30)
- `POST /search` — form-encoded `format=json` search

The core fans out in parallel with Blood scoped tasks (`all`) to Bing (two
result pages) and Wikipedia's `list=search` JSON API, merges results round-robin
by rank with URL de-duplication, and serves them through a `cache.Loading`
single-flight cache (bounded LRU, 60 s fresh TTL, 300 s stale-while-revalidate
window, 5 s negative-cache retry window). JSON responses are encoded from
`@derive(std.Json)` structs, HTML output escapes every field with `html`, and
the request/latency counters come from the pure-Blood `metrics` package. It
listens on `SEARBXNG_PORT` (or `PORT`; legacy `SEARXNG_PORT` is also accepted;
default `29483`) on all interfaces.

## Build and test

```bash
export PATH="$HOME/.blood/bin:$PATH"
cd blood-core
blood pkg lock
blood test
blood build -o searbxng
PORT=8080 ./searbxng
curl 'http://127.0.0.1:8080/search?q=openai&format=json&count=3'
```

## Landing page

`landing/` builds the static landing page with the Blood `blood-web` framework
(`pkg/web` + `pkg/web/build`). See [`landing/README.md`](../landing/README.md).

## Caveat

Blood 0.0.28 is pre-alpha and its TLS/crypto packages are explicitly unaudited.
This core uses `tls.Unaudited` for HTTPS upstream requests; do not treat it as
production-grade transport security.
