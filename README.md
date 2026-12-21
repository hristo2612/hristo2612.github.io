# Hristo Bogoev

[hristo2612.github.io](https://hristo2612.github.io/) is a zero-JavaScript static site engineered for single-round-trip first paint. Critical CSS and brand SVGs are inlined in `index.html`, fonts are ASCII-subsetted WOFF2 with metric-matched fallbacks (`CLS = 0`), and the Sofia ink illustration ships as responsive monochrome AVIF with WebP fallback.

## Preview and Performance Guard

```bash
python3 -m http.server 8000 --bind 127.0.0.1
uv run --with playwright python3 scripts/check_perf.py http://127.0.0.1:8000/
```

`scripts/check_perf.py` checks request count (`<= 5`), total wire bytes (`<= 55 KB` mobile / `<= 65 KB` desktop), zero layout shift (`CLS <= 0.005`), zero horizontal overflow on 390px and 1440px, and zero em dashes.

## GitHub Pages

GitHub Pages serves `/docs` from the `deploy` branch. Copy `index.html`, `404.html`, `favicon.svg`, and `assets/` from `master` into `docs/` on `deploy` when publishing.
