<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="static/logo-wordmark-light.png">
    <img src="static/logo-wordmark.png" alt="searBxng" width="340">
  </picture>
</h1>

<p align="center">
  Self-hosted metasearch and web extraction for humans and AI agents.<br>
  Active core: <a href="blood-core/README.md">Blood 0.0.28</a> · fork of RustXNG · <a href="NOTICE">NOTICE</a>
</p>

<p align="center">
  <a href="blood-core/README.md">Blood core</a> ·
  <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.id.md">Bahasa Indonesia</a> · <a href="docs/README.md">Docs</a>
</p>

## Quick start

```bash
# Docker (builds the Blood core)
docker build -t searbxng .
docker run --rm -p 127.0.0.1:29483:29483 searbxng

# Or build the core directly
export PATH="$HOME/.blood/bin:$PATH"
cd blood-core && blood test && blood build -o searbxng
PORT=29483 ./searbxng &
curl 'http://127.0.0.1:29483/search?q=openai&format=json&count=3'
```

Endpoints: `GET /`, `/healthz`, `/readyz`, `/metrics`; `GET/POST /search`
(SearXNG-compatible JSON, `count` 1–30). Port `29483` (`SEARBXNG_PORT`/`PORT`).

## What the Blood core does

- **Parallel fan-out** — Bing (two pages) and Wikipedia via Blood scoped tasks (`all`).
- **Merged results** — round-robin rank merge with URL de-duplication.
- **Single-flight cache** — `cache.Loading` bounded LRU: 60 s TTL, 300 s
  stale-while-revalidate, 5 s negative retry; cached repeats answer in ~0.3–0.7 ms.
- **Typed and safe** — `@derive(std.Json)` responses; HTML escaped with Blood's `html` package.
- **Observable** — `/metrics` exports Prometheus request/error counters and a latency histogram.
- **Landing page** — built with [`blood-web`](https://github.com/anomalyco/blood-web) in [`landing/`](landing/README.md) (Tier 1, 1.4 KB JS, 0 B WASM).

> **Caveat:** Blood 0.0.28 is pre-alpha and `tls.Unaudited` is unaudited. Bing's
> HTML endpoint can return degraded or region-specific results for automated
> clients; Wikipedia fan-out and caching keep the core usable when one source degrades.

## Benchmark

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="static/benchmark-three-way-dark.svg">
    <img src="static/benchmark-three-way-light.svg" alt="Benchmark: searBxng health 1.5 ms median and 4,427 req/s, search 429.9 ms median; RustXNG 1.2 ms and 5,846 req/s, search 1,157.6 ms; SearXNG 4.5 ms and 1,708 req/s, search 286.8 ms." width="900">
  </picture>
</p>

Same-host localhost run on 2026-12-31: 200 `/healthz` requests across 8 workers
and 10 sequential JSON searches. Raw data:
[`bench/results/three-way-2026-12-31.json`](bench/results/three-way-2026-12-31.json).
Reproduce with [`bench/benchmark_three.py`](bench/benchmark_three.py); regenerate
the chart with [`bench/render_three_way_svg.py`](bench/render_three_way_svg.py).

Indicative only: engines, result counts, and upstream rate limits differ
(searBxng is capped by `count` — default 10, max 30; RustXNG merged ~104 results
and SearXNG ~20).

## Legacy Rust server (reference)

The legacy Rust tree remains for reference and attribution under
AGPL-3.0-or-later; it is not the active server component. It includes the full
Rust server (scrape, crawl, research, MCP, SDKs). See
[docs/README.md](docs/README.md), [docs/AGENT-SETUP.md](docs/AGENT-SETUP.md),
[docs/CONTENT-API.md](docs/CONTENT-API.md), and [deploy/README.md](deploy/README.md).

## License

[AGPL-3.0-or-later](LICENSE). Based on SearXNG's design and engine behavior;
upstream and third-party attribution is in [NOTICE](NOTICE).

[Issues](https://github.com/kodaZD/searBxng/issues) · [Discussions](https://github.com/kodaZD/searBxng/discussions) · [GOVERNANCE.md](GOVERNANCE.md) · [MAINTAINERS.md](MAINTAINERS.md)
