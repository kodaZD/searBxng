#!/usr/bin/env python3
"""Render the three-way benchmark JSON as light/dark SVG charts for README.md."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

THEMES = {
    "light": {
        "canvas": "#f7f6f1",
        "panel": "#ffffff",
        "border": "#d8d4c8",
        "ink": "#142930",
        "muted": "#52646b",
        "grid": "#e7e3d8",
        "bars": {"searBxng": "#2f6b7e", "RustXNG": "#c05f3d", "SearXNG": "#6b7f87"},
    },
    "dark": {
        "canvas": "#0d1417",
        "panel": "#131e22",
        "border": "#274047",
        "ink": "#eef3f2",
        "muted": "#9db2b8",
        "grid": "#1d3138",
        "bars": {"searBxng": "#6fb3c8", "RustXNG": "#dd7a55", "SearXNG": "#8aa2ab"},
    },
}

ORDER = ["searBxng", "RustXNG", "SearXNG"]
LABELS = {
    "searBxng": "searBxng",
    "RustXNG": "RustXNG",
    "SearXNG": "SearXNG",
}
W, H = 1220, 780
M = 32
GAP = 24
PANEL_W = (W - 2 * M - GAP) // 2
PANEL_H = 300


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def text(x: float, y: float, value: str, size: int, fill: str, weight: int = 400, anchor: str = "start") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def panel(title: str, subtitle: str, x: int, y: int, theme: dict, rows: list[tuple[str, float, str]]) -> list[str]:
    out = [
        f'<rect x="{x}" y="{y}" width="{PANEL_W}" height="{PANEL_H}" rx="16" fill="{theme["panel"]}" stroke="{theme["border"]}"/>',
        text(x + 22, y + 34, title, 18, theme["ink"], 700),
        text(x + 22, y + 56, subtitle, 12, theme["muted"]),
    ]
    max_value = max(v for _, v, _ in rows) or 1.0
    left = x + 22
    bar_w = PANEL_W - 44
    base_y = y + 86
    step = 68
    for i, (name, value, detail) in enumerate(rows):
        cy = base_y + i * step
        out.append(text(left, cy, LABELS.get(name, name), 13, theme["ink"], 600))
        out.append(text(x + PANEL_W - 22, cy, detail, 13, theme["ink"], 600, "end"))
        out.append(f'<rect x="{left}" y="{cy + 9}" width="{bar_w:.1f}" height="18" rx="5" fill="{theme["grid"]}"/>')
        width = max(4.0, bar_w * (value / max_value))
        out.append(f'<rect x="{left}" y="{cy + 9}" width="{width:.1f}" height="18" rx="5" fill="{theme["bars"][name]}"/>')
    return out


def render(data: dict, theme_name: str) -> str:
    theme = THEMES[theme_name]
    servers = data["servers"]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        'aria-label="Three-way benchmark comparing searBxng, RustXNG, and SearXNG">',
        f'<rect width="{W}" height="{H}" rx="20" fill="{theme["canvas"]}"/>',
        text(M, 46, "Three-way benchmark: searBxng vs RustXNG vs SearXNG", 24, theme["ink"], 700),
        text(M, 72, "Same host, localhost HTTP · measured 2026-12-31 · lower is better for latency, higher is better for throughput", 13, theme["muted"]),
    ]

    def val(name: str, section: str, key: str) -> float:
        node = servers[name][section]
        if section == "search":
            node = node["summary"]
        return float(node[key])

    def health_rows() -> list[tuple[str, float, str]]:
        return [
            (
                n,
                val(n, "health", "median_ms"),
                f'{val(n, "health", "median_ms"):,.1f} ms (p95 {val(n, "health", "p95_ms"):,.1f} ms)',
            )
            for n in ORDER
        ]

    def through_rows() -> list[tuple[str, float, str]]:
        return [
            (n, val(n, "health", "req_per_sec"), f'{val(n, "health", "req_per_sec"):,.0f} req/s')
            for n in ORDER
        ]

    def search_rows() -> list[tuple[str, float, str]]:
        return [
            (
                n,
                val(n, "search", "median") * 1000.0,
                f'{val(n, "search", "median") * 1000.0:,.1f} ms (p95 {val(n, "search", "p95") * 1000.0:,.1f} ms)',
            )
            for n in ORDER
        ]

    def results_rows() -> list[tuple[str, float, str]]:
        return [
            (n, val(n, "search", "avg_results"), f'{val(n, "search", "avg_results"):.1f} results/query')
            for n in ORDER
        ]

    p1x, p2x = M, M + PANEL_W + GAP
    p1y, p2y = 96, 96 + PANEL_H + GAP
    out += panel("Health latency", "GET /healthz · median, with p95 in label", p1x, p1y, theme, health_rows())
    out += panel("Health throughput", "GET /healthz · 200 requests, 8 workers", p2x, p1y, theme, through_rows())
    out += panel("Search latency", "GET /search?format=json · 10 sequential queries", p1x, p2y, theme, search_rows())
    out += panel("Average results per search", "capped by searBxng count (default 10); engines differ", p2x, p2y, theme, results_rows())

    # Cache hit callout
    callout_y = 722
    out.append(
        f'<rect x="{M}" y="{callout_y}" width="{PANEL_W}" height="36" rx="8" fill="{theme["panel"]}" stroke="{theme["border"]}"/>'
    )
    out.append(text(M + 16, callout_y + 23, "searBxng cached repeat query (60 s TTL): ~0.3–0.7 ms", 13, theme["bars"]["searBxng"], 700))
    out.append(
        text(W - M, callout_y + 23, "Raw data: bench/results/three-way-2026-12-31.json", 12, theme["muted"], 400, "end")
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="benchmark JSON produced by bench/benchmark_three.py")
    parser.add_argument("--out-dir", default="static", help="output directory (default: static)")
    parser.add_argument("--prefix", default="benchmark-three-way", help="output filename prefix")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        path = out_dir / f"{args.prefix}-{theme}.svg"
        path.write_text(render(data, theme), encoding="utf-8")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
