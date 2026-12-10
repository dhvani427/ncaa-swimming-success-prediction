#!/usr/bin/env python3
"""Match every USA Swimming identity to a SwimCloud profile and collect its
SCY individual swim history + college team division.

Per identity (crawler/identities.csv):
  1. /api/swimmers/search/?q=<name>&gender=<F|M>  (+ name variants if needed)
  2. keep name-compatible candidates; score by gradhs-in-window and state~LSC
  3. VERIFY: look for the exact USA time (+-0.01 s, same SCY event, inside that
     USA season) in the candidate's times_by_event history.
  4. for the accepted swimmer: profile_fastest_times -> SCY individual events,
     then times_by_event for each comparable event (full dated history)
  5. college team(s) = team_id of orgcode==3 swims; /team/<id>/ JSON-LD gives
     division + conference (cached once per team)

Writes one checkpoint per identity: crawler/sc_out/<identity_id>.json
Resumable: identities with an existing checkpoint are skipped.

Usage:
  sc_collect.py [--limit N] [--ids 1,2,3] [--workers 4]
"""
import argparse, concurrent.futures as cf, html, json, os, re, sys, threading, time, traceback
from datetime import date

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_identities import norm
from sc_stealth import Forbidden, SwimCloud

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sc_out")
TEAMS = os.path.join(HERE, "sc_teams.json")

STROKE = {"FR": 1, "BK": 2, "BR": 3, "FL": 4, "IM": 5}
# comparable individual SCY events (distance, stroke)
EVENTS = [(50, 1), (100, 1), (200, 1), (500, 1), (1000, 1), (1650, 1),
          (100, 2), (200, 2), (100, 3), (200, 3), (100, 4), (200, 4), (200, 5), (400, 5)]
# LSC -> plausible home states (soft evidence only)
LSC_STATES = {
    "AD": "NY", "AK": "AK", "AM": "PA WV", "AR": "AR", "AZ": "AZ", "BD": "TX", "CA": "CA",
    "CC": "CA", "CO": "CO", "CT": "CT", "FG": "FL", "FL": "FL", "GA": "GA", "GU": "TX",
    "HI": "HI", "IA": "IA", "IE": "WA ID", "IL": "IL", "IN": "IN", "KY": "KY", "LA": "LA",
    "LE": "OH", "MA": "PA NJ DE", "MD": "MD", "ME": "ME", "MI": "MI", "MN": "MN", "MR": "NY",
    "MS": "MS", "MT": "MT", "MV": "KS MO", "MW": "NE", "NC": "NC", "ND": "ND",
    "NE": "MA NH RI VT", "NI": "NY", "NJ": "NJ", "NM": "NM", "NT": "TX", "OH": "OH",
    "OK": "OK", "OR": "OR", "OZ": "MO IL", "PC": "CA", "PN": "WA", "PV": "DC MD VA",
    "SC": "SC", "SD": "SD", "SE": "AL TN", "SI": "CA", "SN": "NV CA", "SR": "ID",
    "ST": "TX", "UT": "UT", "VA": "VA", "WI": "WI", "WT": "TX NM", "WV": "WV", "WY": "WY",
}
KEEP = ["id", "dateofswim", "eventdistance", "eventstroke", "eventcourse", "eventtime",
        "eventround", "place", "swimmerage", "orgcode", "team_id", "meet_id", "name", "url",
        "legal", "exhibition", "relay_id", "fina_points", "eventage", "heat", "season_id"]

_team_lock = threading.Lock()


def secs(t):
    try:
        p = str(t).split(":")
        return round(float(p[-1]) + (60 * float(p[-2]) if len(p) > 1 else 0)
                     + (3600 * float(p[-3]) if len(p) > 2 else 0), 2)
    except (ValueError, TypeError):
        return None


def ev_key(dist, stroke):
    return f"{stroke}{dist}Y"


def usa_event(e):
    d, s = e.split()
    return int(d), STROKE[s]


# ---- name compatibility -------------------------------------------
def name_parts(n):
    p = norm(n).split()
    return (p[0], p[-1], p) if p else ("", "", [])


def name_ok(usa_name, cand):
    """'exact' | 'loose' | None"""
    un = norm(usa_name)
    disp = norm(cand.get("display_name") or "")
    if disp == un:
        return "exact"
    uf, ul, up = name_parts(usa_name)
    cf_ = norm(cand.get("first_name") or "")
    cl = norm(cand.get("last_name") or "")
    if not cl:
        _, cl, _ = name_parts(disp)
        cf_ = disp.split()[0] if disp else ""
    # last name: equal, or one hyphen/space part of the other
    last_ok = (ul == cl or ul in cl.split() or cl in up or
               ul.replace(" ", "") == cl.replace(" ", ""))
    if not last_ok:
        return None
    joined_u = "".join(up[:-1]) if len(up) > 1 else uf     # "a j" -> "aj"
    first_ok = (uf == cf_.split()[0] if cf_ else False) or joined_u == cf_.replace(" ", "") or \
        (len(uf) >= 3 and cf_.startswith(uf)) or (len(cf_) >= 3 and uf.startswith(cf_))
    return "loose" if first_ok else None


def queries(name):
    base = " ".join(str(name).split())
    q = [base]
    np_ = re.sub(r"[.']", "", base)
    if np_ != base:
        q.append(np_)
    q.append(re.sub(r"\.", " ", base).replace("  ", " "))
    f, l, parts = name_parts(base)
    if "-" in base:                              # hyphenated surname -> each part
        last = base.split()[-1]
        for piece in last.split("-"):
            q.append(f"{base.split()[0]} {piece}")
    if len(parts) > 2:
        q.append(f"{parts[0]} {parts[-1]}")
    seen, out = set(), []
    for x in q:
        x = x.strip()
        if x and x.lower() not in seen:
            seen.add(x.lower()); out.append(x)
    return out


# ---- verification --------------------------------------------------
def season_window(season):
    return f"{season - 1}-09-01", f"{season}-08-31"


def find_anchor(sc, sid, anchors):
    """Return evidence dict if any USA anchor time appears in the swimmer's history."""
    tried = 0
    for a in anchors:
        ev, season, t = a.split(":")
        season, t = int(season), float(t)
        dist, stroke = usa_event(ev)
        lo, hi = season_window(season)
        swims = sc.times_by_event(sid, ev_key(dist, stroke))
        tried += 1
        for s in swims:
            if s.get("eventcourse") != "Y":
                continue
            st = secs(s.get("eventtime"))
            d = s.get("dateofswim") or ""
            if st is not None and abs(st - t) <= 0.011 and lo <= d <= hi:
                return {"anchor": a, "swim_id": s.get("id"), "date": d, "meet": s.get("name"),
                        "url": s.get("url")}
        if tried >= 3:
            break
    return None


def state_ok(lscs, state):
    if not state:
        return None
    sts = set(" ".join(LSC_STATES.get(l, "") for l in lscs.split("|")).split())
    return state in sts if sts else None


def match(sc, idn):
    g = "F" if idn["gender"] == "Female" else "M"
    cands, qlog = {}, []
    for q in queries(idn["name"]):
        res = sc.swimmer_search(q, g)
        qlog.append({"q": q, "n": len(res)})
        for r in res:
            if r.get("gender") and r["gender"] != g:
                continue
            nk = name_ok(idn["name"], r)
            if nk and r["id"] not in cands:
                cands[r["id"]] = {"id": r["id"], "display_name": r.get("display_name"),
                                  "gradhs": r.get("gradhs"), "state": r.get("state"),
                                  "country": r.get("country"), "gradcollege": r.get("gradcollege"),
                                  "primary_team_id": r.get("primary_team_id"),
                                  "primary_team_abbr": r.get("primary_team_abbr"),
                                  "name_match": nk}
        if any(c["name_match"] == "exact" for c in cands.values()):
            break
    for c in cands.values():
        gh = c["gradhs"]
        c["grad_ok"] = None if gh is None else (idn["grad_lo"] - 1 <= gh <= idn["grad_hi"])
        c["state_ok"] = state_ok(idn["lscs"], c["state"])
        c["score"] = ((2 if c["name_match"] == "exact" else 0) + (3 if c["grad_ok"] else 0)
                      - (5 if c["grad_ok"] is False else 0) + (1 if c["state_ok"] else 0))
    ranked = sorted(cands.values(), key=lambda c: -c["score"])
    anchors = idn["anchors"].split("|")
    verified = None
    for c in ranked[:4]:
        if c["grad_ok"] is False:
            continue
        ev = find_anchor(sc, c["id"], anchors)
        c["anchor_checked"] = True
        if ev:
            verified = (c, ev)
            break
    info = {"queries": qlog, "candidates": ranked[:10], "n_candidates": len(ranked),
            "search_saturated": any(x["n"] >= 10 for x in qlog)}
    if verified:
        c, ev = verified
        info.update(status="time_verified", swimcloud_id=c["id"], evidence=ev)
        return info
    plausible = [c for c in ranked if c["name_match"] == "exact" and c["grad_ok"]]
    if len(plausible) == 1 and (plausible[0]["state_ok"] is not False):
        info.update(status="attribute_match", swimcloud_id=plausible[0]["id"], evidence=None)
    elif ranked:
        info.update(status="ambiguous_or_unverified", swimcloud_id=None, evidence=None)
    else:
        info.update(status="not_found", swimcloud_id=None, evidence=None)
    return info


# ---- collection ----------------------------------------------------
def slim(s):
    o = {k: s.get(k) for k in KEEP}
    o["flag_labels"] = [f.get("label") for f in (s.get("flags") or []) if f.get("label")]
    o["cut_labels"] = [f.get("title") for f in (s.get("flags") or []) if f.get("type") == "cut"]
    o["seconds"] = secs(s.get("eventtime"))
    return o


TEAM_RE = re.compile(r'"@type":\s*"SportsTeam".*?"name":\s*"([^"]+)".*?"memberOf":\s*\[(.*?)\]', re.S)


def team_info(sc, tid, teams):
    key = str(tid)
    with _team_lock:
        if key in teams:
            return teams[key]
    refused = False
    try:
        h = sc.team_html(tid) or ""
    except Forbidden:                    # refused: remember it, never re-request
        h, refused = "", True
    m = TEAM_RE.search(h)
    info = {"team_id": tid, "name": None, "division": None, "conference": None, "member_of": []}
    if m:
        info["name"] = html.unescape(m.group(1))
        orgs = [html.unescape(o) for o in re.findall(r'"name":\s*"([^"]+)"', m.group(2))]
        info["member_of"] = orgs
        for o in orgs:
            if re.match(r"(Division [123]|NAIA|NJCAA|JUCO|USCAA|NCCAA)", o, re.I):
                info["division"] = info["division"] or o
            else:
                info["conference"] = info["conference"] or o
    else:
        t = re.search(r"<title>\s*([^<|]+)", h)
        info["name"] = html.unescape(t.group(1)).strip() if t else None
    if refused:
        info["refused_403"] = True
    with _team_lock:
        teams[key] = info
    return info


def collect(sc, sid, teams, usa_events=()):
    """Full dated history for: events in the swimmer's USA rows + their 4 strongest
    SCY events by lifetime FINA points (covers HS top-3 and college primary event)."""
    fastest = sc.fastest(sid) or []
    scy = {}
    for f in fastest:
        st = str(f.get("eventstroke") or "")
        if f.get("eventcourse") == "Y" and st.isdigit() and (f.get("eventdistance"), int(st)) in EVENTS:
            k = (f.get("eventdistance"), int(st))
            pts = float(f.get("fina_points") or f.get("pointvalue") or 0)
            scy[k] = max(scy.get(k, 0), pts)
    strongest = [k for k, _ in sorted(scy.items(), key=lambda kv: -kv[1])[:3]]
    wanted = [k for k in EVENTS if k in scy and (k in strongest or k in usa_events)]
    swims = []
    for dist, stroke in wanted:
        for s in sc.times_by_event(sid, ev_key(dist, stroke)):
            if s.get("eventcourse") == "Y":
                swims.append(slim(s))
    college_tids = sorted({s["team_id"] for s in swims if s.get("orgcode") == 3 and s.get("team_id")})
    tinfo = {str(t): team_info(sc, t, teams) for t in college_tids}
    # lifetime SCY bests for ALL events (cheap; already fetched) for completeness
    lifetime = [slim(f) for f in fastest if f.get("eventcourse") == "Y"]
    return {"n_fastest": len(fastest), "events_present": sorted(scy),
            "events_collected": wanted, "lifetime_scy_bests": lifetime,
            "swims": swims, "college_teams": tinfo}


def process(sc, idn, teams):
    path = os.path.join(OUT, f"{idn['identity_id']}.json")
    if os.path.exists(path):
        return "skip"
    rec = {"identity_id": int(idn["identity_id"]), "name": idn["name"], "gender": idn["gender"],
           "collected_at": date.today().isoformat()}
    try:
        m = match(sc, idn)
        rec["match"] = m
        if m.get("swimcloud_id"):
            usa_ev = {usa_event(a.split(":")[0]) for a in idn["anchors"].split("|")}
            rec["data"] = collect(sc, m["swimcloud_id"], teams, usa_ev)
        rec["ok"] = True
    except Exception as e:
        rec["ok"] = False
        rec["error"] = f"{type(e).__name__}: {e}"
        rec["trace"] = traceback.format_exc()[-1500:]
        print(f"ERROR identity {idn['identity_id']} {idn['name']}: {rec['error']}\n{rec['trace']}",
              file=sys.stderr, flush=True)
        return "error"                      # do not checkpoint failures; retry next run
    tmp = path + ".tmp"
    json.dump(rec, open(tmp, "w"))
    os.replace(tmp, path)
    return rec["match"]["status"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--ids")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    ids = pd.read_csv(os.path.join(HERE, "identities.csv")).to_dict("records")
    if a.ids:
        want = {int(x) for x in a.ids.split(",")}
        ids = [i for i in ids if i["identity_id"] in want]
    ids = [i for i in ids if not os.path.exists(os.path.join(OUT, f"{i['identity_id']}.json"))]
    ids.sort(key=lambda i: i["grad_lo"] > 2022)   # earliest-possible grad year <= 2022 first (stable)
    if a.limit:
        ids = ids[:a.limit]
    teams = json.load(open(TEAMS)) if os.path.exists(TEAMS) else {}
    sc = SwimCloud()
    print(f"todo={len(ids)} workers={a.workers}", flush=True)
    t0, done, stats, consec_err = time.time(), 0, {}, 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(process, sc, i, teams): i for i in ids}
        for f in cf.as_completed(futs):
            st = f.result()
            stats[st] = stats.get(st, 0) + 1
            done += 1
            consec_err = consec_err + 1 if st == "error" else 0
            if consec_err >= 25:            # circuit breaker: likely blocked; stop cleanly
                print(f"[{time.strftime('%H:%M:%S')}] 25 consecutive errors -> stopping. "
                      f"last non-200: {sc.status_log[-5:]}", flush=True)
                for x in futs:
                    x.cancel()
                with _team_lock:
                    json.dump(teams, open(TEAMS, "w"))
                os._exit(3)
            if done % 25 == 0 or done == len(ids):
                el = time.time() - t0
                with _team_lock:
                    json.dump(teams, open(TEAMS, "w"))
                print(f"[{time.strftime('%H:%M:%S')}] {done}/{len(ids)} "
                      f"{el / done:.1f}s/id eta={el / done * (len(ids) - done) / 3600:.1f}h "
                      f"net={sc.n_net} refresh={sc.n_refresh} 429s={sc.n_429} gap={sc.gap:.2f} "
                      f"{stats}", flush=True)
    with _team_lock:
        json.dump(teams, open(TEAMS, "w"))


if __name__ == "__main__":
    main()
