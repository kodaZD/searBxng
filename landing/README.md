# searBxng landing page (Blood `blood-web`)

This package builds the searBxng landing page as a static site with
[`blood-web`](https://github.com/anomalyco/blood-web) (`pkg/web` +
`pkg/web/build`), pinned to commit
`ee5ec14da32089ee03661d3a3d1ed34ccf222d48`.

- `/` is a **Tier 1** page: copy buttons and the light/dark theme toggle use
  `blood-tap` (1,420 B raw, 624 B gzip), with **0 B WebAssembly**.
- `/404.html` is **Tier 0**: plain HTML with no script tag.
- The build emits content-hashed CSS/JS, `sitemap.xml`, `robots.txt`,
  `_headers`, and `build-manifest.json`.

## Build

Requires Blood 0.0.28 (`export PATH="$HOME/.blood/bin:$PATH"`). From this
directory:

```bash
blood pkg fetch
blood run -- dist
```

Serve the output with any static host, for example:

```bash
python3 -m http.server --directory dist 4173
```
