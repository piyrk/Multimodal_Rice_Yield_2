"""Pydantic Request and Response Schemas for ClimateRice-AI Backend API."""

from typing import Dict, Any, List, Optional
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict, model_validator


class CropSeasonEnum(str, Enum):
    """Supported agricultural crop seasons in Indian rice agronomy."""
    KHARIF = "Kharif"
    RABI = "Rabi"


class PredictionRequest(BaseModel):
    """Input payload containing district metadata and multimodal environmental features."""
    model_config = ConfigDict(allow_inf_nan=False)

    district_name: str = Field(default="Burdwan", max_length=100, description="District name")
    state_name: Optional[str] = Field(default="West Bengal", max_length=100, description="State name")
    crop_year: Optional[int] = Field(default=2021, ge=1900, le=2100, description="Crop year")
    season: CropSeasonEnum = Field(
        default=CropSeasonEnum.KHARIF,
        description="Agricultural crop season: 'Kharif' (monsoon) or 'Rabi' (winter/spring)"
    )

    # Satellite Modality
    ndvi_mean: float = Field(default=0.68, ge=0.0, le=1.0, description="Mean NDVI during heading phase")
    ndvi_peak: float = Field(default=0.78, ge=0.0, le=1.0, description="Peak vegetative NDVI")
    evi_mean: float = Field(default=0.52, ge=0.0, le=1.0, description="Mean Enhanced Vegetation Index")
    ndwi_mean: float = Field(default=0.28, ge=-1.0, le=1.0, description="Mean Normalized Difference Water Index")
    ndvi_anomaly: float = Field(default=0.45, ge=-4.0, le=4.0, description="Standardized NDVI anomaly Z-score")

    # Weather Modality
    rainfall_cumulative_mm: float = Field(default=1380.0, ge=50.0, le=5000.0, description="Cumulative rainfall (mm)")
    rainfall_anomaly_pct: float = Field(default=-4.5, ge=-100.0, le=400.0, description="Rainfall anomaly (%)")
    temp_min_deg_c: float = Field(default=24.8, ge=5.0, le=35.0, description="Minimum night temperature (°C)")
    temp_max_deg_c: float = Field(default=33.5, ge=15.0, le=52.0, description="Maximum day temperature (°C)")
    temp_mean_deg_c: float = Field(default=29.15, ge=10.0, le=42.0, description="Mean daily temperature (°C)")
    temp_anomaly_deg_c: float = Field(default=0.35, ge=-8.0, le=8.0, description="Temperature anomaly (°C)")
    # Day counts span the Kharif window (Jun 1 - Oct 31 = 153 days), so the
    # physical maximum is 153. The previous cap of 100 rejected real
    # observed seasons: Kharif 2026 recorded 101-103 heat days in
    # Ludhiana / Thanjavur / Tiruchirappalli (NASA POWER).
    extreme_heat_days: int = Field(default=4, ge=0, le=153, description="Days with Tmax >= 35°C")
    consecutive_dry_days: int = Field(default=8, ge=0, le=153, description="Longest consecutive dry spell")
    relative_humidity_pct: float = Field(default=78.0, ge=10.0, le=100.0, description="Mean relative humidity (%)")
    solar_radiation_mj_m2: float = Field(default=17.5, ge=5.0, le=35.0, description="Daily solar radiation (MJ/m²)")

    # Soil Modality
    soil_ph: float = Field(default=6.4, ge=3.5, le=9.5, description="Topsoil pH in H2O")
    soil_organic_carbon_g_kg: float = Field(default=7.8, ge=0.5, le=50.0, description="Soil organic carbon (g/kg)")
    soil_nitrogen_g_kg: float = Field(default=1.7, ge=0.1, le=10.0, description="Total soil nitrogen (g/kg)")
    soil_clay_pct: float = Field(default=36.0, ge=2.0, le=85.0, description="Clay percentage (%)")
    soil_sand_pct: float = Field(default=25.0, ge=2.0, le=90.0, description="Sand percentage (%)")
    soil_available_water_capacity: float = Field(default=0.24, ge=0.02, le=0.40, description="Available water capacity")
    soil_cation_exchange_capacity: float = Field(default=23.5, ge=2.0, le=80.0, description="Cation exchange capacity")

    # Historical Modality
    historical_yield_lag1: float = Field(default=3.25, ge=0.3, le=9.0, description="Lag-1 year yield (t/ha)")
    historical_yield_lag2: float = Field(default=3.10, ge=0.3, le=9.0, description="Lag-2 year yield (t/ha)")
    historical_yield_3yr_mean: float = Field(default=3.18, ge=0.3, le=9.0, description="3-year rolling mean yield (t/ha)")
    sown_area_ha: float = Field(default=140000.0, ge=100.0, le=2000000.0, description="Total sown area (ha)")
    # Observational model only (22-feature schema): the benchmark schema has no
    # irrigation input, but ObservationalFusionNet's historical branch expects it.
    # Optional: when omitted, the backend resolves it from the district profile.
    irrigation_ratio: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="Irrigation ratio (observational model historical branch)")

    @model_validator(mode="after")
    def validate_physical_consistency(self):
        if not self.temp_min_deg_c <= self.temp_mean_deg_c <= self.temp_max_deg_c:
            raise ValueError("Temperatures must satisfy minimum <= mean <= maximum")
        if self.ndvi_mean > self.ndvi_peak:
            raise ValueError("Mean NDVI cannot exceed peak NDVI")
        if self.soil_clay_pct + self.soil_sand_pct > 100.01:
            raise ValueError("Clay and sand percentages cannot sum above 100")
        return self


class FactorAttribution(BaseModel):
    feature: str
    modality: str
    value: float
    influence: float
    direction: str


class PredictionResponse(BaseModel):
    district_name: str
    predicted_yield_tonnes_per_hectare: float
    epistemic_uncertainty_std: float
    predictive_interval: List[float] = Field(..., description="Illustrative model spread; not a validated prediction interval")
    interval_multiplier: float
    interval_calibrated: bool = False
    calibrated_multiplier_m: Optional[float] = None
    calibration_method: str
    calibrated_heldout_coverage_pct: Optional[float] = None
    empirical_coverage_pct: Optional[float] = None
    observational_coverage_pct: Optional[float] = None
    model_backend: str
    explanation_method: str
    input_provenance: str
    risk_level: str
    modality_attention_weights: Dict[str, float]
    top_positive_factors: List[FactorAttribution]
    top_negative_factors: List[FactorAttribution]
    model_version: str


class HealthResponse(BaseModel):
    status: str
    version: str
    device: str
    torch_available: bool
    models_loaded: bool
    model_backend: str
    model_version: str


class DistrictProfileResponse(BaseModel):
    """Multimodal feature profile for a district from the Calibrated Semi-Synthetic Agricultural Benchmark."""
    district_name: str
    state_name: str
    crop_year: int
    season: str
    data_source: str
    provenance_category: str = "Category F (Calibrated Semi-Synthetic)"
    is_observational: bool = False
    provenance_details: str
    available_years: List[int]
    latitude: float
    longitude: float
    agro_ecological_zone: str
    irrigation_ratio: float

    # Satellite Modality (5)
    ndvi_mean: float
    ndvi_peak: float
    evi_mean: float
    ndwi_mean: float
    ndvi_anomaly: float

    # Weather Modality (10)
    rainfall_cumulative_mm: float
    rainfall_anomaly_pct: float
    temp_min_deg_c: float
    temp_max_deg_c: float
    temp_mean_deg_c: float
    temp_anomaly_deg_c: float
    extreme_heat_days: int
    consecutive_dry_days: int
    relative_humidity_pct: float
    solar_radiation_mj_m2: float

    # Soil Modality (7)
    soil_ph: float
    soil_organic_carbon_g_kg: float
    soil_nitrogen_g_kg: float
    soil_clay_pct: float
    soil_sand_pct: float
    soil_available_water_capacity: float
    soil_cation_exchange_capacity: float

    # Historical Modality (4)
    historical_yield_lag1: float
    historical_yield_lag2: float
    historical_yield_3yr_mean: float
    sown_area_ha: float

