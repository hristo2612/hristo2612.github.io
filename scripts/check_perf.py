#!/usr/bin/env python3
"""Performance and layout regression guard for hristo2612.github.io."""
import argparse
import pathlib
import sys
from playwright.sync_api import sync_playwright

MAX_REQUESTS_MOBILE = 5
MAX_WIRE_MOBILE = 55_000
MAX_WIRE_DESKTOP = 65_000
MAX_CLS = 0.005


def check_repo_hygiene(repo_root: pathlib.Path) -> list[str]:
    errs = []
    for fn in ("index.html", "404.html", "README.md"):
        p = repo_root / fn
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            if "\u2014" in txt or "\u2013" in txt:
                errs.append(f"{fn} contains an em or en dash")
    return errs


def probe(browser, url: str, viewport: dict, dpr: int, throttle: bool) -> dict:
    ctx = browser.new_context(viewport=viewport, device_scale_factor=dpr)
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
    if throttle:
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False,
            "latency": 150,
            "downloadThroughput": int(1.6 * 1024 * 1024 / 8),
            "uploadThroughput": int(0.75 * 1024 * 1024 / 8),
        })
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})

    page.add_init_script("""
        window.__m = { lcp: 0, cls: 0 };
        new PerformanceObserver((list) => {
            for (const e of list.getEntries()) window.__m.lcp = e.startTime;
        }).observe({ type: 'largest-contentful-paint', buffered: true });
        new PerformanceObserver((list) => {
            for (const e of list.getEntries()) if (!e.hadRecentInput) window.__m.cls += e.value;
        }).observe({ type: 'layout-shift', buffered: true });
    """)

    sizes = {}
    http_ids = set()
    statuses = []
    def on_resp(params):
        u = params["response"]["url"]
        if u.startswith(("http://", "https://")):
            http_ids.add(params["requestId"])
            statuses.append((u, params["response"]["status"]))
    cdp.on("Network.responseReceived", on_resp)
    cdp.on("Network.loadingFinished", lambda p: sizes.__setitem__(p["requestId"], p.get("encodedDataLength", 0)) if p["requestId"] in http_ids else None)

    page.goto(url, wait_until="load", timeout=30000)
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(120)

    res = page.evaluate("""() => {
        const nav = performance.getEntriesByType('navigation')[0];
        const fcp = (performance.getEntriesByType('paint').find(p => p.name === 'first-contentful-paint') || {}).startTime || 0;
        const overflow = document.documentElement.scrollWidth > document.documentElement.clientWidth;
        const imgsOk = [...document.images].every(i => i.complete && i.naturalWidth > 0);
        return {
            fcp: Math.round(fcp),
            lcp: Math.round(window.__m.lcp || fcp),
            load: Math.round(nav.loadEventEnd),
            cls: round4(window.__m.cls),
            overflow,
            imgsOk,
        };
        function round4(n) { return Math.round(n * 10000) / 10000; }
    }""")
    ctx.close()
    res["requests"] = len(statuses)
    res["wire_bytes"] = sum(sizes.values())
    res["bad_status"] = [(u, s) for u, s in statuses if s >= 400]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--repo", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()

    errs = check_repo_hygiene(pathlib.Path(args.repo))
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path="/usr/bin/chromium")
        mob = probe(browser, args.url, {"width": 390, "height": 844}, 2, throttle=True)
        dsk = probe(browser, args.url, {"width": 1440, "height": 900}, 1, throttle=False)
        browser.close()

    print("Mobile 4G (390x844 @2x):", mob)
    print("Desktop   (1440x900 @1x):", dsk)

    for tag, m, max_b in [("mobile", mob, MAX_WIRE_MOBILE), ("desktop", dsk, MAX_WIRE_DESKTOP)]:
        if m["bad_status"]:
            errs.append(f"{tag}: bad HTTP statuses {m['bad_status']}")
        if not m["imgsOk"]:
            errs.append(f"{tag}: broken image detected")
        if m["overflow"]:
            errs.append(f"{tag}: horizontal overflow detected")
        if m["cls"] > MAX_CLS:
            errs.append(f"{tag}: CLS {m['cls']} > {MAX_CLS}")
        if m["wire_bytes"] > max_b:
            errs.append(f"{tag}: wire_bytes {m['wire_bytes']} > {max_b}")
    if mob["requests"] > MAX_REQUESTS_MOBILE:
        errs.append(f"mobile: requests {mob['requests']} > {MAX_REQUESTS_MOBILE}")

    if errs:
        print("FAIL:", errs, file=sys.stderr)
        sys.exit(1)
    print("PASS: all performance, CLS, visual integrity, and hygiene budgets met.")


if __name__ == "__main__":
    main()
