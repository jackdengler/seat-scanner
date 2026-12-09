"""Throwaway: which fetch strategy gets a seat map past AMC's Cloudflare
from a GitHub runner? Usage: experiment_fetch.py STRATEGY SHOWTIME_ID..."""

import sys
import time
import urllib.parse

import amc


def report(name, sid, fn):
    t0 = time.time()
    try:
        html = fn(sid)
        sm = amc.parse_seatmap(html, sid)
        avail = sum(s["available"] for s in sm["seats"])
        print(f"RESULT {name} {sid}: OK {avail}/{len(sm['seats'])} seats "
              f"avail ({time.time() - t0:.1f}s) movie={sm['movie']!r}")
        return True
    except Exception as e:  # noqa: BLE001
        body = getattr(e, "body", "") or ""
        snippet = " ".join(body[:300].split())
        print(f"RESULT {name} {sid}: FAIL {type(e).__name__}: {e} "
              f"({time.time() - t0:.1f}s) body={snippet!r}")
        return False


def hop_loop(get, url):
    """amc.fetch_page's Queue-It redirect dance over an arbitrary transport."""
    for hop in range(1, amc.MAX_HOPS + 1):
        status, body, final = get(url)
        print(f"  hop {hop}: HTTP {status} {len(body)}B {final[:100]}")
        if status >= 400:
            raise amc.FetchBlocked(f"http-{status}:{amc.diagnose(body)}", body)
        if "__next_f" in body:
            return body
        target = None
        for pattern, decode in ((amc.COOKIE_TEST_RE, True),
                                (amc.META_REFRESH_RE, False),
                                (amc.WINDOW_LOC_RE, False)):
            m = pattern.search(body)
            if m:
                target = urllib.parse.unquote(m.group(1)) if decode else m.group(1)
                break
        if target is None:
            raise amc.FetchBlocked(amc.diagnose(body), body)
        url = urllib.parse.urljoin(final, target)
    raise amc.FetchBlocked("redirect-loop")


def seats_url(sid):
    return f"https://www.amctheatres.com/showtimes/{sid}/seats"


def strat_urllib(sid):
    return amc.fetch_html(sid, log=lambda m: print("  " + m))


def make_cffi(target, warm):
    def run(sid):
        from curl_cffi import requests as creq
        s = creq.Session(impersonate=target)
        if warm:
            r = s.get("https://www.amctheatres.com/", timeout=60)
            print(f"  warm-up: HTTP {r.status_code} {len(r.text)}B "
                  f"cookies={sorted(s.cookies.keys())}")

        def get(url):
            r = s.get(url, timeout=60, allow_redirects=True)
            return r.status_code, r.text, str(r.url)
        return hop_loop(get, seats_url(sid))
    return run


def make_browser(channel, headless):
    def run(sid):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            kw = {"headless": headless}
            if channel:
                kw["channel"] = channel
            b = p.chromium.launch(**kw)
            page = b.new_page()
            resp = page.goto(seats_url(sid), wait_until="domcontentloaded",
                             timeout=60000)
            print(f"  goto: HTTP {resp.status if resp else '?'} {page.url[:100]}")
            html = ""
            for _ in range(45):
                html = page.content()
                if "seatingLayout" in html:
                    break
                page.wait_for_timeout(1000)
            cookies = sorted(c["name"] for c in page.context.cookies())
            print(f"  final: {page.url[:100]} {len(html)}B cookies={cookies}")
            b.close()
            if "seatingLayout" not in html:
                raise amc.FetchBlocked(amc.diagnose(html), html)
            return html
    return run


STRATEGIES = {
    "urllib": strat_urllib,
    "cffi-chrome": make_cffi("chrome", False),
    "cffi-chrome-warm": make_cffi("chrome", True),
    "cffi-safari": make_cffi("safari", False),
    "pw-chromium-headless": make_browser(None, True),
    "pw-chrome-headed": make_browser("chrome", False),
}

if __name__ == "__main__":
    names = sys.argv[1].split(",")
    for name in names:
        for sid in sys.argv[2:]:
            print(f"== {name} {sid}")
            report(name, sid, STRATEGIES[name])
