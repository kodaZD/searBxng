#!/usr/bin/env python3
"""Benchmark RustXNG, SearXNG, and searBxng (Blood core).

The benchmark is intentionally dependency-free (Python standard library only)
so the numbers in README.md can be reproduced from any host that can reach the
three servers.

It measures:
  * GET /healthz latency and throughput (8 concurrent workers, 200 requests)
  * GET /search?q=...&format=json end-to-end latency for a fixed query set

All servers are queried with the same client code, a fresh connection per
request, and a 40 second timeout. Search latency is dominated by upstream
search-engine round trips and varies with network conditions, engine rate
limits, and the number of enabled engines; compare the accompanying
configuration notes in README.md alongside the numbers.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import http.client
import json
import math
import statistics
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_QUERIES = [
    "openai",
    "tokio runtime",
    "python asyncio",
    "rust borrow checker",
    "linux kernel",
    "docker compose",
    "postgresql index",
    "typescript generics",
    "blender tutorial",
    "climate change",
]

DEFAULT_SERVERS = {
    "RustXNG": "http://127.0.0.1:18083",
    "SearXNG": "http://127.0.0.1:18081",
    "searBxng": "http://127.0.0.1:18082",
}


def parse_url(url: str) -> tuple[str, int, str]:
    parsed = urllib.parse.urlsplit(url)
    scheme = parsed.scheme or "http"
    if scheme != "http":
        raise SystemExit(f"only http:// URLs are supported: {url}")
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 80
    base_path = parsed.path.rstrip("/")
    return host, port, base_path


def request(host: str, port: int, path: str, timeout: float) -> tuple[int, bytes, float]:
    started = time.perf_counter()
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Accept": "application/json, text/plain, */*",
                                           "User-Agent": "searBxng-bench/1.0"})
        resp = conn.getresponse()
        body = resp.read()
        status = resp.status
    finally:
        conn.close()
    elapsed = time.perf_counter() - started
    return status, body, elapsed


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * pct
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def summarize(latencies: list[float]) -> dict[str, float]:
    if not latencies:
        return {"n": 0}
    return {
        "n": len(latencies),
        "mean": round(statistics.fmean(latencies), 4),
        "median": round(statistics.median(latencies), 4),
        "p95": round(percentile(latencies, 0.95), 4),
        "min": round(min(latencies), 4),
        "max": round(max(latencies), 4),
    }


def bench_health(base_url: str, total: int, workers: int, timeout: float) -> dict:
    host, port, base_path = parse_url(base_url)
    path = f"{base_path}/healthz"

    def once() -> tuple[bool, float]:
        try:
            status, _, elapsed = request(host, port, path, timeout)
            return status == 200, elapsed
        except Exception:
            return False, float("nan")

    # Warm up TCP/TLS-free connection path.
    for _ in range(3):
        once()

    samples: list[float] = []
    failures = 0
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(once) for _ in range(total)]
        for fut in concurrent.futures.as_completed(futures):
            ok, elapsed = fut.result()
            if ok:
                samples.append(elapsed)
            else:
                failures += 1
    wall = time.perf_counter() - started
    summary = summarize(samples)
    summary["failures"] = failures
    summary["wall_seconds"] = round(wall, 4)
    summary["req_per_sec"] = round(len(samples) / wall, 1) if wall > 0 else 0.0
    summary["median_ms"] = round(summary.get("median", 0) * 1000, 2)
    summary["p95_ms"] = round(summary.get("p95", 0) * 1000, 2)
    return summary


def bench_search(base_url: str, queries: list[str], timeout: float) -> dict:
    host, port, base_path = parse_url(base_url)
    results = []
    latencies: list[float] = []
    successes = 0
    total_results = 0
    for query in queries:
        path = f"{base_path}/search?{urllib.parse.urlencode({'q': query, 'format': 'json'})}"
        record: dict = {"query": query}
        try:
            status, body, elapsed = request(host, port, path, timeout)
            record["status"] = status
            record["seconds"] = round(elapsed, 4)
            if status == 200:
                try:
                    payload = json.loads(body.decode("utf-8"))
                    rows = payload.get("results")
                    count = len(rows) if isinstance(rows, list) else 0
                    record["results"] = count
                    successes += 1
                    total_results += count
                except Exception as exc:
                    record["error"] = f"invalid JSON: {exc}"
            else:
                record["error"] = body[:200].decode("utf-8", "replace")
            latencies.append(elapsed)
        except Exception as exc:
            record["error"] = str(exc)
        results.append(record)
    summary = summarize(latencies)
    summary["successes"] = successes
    summary["queries"] = len(queries)
    summary["avg_results"] = round(total_results / successes, 2) if successes else 0.0
    return {"summary": summary, "queries": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rustxng", default=DEFAULT_SERVERS["RustXNG"])
    parser.add_argument("--searxng", default=DEFAULT_SERVERS["SearXNG"])
    parser.add_argument("--searbxng", default=DEFAULT_SERVERS["searBxng"])
    parser.add_argument("--health-requests", type=int, default=200)
    parser.add_argument("--health-workers", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=40.0)
    parser.add_argument("--output", default="bench/results/three-way-2026-12-30.json")
    parser.add_argument("--skip-health", action="store_true")
    parser.add_argument("--skip-search", action="store_true")
    args = parser.parse_args()

    servers = {
        "RustXNG": args.rustxng,
        "SearXNG": args.searxng,
        "searBxng": args.searbxng,
    }
    report: dict = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "queries": DEFAULT_QUERIES,
        "servers": {},
    }
    for name, url in servers.items():
        print(f"==> {name} ({url})", file=sys.stderr)
        entry: dict = {"url": url}
        if not args.skip_health:
            entry["health"] = bench_health(url, args.health_requests, args.health_workers, 5.0)
            print(f"    health: {entry['health']}", file=sys.stderr)
        if not args.skip_search:
            entry["search"] = bench_search(url, DEFAULT_QUERIES, args.timeout)
            print(f"    search: {entry['search']['summary']}", file=sys.stderr)
        report["servers"][name] = entry

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
