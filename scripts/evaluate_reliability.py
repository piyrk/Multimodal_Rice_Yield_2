"""Fresh, chronological evaluation on the committed 303-row observational panel.

No original artifacts are overwritten. Full-season weather / area inputs make
this a retrospective or end-of-season estimate, not a pre-season forecast.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

TARGET = "yield_tonnes_per_ha"
GROUPS = {
    "weather": ["rainfall_cumulative_mm", "rainfall_anomaly_pct", "temp_min_deg_c",
                "temp_max_deg_c", "temp_mean_deg_c", "temp_anomaly_deg_c",
                "extreme_heat_days", "consecutive_dry_days", "relative_humidity_pct",
                "solar_radiation_mj_m2"],
    "soil": ["soil_ph", "soil_organic_carbon_g_kg", "soil_nitrogen_g_kg", "soil_clay_pct",
             "soil_sand_pct", "soil_available_water_capacity", "soil_cation_exchange_capacity"],
    "historical": ["historical_yield_lag1", "historical_yield_lag2",
                   "historical_yield_3yr_mean", "sown_area_ha", "irrigation_ratio"],
}
FEATURES = sum(GROUPS.values(), [])


def load_panel(path):
    df = pd.read_csv(path)
    if df.duplicated(["state_name", "district_name", "crop_year", "season"]).any():
        raise ValueError("Duplicate district-season-year")
    if not np.isfinite(df[FEATURES + [TARGET]].to_numpy()).all():
        raise ValueError("Nonfinite inputs/target")
    if not (df.season == "Kharif").all():
        raise ValueError("Only Kharif records supported")
    return df.sort_values(["crop_year", "state_name", "district_name"]).reset_index(drop=True)


def metrics(y, p):
    return {"n": len(y), "mae": float(mean_absolute_error(y, p)),
            "rmse": float(np.sqrt(mean_squared_error(y, p))),
            "r2": float(r2_score(y, p)) if len(y) > 1 else None}


def finite_sample_quantile(scores, coverage=.90):
    scores = np.asarray(scores)
    if not 0 < coverage < 1 or not len(scores) or not np.isfinite(scores).all():
        raise ValueError("Invalid calibration scores or coverage")
    rank = int(np.ceil((len(scores) + 1) * coverage))
    if rank > len(scores):
        raise ValueError("Too few calibration rows for finite interval at this coverage")
    return float(np.sort(scores)[rank - 1])


def fit_ridge(train, val, features):
    best = None
    for alpha in (0.1, 1., 10., 30., 100.):
        model = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
        model.fit(train[features], train[TARGET])
        score = mean_absolute_error(val[TARGET], model.predict(val[features]))
        if best is None or score < best[0]:
            best = score, alpha, model
    return best[1:]


def evaluate(df, cutoff=2008):
    # Validation chooses hyperparameters, calibration is never used for fit
    # or selection, and test years are strictly after calibration.
    train = df[df.crop_year <= cutoff]
    val = df[df.crop_year.between(cutoff+1, cutoff+2)]
    cal = df[df.crop_year.between(cutoff+3, cutoff+4)]
    test = df[df.crop_year.between(cutoff+5, cutoff+6)]
    if any(part.empty for part in (train, val, cal, test)):
        raise ValueError("Empty chronological partition")
    result = {"partitions": {name: {"n":len(part), "years": sorted(map(int,part.crop_year.unique()))}
                             for name,part in zip(("train","validation","calibration","test"),(train,val,cal,test))},
              "previous_year_yield": metrics(test[TARGET], test.historical_yield_lag1),
              "training_mean": metrics(test[TARGET], np.repeat(train[TARGET].mean(), len(test))),
              "ridge_ablations": {}}
    for name, features in {**GROUPS, "all":FEATURES}.items():
        alpha, model = fit_ridge(train,val,features)
        pred = model.predict(test[features])
        result["ridge_ablations"][name] = {"alpha":alpha, **metrics(test[TARGET],pred)}
        if name == "all":
            q = finite_sample_quantile(np.abs(cal[TARGET] - model.predict(cal[features])))
            error = np.abs(test[TARGET] - pred)
            result["ridge_interval"] = {"target":.9, "half_width":q, "coverage":float(np.mean(error<=q)),
                                        "n_covered":int(np.sum(error<=q)), "n":len(test),
                                        "method":"split conformal absolute residual; temporal shift can invalidate nominal coverage"}
    # Evaluate geographic transfer separately on the same future years.
    groups = []
    for (state,district), held in test.groupby(["state_name","district_name"]):
        tr = train[~((train.state_name==state)&(train.district_name==district))]
        va = val[~((val.state_name==state)&(val.district_name==district))]
        if len(tr) and len(va):
            _, model = fit_ridge(tr,va,FEATURES)
            groups.append({"district":district,"state":state,**metrics(held[TARGET],model.predict(held[FEATURES]))})
    result["leave_district_out_future"] = groups
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=Path("data/observational/observational_kharif_rice.csv"))
    parser.add_argument("--out",type=Path,default=Path("experiments/reliability_results/evaluation.json"))
    args = parser.parse_args()
    df = load_panel(args.data)
    result = {"dataset":str(args.data), "sha256":hashlib.sha256(args.data.read_bytes()).hexdigest(),
              "n":len(df), "target_unit":"t/ha", "primary":evaluate(df,2008),
              "earlier_rolling_windows":[evaluate(df,y) for y in (2004,2006)],
              "limitations":["regional soil proxies, no measured satellite inputs in this dataset",
                             "weather normals in legacy dataset construction use 2000–2010; early rolling results have retrospective climate context",
                             "historical lag publication timing is assumed, not verified",
                             "not an operational pre-season forecast; no deployed checkpoint changed"]}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"n":len(df),"primary":{k:v for k,v in result["primary"].items() if k!="leave_district_out_future"}},indent=2))

if __name__ == "__main__":
    main()
