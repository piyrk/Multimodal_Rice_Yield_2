# Reliability and research audit

## Experiment registry

| Track | Dataset | Held-out evaluation | Artifact | Status |
|---|---|---|---|---|
| P1 observational | `data/observational/observational_kharif_rice.csv`, 303 rows | 2013–14 (36) | `experiments/observational_results/observational_fusion_net.pt`, evaluation JSON | Historical; 22 weather/soil/history features; no satellite |
| P2/H3 observational | 427-row extended panel (2000–24) described in repo | 2021–24 (48), train ≤2018 | `models/saved_models/observational_fusion_net_extended.pt`, branch scalers | Historical checkpoint; exact consolidated labeled dataset & training script not committed |
| Benchmark | `data/raw/harmonized_rice_multimodal.csv` 504 rows | 2017–20 (96) | `models/saved_models/climate_rice_fusion_net.pt`, metadata JSON | Semi-synthetic, optimized v1.1 checkpoint; 26 features |
| Fresh baseline | same P1 CSV, separate train/validation/calibration/test | 2013–14 (36) | `experiments/reliability_results/evaluation.json` | Independently executed Ridge/persistence evaluation, not a neural checkpoint |

The earlier `calibration.json` and `observational_calibration.json` are legacy:
their calibration partitions include fitted samples. They are retained as
historical artifacts, not valid independent calibration for a shipped model.
No 90% guarantee or hardcoded coverage is reported by live inference.
Reproducing P2 requires the exact labeled extended panel, source snapshots,
original training code/hyperparameters, and saved branch scaler versions.

## Fresh result

Run `python scripts/evaluate_reliability.py`. The script checks duplicates
and finite inputs, chooses Ridge alpha only on validation years, fits an
absolute-residual interval on independent calibration years, and evaluates
on later test years. Also reports rolling windows, future leave-district-out
results, modality ablations and geographic error. The committed evaluation
was executed with Python 3.12, pandas 2.2.3, numpy 2.3.5, scikit-learn 1.8.0.

| Split | Years | N |
|---|---|---:|
| Train | 2000–2008 | 188 |
| Validation | 2009–2010 | 40 |
| Calibration | 2011–2012 | 39 |
| Test | 2013–2014 | 36 |

Previous-year yield MAE 0.3454; all-feature Ridge MAE 0.3891, R² 0.6305;
history-only Ridge MAE 0.3487; Ridge exploratory interval covers 34/36
(94.44%), half-width 1.010 t/ha. These results do not establish full
multimodal superiority. Temporal dependence and historical weather normals
limit nominal conformal guarantees. The dataset uses regional soil proxies.
Full-season weather and current sown area make this end-of-season estimation,
not a validated pre-season operational forecast. No new neural weights promoted.

## Deployment

- Set `CLIMATERICE_MODEL_BACKEND=observational` (default) or `benchmark`.
- `GET /api/v1/health` reports the selected model; `/ready` returns 503 if
  selected artifacts are not loaded. Use the latter for readiness probes.
- Predictions require actual feature inputs; unknown districts require irrigation.
  No fallback heuristic or unrelated checkpoint is returned.
- `predictive_interval` is kept for client compatibility but denotes illustrative
  MC spread only; check `interval_calibrated`, `interval_multiplier`,
  `model_backend` and `model_version`. Legacy coverage keys are nullable.
- Local SHAP was disabled because the saved approximation was not tied to the
  active model. Attention weights are not causal explanations.
- Configure trusted origins with `CORS_ORIGINS`. The body is bounded at 1 MB,
  and concurrent inference is limited per worker. Configure distributed
  per-client quotas, authentication if needed, and metrics at the reverse proxy.
- The season refresh rejects responses without observational model identity.
  Deploy the new API before running the refresh. Stored historical ranges are
  explicitly not independently validated.
- Direct dependencies are pinned as a proposed environment; the observational scaler pickle records scikit-learn 1.9.1 and the benchmark preprocessor records 1.9.0. CI must verify
  checkpoint compatibility. The full binary-artifact test suite and browser
  build need a connected package registry / complete checkout.

## Remaining research work

Obtain the exact P2 training data and code; train with four disjoint time
partitions, freeze the checkpoint and scalers, then independently calibrate
using matching MC inference settings. Validate with temporal and district
holdouts; account for within-district dependence in uncertainty and tests.
Add measured satellite features to the observational experiment only when
actual aligned feature records are available. Establish feature publication
cutoffs for a separate prospective forecasting model, and validate
out-of-distribution thresholds on authentic data. Do not promote a model
or claim calibrated coverage until these checks pass.
