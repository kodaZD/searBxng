<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="static/logo-wordmark-light.png">
    <img src="static/logo-wordmark.png" alt="searBxng" width="340">
  </picture>
</h1>

<p align="center">
  Self-hosted metasearch and web extraction server for humans and AI agents.
  The active core is written in <a href="https://blood-lang.org">Blood</a>;
  searBxng is a fork of RustXNG (see <a href="NOTICE">NOTICE</a> for upstream
  attribution and licence terms).
</p>

<p align="center">
  <a href="blood-core/README.md">Blood core</a> ·
  <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.id.md">Bahasa Indonesia</a> · <a href="docs/README.md">Docs</a>
</p>

## Blood core (active component)

The active core lives in [`blood-core/`](blood-core/README.md) and is written in
[Blood](https://blood-lang.org) 0.0.28. It uses Blood's scoped tasks to fan out
to Bing (two pages) and Wikipedia in parallel, merges results round-robin with
URL de-duplication, coalesces identical queries through a `cache.Loading`
single-flight cache (TTL + stale-while-revalidate + negative-cache backoff),
encodes typed JSON with `@derive(std.Json)`, escapes HTML with Blood's `html`
package, and exports Prometheus metrics. It serves the SearXNG-compatible HTTP
surface used by `hahuy-searchapi`:

- `GET /` — status/search page
- `GET /healthz` — liveness
- `GET /readyz` — readiness JSON
- `GET /metrics` — Prometheus metrics
- `GET /search?q=...&format=json&count=...` — search results as JSON (count 1–30)
- `POST /search` — form-encoded search (`format=json`)

The Dockerfile builds and runs this Blood core (`/usr/local/bin/searbxng`) and
listens on port `29483` (`PORT`/`SEARBXNG_PORT` configurable). The legacy Rust
source tree from the upstream fork remains in this repository for reference and
attribution (AGPL-3.0-or-later); it is not the active server component.

```bash
export PATH="$HOME/.blood/bin:$PATH"
cd blood-core
blood test
blood build -o searbxng
PORT=29483 ./searbxng &
curl 'http://127.0.0.1:29483/search?q=openai&format=json&count=3'
```

> **Caveat:** Blood 0.0.28 is pre-alpha and its TLS/cryptography packages are
> unaudited. The Blood core uses `tls.Unaudited` for HTTPS upstream requests.
> Upstream engine availability (including Bing's anti-bot responses) is outside
> the core's control; parallel fan-out and caching keep it usable when one
> source degrades.

The static landing page is built with Blood's
[`blood-web`](https://github.com/anomalyco/blood-web) framework in
[`landing/`](landing/README.md) (Tier 1 copy buttons, 0 B WebAssembly).


## Three-way benchmark (RustXNG vs SearXNG vs searBxng)

Measured on 2026-12-31 on the same Linux host, using
[`bench/benchmark_three.py`](bench/benchmark_three.py) (Python standard library
only) and the raw results in
[`bench/results/three-way-2026-12-31.json`](bench/results/three-way-2026-12-31.json).
All servers were queried from localhost over HTTP with a fresh connection per
request. `/healthz` ran 200 requests across 8 workers after 3 warm-up requests.
Search ran 10 fixed queries (`openai`, `tokio runtime`, `python asyncio`, …)
sequentially against the JSON API.

| Server | Version / image | Engines | `/healthz` median | `/healthz` p95 | `/healthz` req/s | Search median | Search p95 | Avg results |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **searBxng** (Blood core v0.2) | this repo, `blood-core` | Bing (2 pages) + Wikipedia, parallel | 1.5 ms | 3.5 ms | 4,427 | 429.9 ms | 494.2 ms | 10.0 |
| **RustXNG** | `ghcr.io/rustxng/rustxng:1.9.1` | 34 ready | 1.2 ms | 1.9 ms | 5,846 | 1,157.6 ms | 1,717.2 ms | 104.3 |
| **SearXNG** | `searxng/searxng:latest` (2026.9.25) | defaults + JSON | 4.5 ms | 4.7 ms | 1,708 | 286.8 ms | 596.7 ms | 20.0 |

All runs returned 10/10 HTTP 200 search responses and 0 health failures.
searBxng v0.2 fans out to Bing (two result pages) and Wikipedia in parallel and
caches results with a single-flight `cache.Loading` cache: an identical repeat
query inside the 60 s TTL is served from memory in ~0.7 ms instead of hitting
upstream engines.

**Caveat:** this is an indicative latency test, not an apples-to-apples quality
benchmark. The three servers use different engine sets, result counts, ranking
logic, and upstream rate limits; searBxng returns results capped by the request
`count` (default 10, max 30), while RustXNG merged ~104 and SearXNG ~20. Bing's
public HTML endpoint can also return degraded or region-specific results for
automated clients; Wikipedia fan-out and caching keep the core useful when one
source degrades. Search latency is dominated by upstream search-engine round
trips and external network conditions. Reproduce with:

```bash
python3 bench/benchmark_three.py \
  --searbxng http://127.0.0.1:18082 \
  --rustxng  http://127.0.0.1:18083 \
  --searxng  http://127.0.0.1:18081 \
  --output bench/results/three-way-2026-12-31.json
```

## Legacy Rust server documentation (reference)

### AI Setup Prompt

Paste this prompt into an AI coding assistant to install and configure searBxng automatically:

```text
Set up searBxng (https://github.com/kodaZD/searBxng) for search on this machine following docs/AGENT-SETUP.md:
1. Check if a searBxng server is already running (http://127.0.0.1:29483/healthz and /config) or installed (`searbxng --version`). If not, install via `cargo install searbxng --locked` or a checksum-verified release binary.
2. Run `searbxng setup --json` to validate readiness and generate the exact serve command, optional BYOK API key status (Exa, Perplexity, Tavily, Serper, Firecrawl, DeepSeek, Linkup, etc. are skipped automatically when unset), and MCP config.
3. Configure MCP (`searbxng mcp`) or start the loopback HTTP server (`127.0.0.1:29483`), verify `/readyz` and a sample JSON `/search` request, and report the active endpoint.
```

## Examples

### Search

```bash
curl -sG 'http://127.0.0.1:29483/search' \
  --data-urlencode 'q=tokio runtime' -d format=json -d max_results=3 \
  | jq '.results[:3]'
```

```json
[
  {
    "title": "Tutorial | Tokio — An asynchronous Rust runtime",
    "url": "https://tokio.rs/tokio/tutorial",
    "engines": ["github", "crates.io", "wikipedia"],
    "score": 11.48
  },
  {
    "title": "tokio::task::spawn — API Documentation",
    "url": "https://docs.rs/tokio/latest/tokio/task/fn.spawn.html",
    "engines": ["crates.io", "github"],
    "score": 9.84
  },
  {
    "title": "Asynchronous Programming in Rust",
    "url": "https://rust-lang.github.io/async-book/",
    "engines": ["github", "local_index"],
    "score": 8.41
  }
]
```

<details>
<summary>Python / TypeScript</summary>

#### Python ([`sdk/python`](sdk/python/README.md))

```python
from searbxng import SearBxngClient

with SearBxngClient("http://127.0.0.1:29483") as client:
    res = client.search("tokio runtime", language="en", max_results=5)
    for item in res.results:
        print(item.title, item.url)
```

#### TypeScript ([`sdk/typescript`](sdk/typescript/README.md))

```ts
import { SearBxngClient } from "searbxng";

const client = new SearBxngClient({ baseUrl: "http://127.0.0.1:29483" });
const res = await client.search("tokio runtime", { language: "en" });
console.log(res.results.map((r) => [r.title, r.url]));
```

</details>

<details>
<summary><b>Scrape example</b> (<code>GET /scrape</code>)</summary>

```bash
curl -sG 'http://127.0.0.1:29483/scrape' \
  --data-urlencode 'url=https://tokio.rs/tokio/tutorial' \
  -d formats=markdown,links -d include_fingerprint=1
```

```json
{
  "url": "https://tokio.rs/tokio/tutorial",
  "status": "ok",
  "elapsed_ms": 50,
  "title": "Tutorial | Tokio",
  "markdown": "# Tokio tutorial\n\nTokio is an asynchronous runtime for Rust.",
  "links": ["https://tokio.rs/tokio/tutorial/spawning"],
  "fingerprint": "18e03168ad0a065b"
}
```

```python
page = client.scrape("https://tokio.rs/tokio/tutorial", formats=["markdown", "links"])
print(page.markdown)
```

```ts
const page = await client.scrape("https://tokio.rs/tokio/tutorial", {
  formats: ["markdown", "links"],
});
console.log(page.markdown);
```

</details>

<details>
<summary><b>Research example</b> (<code>GET /research</code>, SSE / NDJSON stream)</summary>

```bash
curl -sN -G 'http://127.0.0.1:29483/research' \
  --data-urlencode 'q=tantivy bm25 scoring' -d depth=2 -d stream=true
```

```text
event: stage
data: {"type":"stage","stage":1,"name":"plan","state":"completed"}

event: query
data: {"type":"query","stage":1,"query":"tantivy bm25 scoring"}

event: source
data: {"type":"source","stage":1,"url":"https://docs.rs/tantivy/latest/tantivy/","title":"tantivy — Rust","fetched":true}

event: evidence
data: {"type":"evidence","sources":8,"independent_sources":6,"quotes":12,"conflicts":0}

event: done
data: {"type":"done","report":{"sources":[...],"elapsed_ms":8412}}
```

</details>

The JSON and SSE outputs above are shortened examples.

## MCP

Stdio configuration:

```json
{
  "mcpServers": {
    "searbxng": {
      "command": "searbxng",
      "args": ["mcp"]
    }
  }
}
```

Four read-only tools are exposed:

| Tool | Behavior |
| --- | --- |
| `search` | Up to 10 ranked results (default 5), snippets capped at 500 characters. `explain: true` adds score breakdowns. |
| `read_page` | Text from a URL returned by `search` in the same session (default 4,000 chars, max 20,000). Optional `query` selects up to 3 passages. |
| `scrape_page` | Markdown, metadata, links, records, and fingerprint for a URL returned by `search`. |
| `research` | Multi-query search and page reading with deduplication; `depth >= 2` includes evidence entries. |

The MCP `initialize` instructions start with the active profile and the search sources that can actually answer, for example `Profile: clean. External engines: not used (local-only); local indexes: none.`

<details>
<summary>HTTP transport, token budgets, and safety limits</summary>

To enable Streamable HTTP on `http://127.0.0.1:29483/mcp`:

```toml
[mcp]
http = true
auth_token = "change-me"
```

When exposing `/mcp` beyond loopback, set `mcp.auth_token` (`Authorization: Bearer <token>`) or put it behind an authenticating proxy, and restrict accepted `Host` headers with `mcp.allowed_hosts`.

`search`, `read_page`, and `scrape_page` accept `max_payload_chars` and `max_payload_bytes`. Supplying both `tokenizer` (`cl100k_base` or `o200k_base`) and `max_payload_tokens` enforces an exact budget on serialized `structuredContent` (JSON-RPC framing is excluded). `research` uses `max_tokens` and rejects `max_payload_*`. See [docs/AGENT-OUTPUT.md](docs/AGENT-OUTPUT.md).

Fetches validate the destination and every redirect against non-public IP ranges and follow `robots.txt` (RFC 9309). MCP only reads URLs returned by `search` in the same session. Returned page text is untrusted external data.

</details>

## Install

- **Binary:** Download from [Releases](https://github.com/kodaZD/searBxng/releases) (Linux, macOS, Windows) and verify the `.sha256` sidecar before running.
- **Cargo** (Rust 1.89+ and a C toolchain): `cargo install searbxng --locked`. Add `--features db-engines` for PostgreSQL, MySQL, MariaDB, SQLite, MongoDB, and Valkey ([docs/LIGHTWEIGHT.md](docs/LIGHTWEIGHT.md)).
- **Docker** (Linux AMD64 / ARM64, [GHCR](https://github.com/orgs/kodaZD/packages/container/package/searbxng)):

  <!-- x-release-please-start-version -->
  Use `latest` for stable releases, or pin a version tag such as `ghcr.io/kodaZD/searbxng:1.9.1`:
  <!-- x-release-please-end -->

  ```bash
  docker run --rm -p 127.0.0.1:29483:29483 \
    ghcr.io/kodaZD/searbxng:latest \
    --bind 0.0.0.0 --port 29483
  ```

Verify:

```bash
curl --fail http://127.0.0.1:29483/healthz
curl --fail --get 'http://127.0.0.1:29483/search' \
  --data-urlencode 'q=tokio runtime documentation' -d format=json -d max_results=5
```

`/healthz` checks process liveness only; run `/search` to verify that results are returned.

## Search Sources

`searbxng` runs the unified provider set out of the box—no `--profile` flag is required:

- **Default (`searbxng`)**: Shipped web engines, specialist developer/academic/reference APIs, built-in documentation catalog & identifier resolver, optional BYOK search APIs (Exa, Perplexity, Tavily, Serper, Firecrawl, DeepSeek, Linkup, Kagi, Context.dev, TinySearch — skipped automatically until keys are set), and local Tantivy indexes when present.
- **Compatibility**: Legacy `--profile full` and `--profile standard` flags remain accepted as aliases to the unified default. `--profile clean` remains supported for local-index-only operation (no external search requests; see [docs/CLEAN-PROFILE.md](docs/CLEAN-PROFILE.md)). See [docs/PROVIDERS.md](docs/PROVIDERS.md) for provider details.

### Search profile in the web UI

Open **Preferences → Search profile** to raise or lower any of six topics. For example, prefer software and research, lower news, and give an extra boost to items labeled MIT. Only an exact reported item license matches. Unknown licenses stay neutral. The profile can move a result by up to two positions within the first twelve. API responses and searches pinned to one engine keep their original order.

**Learn from recent result topics** is off by default. When enabled, the browser sends a 30-day cookie with six weights derived from the first five results before reordering. Older searches gradually lose influence. The cookie contains no queries, URLs or clicks. Select **Clear learned weights on save** or turn learning off and save to erase it.

## HTTP API

| Endpoint | Description |
| --- | --- |
| `GET /search` | Merged results as JSON, CSV, RSS, or HTML |
| `GET` / `POST /scrape` | Single page or batch as Markdown, links, records, and metadata |
| `GET /crawl` | Bounded breadth-first crawl obeying `robots.txt` and crawl delay |
| `GET /map` | URL listing from sitemaps and seed links |
| `GET /extract` | JSON-LD, definition-list, and table records |
| `GET` / `POST /research` | Multi-stage research with evidence (SSE or NDJSON) |
| `POST /mcp` | MCP Streamable HTTP transport (`mcp.http = true`) |
| `GET /healthz`, `/readyz` | Liveness and readiness (`503` when no source is configured) |
| `GET /stats`, `/metrics` | Runtime metrics |

Client SDKs: [Rust (`SearBxngClient`)](src/client.rs) · [Python](sdk/python/README.md) · [TypeScript](sdk/typescript/README.md) · [Agent examples](examples/agent/README.md)

<details>
<summary>Query parameters, configuration, and operations</summary>

### Key `/search` parameters

- `max_results` (1–200): limits returned results (omitting returns all collected results).
- `language`, `accept_language`, `time_range`: locale and freshness hints (provider-dependent).
- `engines`, `include_domains`, `exclude_domains`: source and host filters. `strict_engines=1` returns an error for unknown engine names instead of SearXNG-compatible fallback.
- `explain=1`: adds `score_breakdown` and `query_understanding` to JSON responses.
- `include_raw_content=1`: fetches page text alongside results with `raw_content_status` and optional `raw_content_error` (body cap `raw_content_max_bytes`: default 4 MiB, max 32 MiB). PDF extraction requires Poppler (`pdftotext`), scanned PDFs require separate OCR, and JS-rendered pages require the optional [Firefox renderer](tools/page-renderer/README.md).

Host diversity (`search.max_results_per_domain`) and full schemas are in [docs/CONTENT-API.md](docs/CONTENT-API.md), [docs/RANKING-QUALITY.md](docs/RANKING-QUALITY.md), and [docs/openapi.yaml](docs/openapi.yaml).

### Configuration and pre-flight

Default settings are embedded in the binary. Put only overrides in your TOML file:

```toml
[server]
idle_timeout = 600
```

```bash
searbxng --config my-settings.toml
```

- `searbxng --check-config`: validates settings and builds engines without opening a socket.
- `searbxng --check-engines`: probes each enabled engine once (`--json`, `--query`, `--timeout`). A blocked status indicates upstream blocking.
- `--check-update` / `--update`: check and update standalone binary installs.
- Stops on `SIGTERM` and Ctrl-C after in-flight requests complete.

</details>

## Benchmarks

Recorded from one maintainer environment (reference-page retrieval, not answer accuracy):

| Profile | Dataset | Score | Notes |
| --- | --- | --- | --- |
| `standard` | Docs 100 ([Nov 5 run](docs/ISSUE-RESOLUTION-2026-11-05.md)) | 67–69 / 100 Hit@5 | 84/100 before provider-permission changes |
| `clean` | SealQA 254 ([recorded run](docs/CLEAN-PROFILE.md)) | 85 / 254 Hit@10 (42.7 ms median) | Local indexes only |

The datasets differ and cannot be ranked against each other or compared directly with single-index APIs such as Exa or Tavily. Reproduction steps are in [docs/BENCHMARK.md](docs/BENCHMARK.md).

Note: the Docs 100 gold pages overlap with the official documentation sites covered by the built-in doc catalog (and, when a local index is built, with its crawl seeds), which favors searBxng's own sources. See the caveat in [the comparison record](docs/COMPARISON-2026-11-04.md).

### MCP compact payload vs raw HTTP JSON

Median across 100 frozen queries with all 1,000 source URLs retained (excludes JSON-RPC framing; see [summary.json](bench/results/issue-resolution-2026-11-05/summary.json)):

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="static/mcp-payload-dark.png">
    <img src="static/mcp-payload-light.png" alt="Bar chart comparing MCP compact payload (6,433 B, 1,542 cl100k_base tokens) against raw HTTP JSON (9,978 B, 2,429 tokens)." width="720">
  </picture>
</p>

## Documentation

| Setup | Reference | Indexes and providers | Operations and project |
| --- | --- | --- | --- |
| [Docs index](docs/README.md) | [CLI](docs/CLI.md) | [Local index](docs/LOCAL-INDEX.md) | [Architecture](docs/ARCHITECTURE.md) |
| [Agent setup](docs/AGENT-SETUP.md) | [Content API](docs/CONTENT-API.md) | [Wikipedia index](docs/WIKIPEDIA-INDEX.md) | [Operations](docs/OPERATIONS.md) |
| [Agent output](docs/AGENT-OUTPUT.md) | [OpenAPI spec](docs/openapi.yaml) | [Provider terms](docs/PROVIDERS.md) | [Stability](docs/STABILITY.md) · [Migration](docs/MIGRATION.md) |
| [Deploy kit](deploy/README.md) | [SearXNG compat](docs/COMPATIBILITY.md) | [Benchmarks](docs/BENCHMARK.md) | [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) |

## License

[AGPL-3.0-or-later](LICENSE). Based on SearXNG's design and engine behavior; upstream and third-party attribution is in [NOTICE](NOTICE). This license does not grant permission to collect or redistribute data from external search providers.

[Issues](https://github.com/kodaZD/searBxng/issues) · [Discussions](https://github.com/kodaZD/searBxng/discussions) · [GOVERNANCE.md](GOVERNANCE.md) · [MAINTAINERS.md](MAINTAINERS.md)
