#!/usr/bin/env python3
"""SwimCloud client: browser-solved Cloudflare clearance + fast HTTP reuse.

Owner-authorized (Nov 2026) to (a) solve Cloudflare challenges and (b) call
SwimCloud's /api/ JSON endpoints even though robots.txt disallows /api/.

How it works:
  * A StealthySession (patchright Chromium) loads one swimmer page to obtain
    cf_clearance + session cookies and the browser's exact User-Agent.
  * All subsequent requests go over curl_cffi (impersonate=chrome) with those
    cookies -- ~0.2-0.8 s per request instead of ~7 s per browser render.
  * On 403 / challenge the clearance is refreshed once via the browser.
  * Every response is cached on disk (crawler/sc_cache/), so re-runs are free.
  * Randomized polite delay between network calls (SC_MIN_DELAY..SC_MAX_DELAY).

Endpoints used:
  /api/search/?q=<name>                         -> candidate profiles (JSON)
  /swimmer/<id>/                                -> profile HTML (team list)
  /api/swimmers/<id>/profile_fastest_times/     -> lifetime bests (JSON)
  /api/swimmers/<id>/times_by_event/?event=<k>  -> every swim in an event (JSON)
  /team/<id>/                                   -> team page (division/conference)
"""
import hashlib, json, os, random, re, threading, time

from scrapling.fetchers import FetcherSession, StealthySession

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "sc_cache")
BASE = "https://www.swimcloud.com"
# Adaptive global spacing between requests across ALL threads (seconds).
# SwimCloud rate-limits ~1 req/s per IP; we start just under that and adapt:
# 429 -> gap *= 1.4 and all threads pause; every 50 successes -> gap *= 0.93.
MIN_GAP = float(os.environ.get("SC_MIN_GAP", "1.0"))
START_GAP = float(os.environ.get("SC_START_GAP", "1.5"))
MAX_GAP = float(os.environ.get("SC_MAX_GAP", "8.0"))
PAUSE_429 = float(os.environ.get("SC_PAUSE_429", "60"))
JITTER = float(os.environ.get("SC_JITTER", "0.15"))
CHALLENGE = re.compile(r"Just a moment|cf-chl|challenge-platform/h/|Verify you are human", re.I)
WARM_URL = BASE + "/swimmer/183601/"


class Blocked(Exception):
    pass


class Forbidden(Exception):
    """URL still 403 after one clearance refresh: skip it."""


class SwimCloud:
    """Thread-safe: shared clearance cookies, one curl session per thread."""

    def __init__(self):
        os.makedirs(CACHE, exist_ok=True)
        self._lock = threading.Lock()      # rate limiting
        self._rlock = threading.Lock()     # clearance refresh
        self._tls = threading.local()
        self._last = 0.0
        self.gen = 0                        # clearance generation
        self.n_net = 0
        self.n_refresh = 0
        self.n_429 = 0
        self._ok = 0
        self.gap = START_GAP
        self._pause_until = 0.0
        self.status_log = []                # non-200 responses (time, status, path)
        self._refresh(self.gen)

    # ---- clearance -------------------------------------------------
    def _refresh(self, seen_gen):
        with self._rlock:
            if seen_gen != self.gen:        # another thread already refreshed
                return
            with StealthySession(headless=True, solve_cloudflare=True, timeout=90000) as s:
                p = s.fetch(WARM_URL)
                self.cookies = {c["name"]: c["value"] for c in p.cookies}
                self.ua = p.request_headers.get("user-agent")
            self.gen += 1
            self.n_refresh += 1

    @property
    def http(self):
        t = self._tls
        if getattr(t, "gen", None) != self.gen:
            if getattr(t, "ctx", None):
                try:
                    t.ctx.__exit__(None, None, None)
                except Exception:
                    pass
            t.ctx = FetcherSession(impersonate="chrome", retries=1, timeout=40,
                                   headers={"User-Agent": self.ua})
            t.sess = t.ctx.__enter__()
            t.gen = self.gen
        return t.sess

    # ---- fetch -----------------------------------------------------
    def _cache_path(self, url):
        return os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest())

    def get(self, path, params=None, as_json=False, use_cache=True):
        url = BASE + path
        if params:
            url += "?" + "&".join(f"{k}={requests_quote(str(v))}" for k, v in params.items())
        cp = self._cache_path(url)
        if use_cache and os.path.exists(cp):
            body = open(cp, encoding="utf-8").read()
            return json.loads(body) if as_json else body
        throttled = forbidden = 0
        for attempt in range(40):          # 429s capped separately (throttled > 30 -> Blocked)
            with self._lock:
                now = time.time()
                wait = max(self._last + self.gap + random.uniform(0, JITTER), self._pause_until) - now
                if wait > 0:
                    time.sleep(wait)
                self._last = time.time()
            hdr = {"Referer": BASE + "/"}
            if as_json:
                hdr["X-Requested-With"] = "XMLHttpRequest"
                hdr["Accept"] = "application/json"
            gen = self.gen
            try:
                r = self.http.get(url, cookies=self.cookies, headers=hdr)
            except Exception:
                time.sleep(min(5 * (attempt + 1), 60))
                continue
            self.n_net += 1
            b = r.body
            body = b.decode("utf-8", "ignore") if isinstance(b, (bytes, bytearray)) else str(b)
            if r.status != 200 or os.environ.get("SC_DEBUG"):
                self.status_log = self.status_log[-500:] + [(time.strftime("%H:%M:%S"), r.status, url[len(BASE):][:90])]
                if os.environ.get("SC_DEBUG"):
                    print("  HTTP", r.status, url[len(BASE):][:100], flush=True)
            if r.status == 404:
                body = "null" if as_json else ""
                break
            challenged = CHALLENGE.search(body[:6000]) is not None
            if r.status == 403 and path.startswith("/team/"):
                raise Forbidden(f"403 team page, accepted as refused: {url}")   # no refresh/retry
            if r.status == 403:
                forbidden += 1
                if forbidden > 1:
                    raise Forbidden(f"403 after clearance refresh: {url}")
            if r.status == 403 or (r.status == 200 and challenged):
                self._refresh(gen)
                continue
            if r.status in (429, 503):
                # DRF "Request was throttled." -> respect it: slow everyone down
                # and pause all threads; 429s don't consume the retry budget.
                with self._lock:
                    self.gap = min(self.gap * 1.5, MAX_GAP)
                    self._pause_until = max(self._pause_until, time.time() + PAUSE_429)
                    self.n_429 += 1
                throttled += 1
                if throttled > 30:
                    raise Blocked(f"throttled 30x in a row: {url}")
                continue
            if r.status != 200:
                time.sleep(5)
                continue
            if as_json:
                try:
                    json.loads(body)
                except ValueError:          # HTML where JSON expected
                    self._refresh(gen)
                    continue
            with self._lock:                # success: creep back toward MIN_GAP
                self._ok += 1
                if self._ok % 100 == 0:
                    self.gap = max(self.gap * 0.95, MIN_GAP)
            break
        else:
            raise Blocked(f"failed after retries: {url}")
        with open(cp, "w", encoding="utf-8") as f:
            f.write(body)
        return json.loads(body) if as_json else body

    # ---- endpoint helpers -----------------------------------------
    def search(self, q):
        return self.get("/api/search/", {"q": q}, as_json=True) or []

    def swimmer_search(self, q, gender=None):
        """Swimmer-only search (max 10). Rows carry gradhs, gender, state, team."""
        p = {"q": q}
        if gender:
            p["gender"] = gender
        d = self.get("/api/swimmers/search/", p, as_json=True) or {}
        return d.get("results", []) if isinstance(d, dict) else []

    def profile_html(self, sid):
        return self.get(f"/swimmer/{sid}/")

    def fastest(self, sid):
        return self.get(f"/api/swimmers/{sid}/profile_fastest_times/", as_json=True) or []

    def times_by_event(self, sid, event_key):
        return self.get(f"/api/swimmers/{sid}/times_by_event/", {"event": event_key}, as_json=True) or []

    def team_html(self, tid):
        return self.get(f"/team/{tid}/")


def requests_quote(s):
    from urllib.parse import quote_plus
    return quote_plus(s)
