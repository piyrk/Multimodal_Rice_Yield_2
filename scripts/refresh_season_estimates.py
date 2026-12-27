"""Refresh ClimateRice-AI season estimates from live NASA POWER data.

Recomputes ONLY the 10 weather features of frontend/src/data/seasonEstimates.json
for the 2025 and 2026 Kharif seasons (Jun 1 - Oct 31, 153 days), re-runs every
row through the deployed prediction API to refresh the precomputed estimates,
and writes an updated JSON with fresh _meta provenance.

Rules (no silent fabrication):
- District normals are recovered exactly from the shipped 2025 rows
  (rain_normal = rain / (1 + anomaly/100); temp_normal = tmean - anomaly),
  the same recovery the original builder used against the observational CSV.
- A season day counts as observed only if all 6 NASA POWER parameters are
  present and above the -999 fill value. Missing days are filled with the
  district's 2000-2014 calendar-day climatology mean and COUNTED per district
  in the provenance string.
- Verification gate: recomputed 2025 features are compared against the
  shipped 2025 values; the report flags any district drifting beyond
  tolerance (rain 2%, temps 0.3 C, RH 2 pts, solar 5%, counts exact-ish).
- All 50 API predictions must succeed and be non-empty (Oct-2026 lesson:
  a silent failure once produced empty estimates for 3 districts).

Usage (from the repo root, no third-party packages needed):
  python3 scripts/refresh_season_estimates.py
      -> refreshes frontend/src/data/seasonEstimates.json in place
  python3 scripts/refresh_season_estimates.py <current.json> <out.json> <report.txt>
"""
import json, sys, time, urllib.request, urllib.error
from datetime import date, timedelta

POWER = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = "PRECTOTCORR,T2M_MIN,T2M_MAX,T2M,RH2M,ALLSKY_SFC_SW_DWN"
API = "https://climaterice-api.onrender.com/api/v1/predict"
FILL = -900.0

def pull(lat, lon, start, end, tries=3):
    url = (f"{POWER}?parameters={PARAMS}&community=AG&longitude={lon}"
           f"&latitude={lat}&start={start}&end={end}&format=JSON")
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return json.load(r)["properties"]["parameter"]
        except Exception as e:
            print(f"  pull retry {i+1} ({start}-{end}): {e}", flush=True)
            time.sleep(10 * (i + 1))
    raise RuntimeError(f"POWER pull failed {start}-{end}")

def window(year):
    d, out = date(year, 6, 1), []
    while d <= date(year, 10, 31):
        out.append(d); d += timedelta(days=1)
    return out

def day_vals(param, d):
    k = d.strftime("%Y%m%d")
    vals = {}
    for p, series in param.items():
        v = series.get(k)
        if v is None or v <= FILL:
            return None
        vals[p] = float(v)
    return vals

def climatology(param):
    """{(month, day): {param: mean}} over all years present in the pull."""
    acc = {}
    for p, series in param.items():
        for k, v in series.items():
            if v is None or v <= FILL:
                continue
            md = (int(k[4:6]), int(k[6:8]))
            acc.setdefault(md, {}).setdefault(p, []).append(float(v))
    return {md: {p: sum(vs) / len(vs) for p, vs in ps.items()}
            for md, ps in acc.items()}

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

def fetch_forecast(lat, lon):
    """Open-Meteo 16-day daily forecast mapped onto the POWER parameter names.
    Returns {date: {param: value}}; empty dict on any failure (the caller then
    falls back to climatology, and the counts say so)."""
    q = (f"?latitude={lat}&longitude={lon}"
         "&daily=temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
         "precipitation_sum,relative_humidity_2m_mean,shortwave_radiation_sum"
         "&timezone=Asia%2FKolkata&forecast_days=16")
    try:
        with urllib.request.urlopen(FORECAST_URL + q, timeout=60) as r:
            daily = json.load(r)["daily"]
        out = {}
        for i, ds in enumerate(daily["time"]):
            y, m, dd = (int(x) for x in ds.split("-"))
            out[date(y, m, dd)] = {
                "PRECTOTCORR": float(daily["precipitation_sum"][i]),
                "T2M_MAX": float(daily["temperature_2m_max"][i]),
                "T2M_MIN": float(daily["temperature_2m_min"][i]),
                "T2M": float(daily["temperature_2m_mean"][i]),
                "RH2M": float(daily["relative_humidity_2m_mean"][i]),
                "ALLSKY_SFC_SW_DWN": float(daily["shortwave_radiation_sum"][i]),
            }
        return out
    except Exception as e:
        print(f"  forecast unavailable ({e}); climatology fallback", flush=True)
        return {}

def season_features(param, clim, year, rain_normal, temp_normal, forecast=None, today=None):
    """Day sources, in priority order: NASA POWER observed -> Open-Meteo
    forecast (future days inside the 16-day horizon) -> district climatology.
    Returns (features, observed_days, forecast_days, climatology_days)."""
    today = today or date.today()
    forecast = forecast or {}
    days = window(year)
    rows, filled, fc_days = [], 0, 0
    for d in days:
        v = day_vals(param, d)
        if v is None and d >= today and d in forecast:
            v = forecast[d]
            fc_days += 1
        if v is None:
            v = clim[(d.month, d.day)]
            filled += 1
        rows.append(v)
    rain = sum(r["PRECTOTCORR"] for r in rows)
    tmean = sum(r["T2M"] for r in rows) / len(rows)
    longest = run = 0
    for r in rows:
        run = run + 1 if r["PRECTOTCORR"] < 2.5 else 0
        longest = max(longest, run)
    feats = {
        "rainfall_cumulative_mm": round(rain, 2),
        "rainfall_anomaly_pct": round((rain / rain_normal - 1) * 100, 2),
        "temp_min_deg_c": round(sum(r["T2M_MIN"] for r in rows) / len(rows), 2),
        "temp_max_deg_c": round(sum(r["T2M_MAX"] for r in rows) / len(rows), 2),
        "temp_mean_deg_c": round(tmean, 2),
        "temp_anomaly_deg_c": round(tmean - temp_normal, 2),
        "extreme_heat_days": sum(1 for r in rows if r["T2M_MAX"] >= 35.0),
        "consecutive_dry_days": longest,
        "relative_humidity_pct": round(sum(r["RH2M"] for r in rows) / len(rows), 2),
        "solar_radiation_mj_m2": round(sum(r["ALLSKY_SFC_SW_DWN"] for r in rows) / len(rows), 2),
    }
    return feats, len(days) - filled - fc_days, fc_days, filled

def predict(payload, tries=8):
    body = json.dumps(payload).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(API, data=body,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as r:
                result = json.load(r)
                if result.get("model_backend") != "observational" or not result.get("model_version"):
                    raise ValueError("Refusing refresh without verified observational model identity")
                return result
        except Exception as e:
            print(f"  predict retry {i+1}: {e}", flush=True)
            try:
                urllib.request.urlopen(
                    "https://climaterice-api.onrender.com/api/v1/health",
                    timeout=30).read()
            except Exception:
                pass
            time.sleep(min(10 * (i + 1), 60))
    return None

import os
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "power_cache")
os.makedirs(CACHE, exist_ok=True)

def pull_cached(dist, lat, lon, start, end):
    path = os.path.join(CACHE, f"{dist.replace(' ', '_')}_{start}_{end}.json")
    if os.path.exists(path):
        return json.load(open(path))
    data = pull(lat, lon, start, end)
    json.dump(data, open(path, "w"))
    return data

def maybe_alert(data, old_est):
    """Step G: one summary Telegram message when a refresh moves any
    estimate by >= 0.25 t/ha, or the current season shows water stress.
    Two honest tiers, because a long dry spell inside a wet season is a
    distribution problem, not a water crisis:
      WATER-CRITICAL - rainfall anomaly <= -20% (a real deficit season).
      Dry-spell watch - anomaly > -20% but longest dry spell >= 12 days:
        total rain was adequate, protective irrigation was the binding
        constraint. Listed compactly so the message stays readable and
        no district is silently truncated.
    Credentials come only from the environment (GitHub Actions secrets);
    without them this step silently skips."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return "alerts skipped (Telegram env not set)"
    moves = []
    for (y, d), old in old_est.items():
        new = data[y][d].get("precomputed_estimate_t_ha")
        if old is not None and new is not None and abs(new - old) >= 0.25:
            moves.append(f"- {d} (Kharif {y}): expected harvest changed from "
                         f"{old} to {new} tonnes per hectare")
    critical, watch = [], []
    for d, r in data.get("2026", {}).items():
        anom, dry = r["rainfall_anomaly_pct"], r["consecutive_dry_days"]
        if anom <= -20:
            critical.append((d, anom, dry))
        elif dry >= 12:
            watch.append((d, dry))
    if not moves and not critical and not watch:
        return "no alert conditions met"
    # Plain-language report: the reader is a person, not a developer.
    # After October the Kharif season is harvested, so the same numbers
    # are a final season summary, not a live action alert.
    season_over = date.today().month > 10
    parts = ["ClimateRice-AI - Kharif 2026 season report"]
    if season_over:
        parts.append("The season is over. This is the final summary - "
                     "nothing urgent, nothing to do now.")
    if critical:
        parts.append("")
        parts.append("Real problem - much less rain than normal:")
        for d, anom, dry in critical:
            line = f"- {d}: {abs(round(anom))}% less rain than normal"
            if dry >= 12:
                line += f", and {dry} days in a row with no rain"
            parts.append(line + ".")
    if watch:
        parts.append("")
        parts.append("Rain was enough in total, but it stopped for many "
                     "days in the middle - farmers here still needed "
                     "irrigation in a good-rain year:")
        parts.append(", ".join(f"{d} ({dry} days with no rain)" for d, dry in watch))
    if moves:
        parts.append("")
        parts.append("Expected harvest changed:")
        parts += moves
    parts.append("")
    if critical and watch:
        names = ", ".join(d for d, _, _ in critical[:3])
        parts.append(f"In short: only {names} had a real rain shortage. "
                     "Everywhere else the rain was enough - it just came "
                     "with long dry gaps.")
    elif critical:
        names = ", ".join(d for d, _, _ in critical[:3])
        parts.append(f"In short: {names} had a real rain shortage; "
                     "other districts were fine.")
    elif watch:
        parts.append("In short: rain was enough almost everywhere - the "
                     "problem was timing, not quantity.")
    else:
        parts.append("In short: no water problems - only harvest "
                     "estimates changed.")
    text = "\n".join(parts)
    n_lines = len(moves) + len(critical) + (1 if watch else 0)
    try:
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=json.dumps({"chat_id": chat, "text": text}).encode(),
            headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=30).read()
        return f"telegram alert sent ({n_lines} lines)"
    except Exception as e:
        return f"telegram alert FAILED: {e}"


def validate_historical_chains(data):
    """Data-quality gate for the recorded lag chains in the season file.

    Added 2026-11-24 after the Kharif 2026 incident: the 12 panel
    districts' 2026 rows silently carried baseline-profile lags and sown
    area while their 2022-2025 rows used recorded DES APY data, which
    crashed live estimates (Bilaspur 2.00, Raipur 1.93 t/ha). The refresh
    carries historical fields unchanged, so a bad chain would persist
    forever without this check. Rules:
    (1) Recorded anchor — for districts in recorded_actuals, rows must
        carry the recorded chain: 2023 lag1 = recorded 2022; 2024 lag1 =
        recorded 2023, lag2 = recorded 2022; 2025 and 2026 lag1 =
        recorded 2024, lag2 = recorded 2023, 3-yr mean = recorded
        2022-2024 mean (Kharif 2025 APY is unpublished, so the 2026 row
        keeps the through-2024 chain); 2025/2026 sown areas must match.
    (2) Chain advance — where adjacent rows both carry recorded chains,
        lag2(Y) = lag1(Y-1) and the 3-yr mean is the mean of the three
        chain yields (checked for Y = 2024, 2025).
    (3) Frozen chains — a row whose provenance says the chain runs
        'through Kharif 2023' (later APY unpublished for that district)
        must repeat the 2024 row's chain exactly, and every recorded
        2026 row must repeat its 2025 chain (plus the same sown area).
    Returns a list of violation strings; empty means pass.
    """
    violations = []
    tol, mtol = 0.011, 0.02

    def chain(row):
        return (row.get("historical_yield_lag1"), row.get("historical_yield_lag2"),
                row.get("historical_yield_3yr_mean"))

    def is_recorded(row):
        prov = (row.get("historical_provenance") or "").lower()
        return "recorded" in prov and "baseline" not in prov

    def is_frozen23(row):
        return "through kharif 2023" in (row.get("historical_provenance") or "").lower()

    def close(a, b, t):
        return a is not None and b is not None and abs(a - b) <= t

    years = sorted(y for y in data if y.isdigit())
    actuals = data.get("recorded_actuals", {})

    # (1) recorded anchor for the panel districts
    for dist, y2022 in actuals.get("2022", {}).items():
        a23 = actuals.get("2023", {}).get(dist)
        a24 = actuals.get("2024", {}).get(dist)
        if a23 is None or a24 is None:
            continue
        rows = {y: data.get(y, {}).get(dist) for y in ("2023", "2024", "2025", "2026")}
        if rows["2023"] and not close(rows["2023"]["historical_yield_lag1"], y2022, tol):
            violations.append(f"{dist} 2023 lag1 {rows['2023']['historical_yield_lag1']} != recorded 2022 {y2022}")
        if rows["2024"]:
            if not close(rows["2024"]["historical_yield_lag1"], a23, tol):
                violations.append(f"{dist} 2024 lag1 {rows['2024']['historical_yield_lag1']} != recorded 2023 {a23}")
            if not close(rows["2024"]["historical_yield_lag2"], y2022, tol):
                violations.append(f"{dist} 2024 lag2 {rows['2024']['historical_yield_lag2']} != recorded 2022 {y2022}")
        mean_rec = round((y2022 + a23 + a24) / 3.0, 4)
        for y in ("2025", "2026"):
            r = rows[y]
            if not r:
                continue
            if not close(r["historical_yield_lag1"], a24, tol):
                violations.append(f"{dist} {y} lag1 {r['historical_yield_lag1']} != recorded 2024 {a24}")
            if not close(r["historical_yield_lag2"], a23, tol):
                violations.append(f"{dist} {y} lag2 {r['historical_yield_lag2']} != recorded 2023 {a23}")
            if not close(r["historical_yield_3yr_mean"], mean_rec, mtol):
                violations.append(f"{dist} {y} 3yr mean {r['historical_yield_3yr_mean']} != recorded 2022-2024 mean {mean_rec}")
        r25, r26 = rows["2025"], rows["2026"]
        if r25 and r26 and not close(r25.get("sown_area_ha"), r26.get("sown_area_ha"), 0.1):
            violations.append(f"{dist} sown area differs 2025 vs 2026 ({r25.get('sown_area_ha')} vs {r26.get('sown_area_ha')})")

    # (2) + (3) chain structure for every district
    districts = set()
    for y in years:
        districts.update(data[y].keys())
    for dist in sorted(districts):
        rows = {y: data.get(y, {}).get(dist) for y in years}
        for y in ("2024", "2025"):
            cur, prev = rows.get(y), rows.get(str(int(y) - 1))
            if not cur or not prev or not (is_recorded(cur) and is_recorded(prev)):
                continue
            if is_frozen23(cur):
                if chain(cur) != chain(rows.get("2024")) and y != "2024":
                    violations.append(f"{dist} {y} frozen chain {chain(cur)} != 2024 chain {chain(rows.get('2024'))}")
                continue
            if not close(cur["historical_yield_lag2"], prev["historical_yield_lag1"], tol):
                violations.append(f"{dist} {y} lag2 {cur['historical_yield_lag2']} != {int(y)-1} lag1 {prev['historical_yield_lag1']}")
            expect_mean = round((cur["historical_yield_lag1"] + cur["historical_yield_lag2"] + prev["historical_yield_lag2"]) / 3.0, 4)
            if not close(cur["historical_yield_3yr_mean"], expect_mean, mtol):
                violations.append(f"{dist} {y} 3yr mean {cur['historical_yield_3yr_mean']} != chain mean {expect_mean}")
        r25, r26 = rows.get("2025"), rows.get("2026")
        if r25 and r26 and is_recorded(r25) and is_recorded(r26):
            if any(not close(a, b, tol) for a, b in zip(chain(r26), chain(r25))):
                violations.append(f"{dist} 2026 chain {chain(r26)} != 2025 chain {chain(r25)} (2025 APY unpublished, chain must carry)")
            if not close(r25.get("sown_area_ha"), r26.get("sown_area_ha"), 0.1):
                violations.append(f"{dist} sown area differs 2025 vs 2026 ({r25.get('sown_area_ha')} vs {r26.get('sown_area_ha')})")
    return violations


def main():
    if len(sys.argv) >= 4:
        src, out_path, report_path = sys.argv[1], sys.argv[2], sys.argv[3]
    else:
        src = out_path = "frontend/src/data/seasonEstimates.json"
        report_path = "refresh-report.txt"
    data = json.load(open(src))
    old_est = {(y, d): r.get("precomputed_estimate_t_ha")
               for y in ("2025", "2026") for d, r in data.get(y, {}).items()}
    report = []
    districts = list(data["2025"].keys())
    obs_counts, fill_counts = {2025: [], 2026: []}, {2025: [], 2026: []}
    fc_counts = {2025: [], 2026: []}
    gate_flags = []
    npred = 0
    pending = []
    for dist in districts:
        row25, row26 = data["2025"][dist], data["2026"][dist]
        lat, lon = row25["latitude"], row25["longitude"]
        print(f"[{dist}] pulling seasons...", flush=True)
        seasons = pull_cached(dist, lat, lon, "20250601", "20261031")
        print(f"[{dist}] pulling climatology...", flush=True)
        clim = climatology(pull_cached(dist, lat, lon, "20000601", "20141031"))
        rain_normal = row25["rainfall_cumulative_mm"] / (1 + row25["rainfall_anomaly_pct"] / 100)
        temp_normal = row25["temp_mean_deg_c"] - row25["temp_anomaly_deg_c"]
        forecast = {}
        if date.today() <= date(2026, 10, 31):
            forecast = fetch_forecast(lat, lon)
        for year, row in ((2025, row25), (2026, row26)):
            feats, valid, fc, filled = season_features(
                seasons, clim, year, rain_normal, temp_normal,
                forecast=forecast if year == 2026 else None)
            if year == 2025:
                checks = [
                    ("rainfall_cumulative_mm", 0.02), ("temp_mean_deg_c", 0.3),
                    ("temp_min_deg_c", 0.3), ("temp_max_deg_c", 0.3),
                    ("relative_humidity_pct", 2.0), ("solar_radiation_mj_m2", 0.05),
                ]
                for k, tol in checks:
                    old, new = row[k], feats[k]
                    lim = abs(old) * tol if k != "temp_mean_deg_c" and k != "temp_min_deg_c" and k != "temp_max_deg_c" and k != "relative_humidity_pct" else tol
                    if abs(new - old) > lim:
                        gate_flags.append(f"{dist} 2025 {k}: shipped {old} vs recomputed {new}")
                for k in ("extreme_heat_days", "consecutive_dry_days"):
                    if abs(feats[k] - row[k]) > 3:
                        gate_flags.append(f"{dist} 2025 {k}: shipped {row[k]} vs recomputed {feats[k]}")
            row.update(feats)
            if fc:
                row["weather_provenance"] = (
                    f"NASA POWER daily {year} (valid {valid}/153 d, "
                    f"forecast-blended {fc} d, climatology-filled {filled} d)")
            else:
                row["weather_provenance"] = (f"NASA POWER daily {year} (valid {valid}/153 d, "
                                             f"tail-filled {filled} d)")
            obs_counts[year].append(valid); fill_counts[year].append(filled)
            fc_counts[year].append(fc)
            payload = {k: v for k, v in row.items() if k not in (
                "weather_provenance", "satellite_provenance", "soil_provenance",
                "historical_provenance", "precomputed_estimate_t_ha",
                "precomputed_interval_low", "precomputed_interval_high",
                "agro_ecological_zone", "latitude", "longitude")}
            payload.update({"crop_year": year, "season": "Kharif"})
            res = predict(payload)
            if res and res.get("predicted_yield_tonnes_per_hectare") is not None:
                row["precomputed_estimate_t_ha"] = res["predicted_yield_tonnes_per_hectare"]
                row["precomputed_interval_low"] = res["predictive_interval"][0]
                row["precomputed_interval_high"] = res["predictive_interval"][1]
                row["precomputed_model_version"] = res["model_version"]
                row["precomputed_interval_calibrated"] = res.get("interval_calibrated", False)
                npred += 1
            else:
                pending.append((dist, year, payload))
                print(f"[{dist}] {year}: prediction PENDING (backend flaky), continuing", flush=True)
            print(f"[{dist}] {year}: valid {valid}/153, filled {filled}, "
                  f"rain {feats['rainfall_cumulative_mm']}, est {row.get('precomputed_estimate_t_ha')}", flush=True)
            time.sleep(1)
        json.dump(data, open(out_path + ".checkpoint", "w"), indent=2)
    for dist, year, payload in list(pending):
        print(f"[retry-pass] {dist} {year}...", flush=True)
        res = predict(payload)
        if res and res.get("predicted_yield_tonnes_per_hectare") is not None:
            row = data[str(year)][dist]
            row["precomputed_estimate_t_ha"] = res["predicted_yield_tonnes_per_hectare"]
            row["precomputed_interval_low"] = res["predictive_interval"][0]
            row["precomputed_interval_high"] = res["predictive_interval"][1]
            row["precomputed_model_version"] = res["model_version"]
            row["precomputed_interval_calibrated"] = res.get("interval_calibrated", False)
            npred += 1
            pending.remove((dist, year, payload))
    assert npred == 50 and not pending, f"only {npred}/50 predictions, pending: {pending}"
    today = date.today()
    # Preserve the existing _meta (it also carries the 2022-2024 measured
    # seasons) and update only this refresh's weather fields.
    meta = dict(data.get("_meta", {}))
    meta.update({
        "source": "NASA POWER daily (weather features, refreshed)",
        "generated_on": today.strftime("%d %b %Y"),
        "season_days_total": 153,
    })
    for key, counts, fn in (("days_observed", obs_counts, min),
                            ("forecast_days", fc_counts, max),
                            ("tail_filled_days", fill_counts, max)):
        merged = dict(meta.get(key, {}))
        for y in (2025, 2026):
            merged[str(y)] = fn(counts[y])
        meta[key] = merged
    meta["satellite_note"] = (
        "Satellite data is MEASURED: MODIS MOD13Q1 NDVI/EVI from the NASA ORNL "
        "DAAC subset service, computed over each district's cropland mask (pixels with 2000-2014 mean "
        "Kharif NDVI >= 0.35 in a centroid window; Ludhiana uses a +/-5 km window because its +/-2 km "
        "window is urban). NDVI anomaly is against the district's own masked 2000-2014 MODIS climatology. "
        "NDWI is carried from the district baseline profile (MOD13Q1 carries no SWIR band). Measured "
        "season-mean NDVI is lower than the semi-synthetic values the site carried before Nov 2026 - "
        "expected: a season mean over real cropland pixels is not a peak-greenness figure. "
        "Satellite data is season context for this dashboard; the deployed observational model "
        "predicts from weather, soil and historical inputs and does not consume satellite fields.")
    data["_meta"] = meta
    violations = validate_historical_chains(data)
    if violations:
        print(f"DATA-QUALITY GATE FAILED: {len(violations)} historical-chain violation(s); refusing to write output")
        for v in violations:
            print("  -", v)
        sys.exit(1)
    json.dump(data, open(out_path, "w"), indent=2)
    if len(sys.argv) < 4:
        # In-place mode: the backend /profile endpoint reads the repo-root
        # copy (data/season_estimates.json). Mirror the same JSON there so a
        # weekly refresh can never leave the two copies serving different
        # season features (found in the 2026-11-23 audit).
        mirror = "data/season_estimates.json"
        if os.path.abspath(mirror) != os.path.abspath(out_path):
            json.dump(data, open(mirror, "w"), indent=2)
            report.append(f"mirrored to {mirror}")
    report.append(maybe_alert(data, old_est))
    report.append(f"predictions ok: {npred}/50")
    report.append(f"2025 valid days per district: min {min(obs_counts[2025])}, max {max(obs_counts[2025])}")
    report.append(f"2026 valid days per district: min {min(obs_counts[2026])}, max {max(obs_counts[2026])}")
    report.append(f"2026 filled days per district: {fill_counts[2026]}")
    report.append("GATE FLAGS (2025 reproduction drift):")
    report += gate_flags if gate_flags else ["  none — 2025 reproduced within tolerance everywhere"]
    open(report_path, "w").write("\n".join(report))
    print("\n".join(report), flush=True)
    print("DONE", flush=True)

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--validate-only":
        _path = sys.argv[2] if len(sys.argv) >= 3 else "frontend/src/data/seasonEstimates.json"
        _violations = validate_historical_chains(json.load(open(_path)))
        if _violations:
            print(f"DATA-QUALITY GATE: {len(_violations)} violation(s) in {_path}")
            for _v in _violations:
                print("  -", _v)
            sys.exit(1)
        print(f"DATA-QUALITY GATE: PASS ({_path})")
    else:
        main()
