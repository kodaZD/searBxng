# searBxng Blood core

`blood-core/` is the Blood (`0.0.28`) implementation of searBxng's core HTTP
service. It replaces the former Rust core binary as the Docker entrypoint
and speaks the subset of the SearXNG-compatible API that `hahuy-searchapi`
consumes:

- `GET /` — status/search page (200 while serving)
- `GET /healthz` — liveness probe (`OK`)
- `GET /readyz` — readiness JSON
- `GET /search?q=...&format=json[&count=N][&language=...][&time_range=...]` — JSON results with SearXNG-compatible fields
- `POST /search` — form-encoded `format=json` search

The core performs the lookup itself against Bing's HTML endpoint, extracts the
result blocks, and returns the standard result fields (`title`, `url`, `content`,
`engine`, `engines`, `publishedDate`, etc.). It listens on `SEARBXNG_PORT` (or `PORT`; legacy `SEARXNG_PORT` is also accepted;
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

## Caveat

Blood 0.0.28 is pre-alpha and its TLS/crypto packages are explicitly unaudited.
This core uses `tls.Unaudited` for HTTPS upstream requests; do not treat it as
production-grade transport security.
