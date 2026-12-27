import asyncio
import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from backend.app.main import app, RequestBodyLimit, MAX_BODY_BYTES
from backend.app.services.model_service import ModelService
from backend.app.api.routes import get_model_service
from backend.app.schemas.prediction import PredictionRequest
from scripts.evaluate_reliability import finite_sample_quantile, load_panel, evaluate


def test_model_unavailable_never_fakes_prediction(tmp_path, monkeypatch):
    monkeypatch.setenv("CLIMATERICE_MODEL_BACKEND", "observational")
    service = ModelService(models_dir=str(tmp_path), exp_dir=str(tmp_path))
    assert not service.ready
    app.dependency_overrides[get_model_service] = lambda: service
    try:
        client = TestClient(app)
        assert client.get("/api/v1/ready").status_code == 503
        assert client.get("/api/v1/health").json()["models_loaded"] is False
        assert client.post("/api/v1/predict", json={}).status_code == 503
        assert client.post("/api/v1/predict/explain", json={}).status_code == 503
    finally:
        app.dependency_overrides.pop(get_model_service, None)


@pytest.mark.parametrize("kwargs", [
    {"temp_min_deg_c": 32, "temp_mean_deg_c": 25},
    {"ndvi_mean": .9, "ndvi_peak": .8},
    {"soil_clay_pct": 80, "soil_sand_pct": 50},
    {"ndvi_anomaly": float("nan")},
])
def test_cross_feature_validation(kwargs):
    with pytest.raises(ValidationError):
        PredictionRequest(**kwargs)


def test_streamed_oversized_request():
    async def run():
        async def downstream(*args):
            raise AssertionError("Oversized body reached downstream")
        messages = iter([{"type":"http.request", "body":b"x"*MAX_BODY_BYTES, "more_body":True},
                         {"type":"http.request", "body":b"x", "more_body":False}])
        sent = []
        async def receive():
            return next(messages)
        async def send(message):
            sent.append(message)
        await RequestBodyLimit(downstream)({"type":"http","method":"POST","headers":[]}, receive, send)
        assert sent[0]["status"] == 413
    asyncio.run(run())


def test_calibration_split_and_quantile():
    df = load_panel("data/observational/observational_kharif_rice.csv")
    results = evaluate(df)
    parts = results["partitions"]
    assert max(parts["train"]["years"]) < min(parts["validation"]["years"])
    assert max(parts["validation"]["years"]) < min(parts["calibration"]["years"])
    assert max(parts["calibration"]["years"]) < min(parts["test"]["years"])
    assert finite_sample_quantile(np.arange(1, 21), .9) == 19
    with pytest.raises(ValueError):
        finite_sample_quantile([1, 2], .9)
