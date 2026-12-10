#!/usr/bin/env python3
"""Build analysis tables from crawler/sc_out checkpoints.

Outputs (written to newScrape/swimcloud_outputs/):
  swimmers_college.csv      one row per USA identity: match, college outcome,
                            NCAA championship flags, top-3 HS events, primary-event
                            HS->college improvement, development pattern
  event_bests.csv           one row per identity x collected SCY event:
                            HS PB, senior PB, per-HS-year PBs, college PB, improvement
  usaswimming_hs_top_times_2016_2022_with_college.csv
                            the original CSV + identity/SwimCloud/college columns,
                            and per-row check of whether that USA time was actually
                            swum after HS (college freshman) per SwimCloud
  build_report.txt          counts, coverage, and caveats

Rules (see docstrings below): HS/college split at Aug 1 of grad year; PB-eligible
swims exclude DQ/illegal, relay legs, and tags U/C/X/R/S/A; swims whose recorded
swimmer age contradicts the swimmer's birth cohort (merged SwimCloud profiles) are
dropped.
"""
import collections, glob, json, os, re, statistics
from datetime import date

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTDIR = os.path.join(ROOT, "swimcloud_outputs")
EXCLUDE_TAGS = {"U", "C", "X", "R", "S", "A"}
STROKE_NAME = {1: "FR", 2: "BK", 3: "BR", 4: "FL", 5: "IM"}
STROKE_CODE = {v: k for k, v in STROKE_NAME.items()}
# Distance groups. The only 400 in the event set is the 400 IM (~4 min SCY, trained with
# the distance group), so it is "distance" like the 500 free.
DIST_GROUP = {50: "sprint", 100: "sprint", 200: "middle", 400: "distance",
              500: "distance", 1000: "distance", 1650: "distance"}
DIST_GROUPS = ("sprint", "middle", "distance")


def ev_name(dist, stroke):
    return f"{dist} {STROKE_NAME[int(stroke)]}"


def d_(s):
    return date.fromisoformat(s) if s else None


# ---- NCAA championship meet detection ------------------------------
def ncaa_champ_division(meet):
    """'D1' | 'D2' | 'D3' | None for an NCAA national championship meet name."""
    m = (meet or "").lower()
    if "ncaa" not in m or "championship" not in m:
        return None
    if re.search(r"zone|diving|invite|invitational|last chance|qualifier", m):
        return None
    if re.search(r"division iii|\bd3\b|\bdiii\b|div\.? iii", m):
        return "D3"
    if re.search(r"division ii\b|\bd2\b|\bdii\b|div\.? ii\b", m):
        return "D2"
    return "D1"


def division_code(div):
    if not div:
        return None
    m = re.match(r"Division ([123])", div)
    return f"D{m.group(1)}" if m else div        # NAIA / NJCAA / ... kept verbatim


ALLSTAR = re.compile(r"all[- ]?stars?|select team|national team|\bzone\b", re.I)
# D1 conference championship meet-name keywords (evidence for teams whose SwimCloud
# page no longer lists a division, e.g. programs cut in 2020 like Michigan State).
D1_CONF = re.compile(r"big ten|big 12|big east|\bsec\b|southeastern conference|\bacc\b|atlantic coast"
                     r"|pac-?12|pacific 12|mountain west|mid-american|\bmac\b|ivy|patriot|atlantic 10"
                     r"|\ba-?10\b|\bcaa\b|colonial|coastal collegiate|\bccsa\b|horizon league|summit league"
                     r"|sun belt|conference usa|\bc-?usa\b|american athletic|\baac\b|western athletic|\bwac\b"
                     r"|\bmaac\b|metro atlantic|northeast conference|america east|missouri valley"
                     r"|southland|\bmpsf\b|big west|\basun\b|southern conference", re.I)
TEAM_DIV = {}

# Conference championship meet detection (college swims, non-NCAA). D1 keywords above plus
# common D2/D3 conferences; generic "conference"/"league" also counts.
CONF_EXTRA = re.compile(r"nescac|\buaa\b|university athletic|newmac|centennial|liberty league|\boac\b"
                        r"|ohio athletic|\bncac\b|north coast|\bwiac\b|\bscac\b|\bodac\b|old dominion athletic"
                        r"|sunshine state|\bpsac\b|\bgliac\b|great lakes|\brmac\b|rocky mountain|\bnsisc\b"
                        r"|northern sun|bluegrass mountain|\bbmc\b|pacific west|\bpacwest\b|\bccaa\b"
                        r"|\bmiaa\b|\bciac\b|\bmac\b|middle atlantic|\bcac\b|landmark|empire 8|\bsunyac\b"
                        r"|\bnewmac\b|little east|\bmascac\b|\bhcac\b|heartland|\bnwc\b|northwest conference"
                        r"|\bscc\b|southern collegiate|\buaa\b|\bsaa\b|southern athletic|\bmidwest conference"
                        r"|\bb1g\b|mountain pacific|\bsciac\b|\bcciw\b|\bgmac\b|\bmec\b|big sky|big xii"
                        r"|conference|league", re.I)


def is_conf_champs(meet):
    m = meet or ""
    if ncaa_champ_division(m) or "championship" not in m.lower():
        return False
    if re.search(r"invitational|invite|high school|\bhs\b|state champ|sectional|junior|zone|ymca"
                 r"|last chance|time trial|senior champ|age group", m, re.I):
        return False
    return bool(D1_CONF.search(m) or CONF_EXTRA.search(m))


def final_level(place):
    """A (1-8) / B (9-16) / C (17-24) from an individual finals place."""
    m = re.match(r"\s*(\d+)", str(place or ""))
    if not m:
        return None, None
    p = int(m.group(1))
    if p < 1:
        return None, None
    return ("A" if p <= 8 else "B" if p <= 16 else "C" if p <= 24 else None), p


def resolve_team_divisions(recs):
    """team_id -> (division_code, conference, source)."""
    page, champs, confs = {}, collections.defaultdict(set), collections.defaultdict(int)
    for r in recs.values():
        d = r.get("data") or {}
        for k, v in (d.get("college_teams") or {}).items():
            page[k] = v
        for s in d.get("swims", []):
            if s.get("orgcode") != 3 or not s.get("team_id"):
                continue
            k = str(s["team_id"])
            dv = ncaa_champ_division(s.get("name"))
            if dv:
                champs[k].add(dv)
            elif "championship" in (s.get("name") or "").lower() and D1_CONF.search(s.get("name") or ""):
                confs[k] += 1
    for k, v in page.items():
        dc = division_code(v.get("division"))
        if ALLSTAR.search(v.get("name") or ""):
            TEAM_DIV[k] = ("all_star_team", None, "excluded")
        elif dc:
            TEAM_DIV[k] = (dc, v.get("conference"), "team_page")
        elif champs.get(k):
            TEAM_DIV[k] = (sorted(champs[k])[0], None, "inferred_ncaa_champs")
        elif confs.get(k, 0) >= 2:
            TEAM_DIV[k] = ("D1", None, "inferred_d1_conference_meet")
        else:
            TEAM_DIV[k] = (None, None, "unknown_no_division_on_page")


# ---- per-identity derivation ---------------------------------------
def grad_year_for(idn, rec):
    c = next((x for x in rec["match"]["candidates"] if x["id"] == rec["match"].get("swimcloud_id")), {})
    gh = c.get("gradhs")
    if gh and idn["grad_lo"] - 1 <= gh <= idn["grad_hi"]:
        return int(gh), "swimcloud_gradhs"
    swims = (rec.get("data") or {}).get("swims", [])
    col = sorted(s["dateofswim"] for s in swims if s.get("orgcode") == 3 and s.get("dateofswim"))
    if col:   # first college season starts in the fall after HS graduation
        y = d_(col[0])
        g = y.year if y.month >= 8 else y.year - 1
        if idn["grad_lo"] - 1 <= g <= idn["grad_hi"]:
            return g, "first_college_swim"
    return int(round((idn["grad_lo"] + idn["grad_hi"]) / 2)), "usa_age_midpoint"


def age_consistent(s, g):
    """Drop swims from a different person merged into the profile."""
    a, dt = s.get("swimmerage"), s.get("dateofswim")
    if a in (None, "", 0) or not dt:
        return True
    y = int(dt[:4])
    if s.get("orgcode") == 9 and int(a) <= 12:    # high-school meets record school GRADE here
        grade = 12 - (g - (y + (int(dt[5:7]) >= 8)))
        if abs(int(a) - grade) <= 1:
            return True
    lo, hi = y - int(a) - 1, y - int(a)          # implied birth-year range
    return not (hi < g - 20 or lo > g - 17)      # expected ~[g-19, g-18], 1y slack


def pb_eligible(s):
    if s.get("legal") is False or s.get("relay_id") or s.get("seconds") is None:
        return False
    if set(s.get("flag_labels") or []) & EXCLUDE_TAGS:
        return False
    return True


def best(swims):
    return min(swims, key=lambda s: s["seconds"]) if swims else None


# ---- FINA-points imputation ------------------------------------------
# FINA points = 1000 * (base / time)^3. SwimCloud supplies fina_points on most
# swims; for the rest we impute with a per (gender, event) base time calibrated
# as the median of time * (points/1000)^(1/3) over scraped swims that have points.
BASE_TIMES = {}


def calibrate_points(recs, idents):
    acc = collections.defaultdict(list)
    for iid, r in recs.items():
        g = idents.loc[iid, "gender"]
        for s in (r.get("data") or {}).get("swims", []):
            try:
                pts = float(s.get("fina_points") or 0)
            except (TypeError, ValueError):
                pts = 0
            if pts > 50 and s.get("seconds"):
                acc[(g, int(s["eventdistance"]), int(s["eventstroke"]))].append(
                    s["seconds"] * (pts / 1000) ** (1 / 3))
    BASE_TIMES.update({k: statistics.median(v) for k, v in acc.items() if len(v) >= 20})


def points(s, gender):
    try:
        p = float(s.get("fina_points") or 0)
    except (TypeError, ValueError):
        p = 0
    if p > 0:
        return p, "swimcloud"
    b = BASE_TIMES.get((gender, int(s["eventdistance"]), int(s["eventstroke"])))
    if b and s.get("seconds"):
        return round(1000 * (b / s["seconds"]) ** 3, 1), "imputed"
    return None, None


def hs_year_bests(swims, g):
    """PB inside each HS school year (Aug 1 .. Jul 31): grade 9..12."""
    out = {}
    for grade, k in ((9, 4), (10, 3), (11, 2), (12, 1)):
        lo, hi = date(g - k, 8, 1), date(g - k + 1, 8, 1)
        b = best([s for s in swims if lo <= d_(s["dateofswim"]) < hi])
        out[grade] = b
    return out


def dev_pattern(years, hs_pb):
    """Development label for an event from per-grade PBs (seconds).

    early_peak   : HS PB set before grade 12 and senior-year best >1% slower than PB
    late_bloomer : senior-year best >=2% faster than best through grade 11
    steady       : otherwise, with >=2 graded seasons
    insufficient : <2 graded seasons
    """
    have = {g: b["seconds"] for g, b in years.items() if b}
    if len(have) < 2 or not hs_pb:
        return "insufficient"
    pre12 = [v for g, v in have.items() if g < 12]
    sr = have.get(12)
    if sr is not None and pre12 and (min(pre12) - sr) / min(pre12) >= 0.02:
        return "late_bloomer"
    if sr is None or (sr - hs_pb) / hs_pb > 0.01:
        if min(have, key=have.get) < 12:
            return "early_peak"
    return "steady"


def trend_pct_per_year(years):
    """OLS slope of PB vs grade, as % of the earliest PB per year (positive = faster)."""
    pts = [(g, b["seconds"]) for g, b in sorted(years.items()) if b]
    if len(pts) < 2:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    return round(-100 * slope / ys[0], 3)


def derive(idn, rec):
    m = rec["match"]
    sid = m.get("swimcloud_id")
    base = {"identity_id": idn["identity_id"], "name": idn["name"], "gender": idn["gender"],
            "usa_lscs": idn["lscs"], "usa_clubs": idn["clubs"], "usa_seasons": idn["seasons"],
            "usa_ages": idn["ages"], "usa_n_rows": idn["n_rows"], "usa_n_events": idn["n_events"],
            "usa_best_rank_hs": idn["best_rank_hs"],
            "match_status": m["status"], "swimcloud_id": sid,
            "swimcloud_url": f"https://www.swimcloud.com/swimmer/{sid}/" if sid else None,
            "n_search_candidates": m["n_candidates"], "search_saturated": m["search_saturated"],
            "match_evidence": (f"{m['evidence']['anchor']} @ {m['evidence']['date']} "
                               f"{m['evidence']['meet']}") if m.get("evidence") else None}
    events = []
    if not sid or not rec.get("data"):
        return base, events, {}
    c = next((x for x in m["candidates"] if x["id"] == sid), {})
    base.update(sc_gradhs=c.get("gradhs"), sc_state=c.get("state"), sc_country=c.get("country"),
                sc_gradcollege=c.get("gradcollege"))
    data = rec["data"]
    g, gsrc = grad_year_for(idn, rec)
    cutoff = date(g, 8, 1)
    base.update(grad_year=g, grad_year_source=gsrc, hs_cutoff=cutoff.isoformat())

    raw = data.get("swims", [])
    kept = [s for s in raw if s.get("dateofswim") and age_consistent(s, g)]
    n_drop = len(raw) - len(kept)
    base.update(n_swims_raw=len(raw), n_swims_dropped_age_mismatch=n_drop,
                merged_profile_suspected=bool(raw) and n_drop / len(raw) > 0.05)

    hs = [s for s in kept if d_(s["dateofswim"]) < cutoff]
    col = [s for s in kept if d_(s["dateofswim"]) >= cutoff and s.get("orgcode") == 3]
    base["n_college_swims_before_cutoff"] = sum(1 for s in hs if s.get("orgcode") == 3)

    # ---- college outcome (all-star squads are not a college team)
    col = [s for s in col if TEAM_DIV.get(str(s.get("team_id")), (None,))[0] != "all_star_team"]
    tinfo = data.get("college_teams", {})
    team_counts = collections.Counter(str(s["team_id"]) for s in col if s.get("team_id"))
    teams_sorted = [t for t, _ in team_counts.most_common()]
    prim_id = teams_sorted[0] if teams_sorted else None
    prim = tinfo.get(prim_id, {}) if prim_id else {}
    prim_div, prim_conf, prim_src = TEAM_DIV.get(prim_id, (None, None, None)) if prim_id else (None, None, None)
    divs = {TEAM_DIV.get(t, (None,))[0] for t in teams_sorted}
    seasons = sorted({(d_(s["dateofswim"]).year if d_(s["dateofswim"]).month >= 8
                       else d_(s["dateofswim"]).year - 1) for s in col})
    champ = collections.defaultdict(list)
    for s in col:
        dv = ncaa_champ_division(s.get("name"))
        if dv and not s.get("relay_id"):
            champ[dv].append(s)
    cut_titles = sorted({t for s in col for t in (s.get("cut_labels") or [])})
    # conference championship individual finals (A/B/C) among collected events
    finals = []
    for s in col:
        if s.get("relay_id") or s.get("eventround") not in ("FIN", "TIM") or not is_conf_champs(s.get("name")):
            continue
        lvl, pl = final_level(s.get("place"))
        if lvl:
            finals.append((lvl, pl, s))
    order = {"A": 0, "B": 1, "C": 2}
    bestf = min(finals, key=lambda x: (order[x[0]], x[1])) if finals else None
    base.update(
        conf_final_level=(bestf[0] if bestf else ("none_observed" if col else None)),
        conf_final_best_place=bestf[1] if bestf else None,
        conf_final_event=ev_name(bestf[2]["eventdistance"], bestf[2]["eventstroke"]) if bestf else None,
        conf_final_year=bestf[2]["dateofswim"][:4] if bestf else None,
        conf_final_meet=bestf[2]["name"] if bestf else None,
        n_conf_A_finals=sum(1 for f in finals if f[0] == "A") if col else None,
        n_conf_B_finals=sum(1 for f in finals if f[0] == "B") if col else None,
        n_conf_C_finals=sum(1 for f in finals if f[0] == "C") if col else None,
    )
    base.update(
        competed_college=bool(col),
        college_team=prim.get("name"), college_team_id=prim_id,
        college_division=prim_div, college_division_source=prim_src,
        college_conference=prim_conf,
        college_teams_all="|".join(tinfo.get(t, {}).get("name") or t for t in teams_sorted) or None,
        n_college_teams=len(teams_sorted),
        competed_ncaa=bool(divs & {"D1", "D2", "D3"}),
        competed_ncaa_d1="D1" in divs,
        college_first_season=seasons[0] if seasons else None,
        college_last_season=seasons[-1] if seasons else None,
        n_college_seasons=len(seasons), n_college_swims=len(col),
        ncaa_d1_champs_individual=bool(champ.get("D1")),
        ncaa_d2_champs_individual=bool(champ.get("D2")),
        ncaa_d3_champs_individual=bool(champ.get("D3")),
        ncaa_champs_events="|".join(sorted({ev_name(s["eventdistance"], s["eventstroke"])
                                            for v in champ.values() for s in v})) or None,
        ncaa_champs_years="|".join(sorted({s["dateofswim"][:4] for v in champ.values() for s in v})) or None,
        ncaa_cut_titles="|".join(cut_titles) or None,
    )

    # ---- per-event bests
    by_ev = collections.defaultdict(list)
    for s in kept:
        if pb_eligible(s):
            by_ev[(int(s["eventdistance"]), int(s["eventstroke"]))].append(s)
    for (dist, stroke), sw in sorted(by_ev.items()):
        h = [s for s in sw if d_(s["dateofswim"]) < cutoff]
        cl = [s for s in sw if d_(s["dateofswim"]) >= cutoff and s.get("orgcode") == 3
              and TEAM_DIV.get(str(s.get("team_id")), (None,))[0] != "all_star_team"]
        hb, cb = best(h), best(cl)
        yrs = hs_year_bests(h, g)
        sr = yrs[12]
        hp, hsrc = points(hb, idn["gender"]) if hb else (None, None)
        cp, _ = points(cb, idn["gender"]) if cb else (None, None)
        row = {"identity_id": idn["identity_id"], "swimcloud_id": sid, "event": ev_name(dist, stroke),
               "distance": dist, "stroke": STROKE_NAME[stroke], "dist_group": DIST_GROUP.get(dist),
               "n_hs_swims": len(h), "n_college_swims": len(cl),
               "hs_pb_seconds": hb and hb["seconds"], "hs_pb_date": hb and hb["dateofswim"],
               "hs_pb_meet": hb and hb["name"], "hs_pb_fina": hp, "hs_pb_fina_source": hsrc,
               "hs_pb_grade": next((gr for gr, b in yrs.items() if b and hb and b["id"] == hb["id"]), None),
               "senior_pb_seconds": sr and sr["seconds"],
               **{f"hs_pb_grade{gr}": (b and b["seconds"]) for gr, b in yrs.items()},
               "hs_trend_pct_per_year": trend_pct_per_year(yrs),
               "college_pb_seconds": cb and cb["seconds"], "college_pb_date": cb and cb["dateofswim"],
               "college_pb_meet": cb and cb["name"], "college_pb_fina": cp,
               }
        if hb and cb:
            row["improvement_pct"] = round(100 * (hb["seconds"] - cb["seconds"]) / hb["seconds"], 3)
            row["improved_in_college"] = cb["seconds"] < hb["seconds"]
        else:
            row["improvement_pct"] = None
            row["improved_in_college"] = None
        events.append(row)

    # ---- top-3 HS events by FINA points of the HS PB.
    # Ranked only among NCAA championship individual events: the 1000 FR is not swum at
    # NCAA/conference championships, so a "1000 primary" gives meaningless college PBs
    # (often one dual-meet swim). It stays in event_bests.csv.
    ranked = sorted([e for e in events if e["hs_pb_seconds"] and e["distance"] != 1000],
                    key=lambda e: -(float(e["hs_pb_fina"] or 0)))
    for i in range(3):
        e = ranked[i] if i < len(ranked) else {}
        base[f"top_event_{i + 1}"] = e.get("event")
        base[f"top_event_{i + 1}_hs_pb"] = e.get("hs_pb_seconds")
        base[f"top_event_{i + 1}_hs_fina"] = e.get("hs_pb_fina")
        base[f"top_event_{i + 1}_college_pb"] = e.get("college_pb_seconds")
        base[f"top_event_{i + 1}_n_college_swims"] = e.get("n_college_swims")
        base[f"top_event_{i + 1}_improvement_pct"] = e.get("improvement_pct")
    for e in events:
        e["hs_event_rank"] = next((i + 1 for i, r in enumerate(ranked) if r is e), None)
    top3 = ranked[:3]
    p = ranked[0] if ranked else {}
    has = bool(ranked)                       # no HS events -> leave encodings missing, not 0
    # primary event: single label + one-hot (exactly one 1)
    base["primary_stroke"] = p.get("stroke")
    base["primary_dist_group"] = p.get("dist_group")
    for st in STROKE_CODE:
        base[f"primary_stroke_{st}"] = int(p.get("stroke") == st) if has else None
    for grp in DIST_GROUPS:
        base[f"primary_dist_{grp}"] = int(p.get("dist_group") == grp) if has else None
    # top-3 events: multi-hot (a 200 FL / 400 IM / 200 BK swimmer gets FL, IM, BK = 1)
    for st in STROKE_CODE:
        base[f"top3_stroke_{st}"] = int(any(e["stroke"] == st for e in top3)) if has else None
    for grp in DIST_GROUPS:
        base[f"top3_dist_{grp}"] = int(any(e["dist_group"] == grp for e in top3)) if has else None
    # strength by category: best HS FINA points in each stroke / distance group
    # (over collected events; missing = no HS swim in that category)
    for st in STROKE_CODE:
        v = [float(e["hs_pb_fina"]) for e in ranked if e["stroke"] == st and e["hs_pb_fina"]]
        base[f"hs_best_fina_{st}"] = max(v) if v else None
    for grp in DIST_GROUPS:
        v = [float(e["hs_pb_fina"]) for e in ranked if e["dist_group"] == grp and e["hs_pb_fina"]]
        base[f"hs_best_fina_{grp}"] = max(v) if v else None
    base["n_hs_events"] = len(ranked)
    base["n_strokes_top3"] = len({e["stroke"] for e in top3}) if has else None
    base.update(primary_event=p.get("event"), primary_hs_pb=p.get("hs_pb_seconds"),
                primary_senior_pb=p.get("senior_pb_seconds"),
                primary_hs_trend_pct_per_year=p.get("hs_trend_pct_per_year"),
                primary_hs_pb_grade=p.get("hs_pb_grade"),
                primary_college_pb=p.get("college_pb_seconds"),
                primary_n_college_swims=p.get("n_college_swims"),
                primary_improvement_pct=p.get("improvement_pct"),
                primary_improved_in_college=p.get("improved_in_college"))
    # best college time across ALL events by FINA points (college "best event")
    cbest = sorted([e for e in events if e["college_pb_seconds"] and e["distance"] != 1000],
                   key=lambda e: -(float(e["college_pb_fina"] or 0)))
    base.update(college_best_event=cbest[0]["event"] if cbest else None,
                college_best_event_pb=cbest[0]["college_pb_seconds"] if cbest else None,
                college_best_event_fina=cbest[0]["college_pb_fina"] if cbest else None)

    # ---- index of kept swims for USA-row checks
    idx = collections.defaultdict(list)
    for s in kept:
        idx[(int(s["eventdistance"]), int(s["eventstroke"]))].append(s)
    return base, events, {"idx": idx, "cutoff": cutoff}


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    idents = pd.read_csv(os.path.join(HERE, "identities.csv")).set_index("identity_id", drop=False)
    recs = {}
    for p in glob.glob(os.path.join(HERE, "sc_out", "*.json")):
        r = json.load(open(p))
        recs[r["identity_id"]] = r
    calibrate_points(recs, idents)
    resolve_team_divisions(recs)
    swimmers, events, ctx = [], [], {}
    for iid, r in sorted(recs.items()):
        b, e, c = derive(idents.loc[iid].to_dict(), r)
        swimmers.append(b); events += e; ctx[iid] = c
    S = pd.DataFrame(swimmers)
    for c in [c for c in S.columns if c.startswith(("primary_stroke_", "primary_dist_", "top3_"))
              and c not in ("primary_dist_group",)] + ["n_hs_events", "n_strokes_top3"]:
        if c in S:
            S[c] = S[c].astype("Int64")          # 0/1 with blanks, not 1.0/0.0
    # one SwimCloud profile matched by >1 identity -> flag (keep both; review)
    if "swimcloud_id" in S:
        dup = S["swimcloud_id"].notna() & S.duplicated("swimcloud_id", keep=False)
        S["swimcloud_id_shared"] = dup
    S.to_csv(os.path.join(OUTDIR, "swimmers_college.csv"), index=False)
    pd.DataFrame(events).to_csv(os.path.join(OUTDIR, "event_bests.csv"), index=False)

    # ---- augmented original CSV
    src = pd.read_csv(os.path.join(ROOT, "usaswimming_hs_top_times_2016_2022.csv"))
    rm = pd.read_csv(os.path.join(HERE, "identity_rows.csv")).set_index("row_index")["identity_id"]
    src["identity_id"] = src.index.map(rm)
    keep_cols = ["identity_id", "match_status", "swimcloud_id", "swimcloud_url", "grad_year",
                 "grad_year_source", "competed_college", "college_team", "college_division",
                 "college_conference", "competed_ncaa", "competed_ncaa_d1", "n_college_seasons",
                 "ncaa_d1_champs_individual", "ncaa_d2_champs_individual", "ncaa_d3_champs_individual",
                 "top_event_1", "top_event_2", "top_event_3", "primary_event",
                 "primary_college_pb", "primary_improvement_pct"]
    keep_cols = [k for k in keep_cols if k in S.columns]
    aug = src.merge(S[keep_cols], on="identity_id", how="left")
    # per USA row: find the same swim on SwimCloud -> was it after HS / a college swim?
    sw_date, sw_org, post = [], [], []
    for r in aug.itertuples():
        c = ctx.get(r.identity_id) or {}
        idx = c.get("idx")
        hit = None
        if idx:
            d, s = r.event.split()
            lo, hi = f"{r.season - 1}-09-01", f"{r.season}-08-31"
            for x in idx.get((int(d), STROKE_CODE[s]), []):
                if x.get("seconds") is not None and abs(x["seconds"] - r.time_seconds) <= 0.011 \
                        and lo <= x["dateofswim"] <= hi:
                    hit = x; break
        sw_date.append(hit and hit["dateofswim"])
        sw_org.append(hit and hit.get("orgcode"))
        post.append(None if not hit else d_(hit["dateofswim"]) >= c["cutoff"])
    aug["sc_swim_date"] = sw_date
    aug["sc_swim_orgcode"] = sw_org
    aug["usa_time_swum_after_hs"] = post
    # is_hs_time: age <=16 always HS/club; 17 unless SwimCloud says post-HS; 18 only if SwimCloud
    # confirms it was swum before graduation (unknown at 18 -> False, conservative)
    pf = aug["usa_time_swum_after_hs"]
    aug["is_hs_time"] = ((aug["age"] <= 16)
                         | ((aug["age"] == 17) & (pf != True))
                         | ((aug["age"] == 18) & (pf == False)))
    aug.to_csv(os.path.join(OUTDIR, "usaswimming_hs_top_times_2016_2022_with_college.csv"), index=False)

    # ---- report
    L = []
    L.append(f"built {date.today()} from {len(recs)} checkpoints of {len(idents)} identities")
    L.append(f"match_status: {S.match_status.value_counts().to_dict()}")
    m = S[S.swimcloud_id.notna()]
    if len(m):
        L.append(f"matched: {len(m)} ({100 * len(m) / len(S):.1f}%)")
        for col in ("competed_college", "competed_ncaa", "competed_ncaa_d1", "ncaa_d1_champs_individual",
                    "ncaa_d2_champs_individual", "ncaa_d3_champs_individual", "merged_profile_suspected",
                    "swimcloud_id_shared"):
            if col in m:
                L.append(f"  {col}: {int(m[col].fillna(False).astype(bool).sum())}")
        L.append(f"  college_division: {m.college_division.value_counts(dropna=False).to_dict()}")
        L.append(f"  grad_year_source: {m.grad_year_source.value_counts().to_dict()}")
        L.append(f"  primary_improved_in_college: {m.primary_improved_in_college.value_counts(dropna=False).to_dict()}")
    L.append(f"USA rows found on SwimCloud: {aug.sc_swim_date.notna().sum()} / {len(aug)}; "
             f"of those swum after HS cutoff: {int(aug.usa_time_swum_after_hs.fillna(False).astype(bool).sum())}")
    open(os.path.join(OUTDIR, "build_report.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
