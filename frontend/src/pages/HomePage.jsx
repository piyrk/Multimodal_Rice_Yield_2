import React from 'react';
import { ArrowRight, Satellite, CloudRain, Sprout, History, Layers, BarChart2, ShieldCheck, ArrowDown } from 'lucide-react';

export default function HomePage({ onNavigate }) {
  const modalities = [
    {
      icon: Satellite,
      title: 'Satellite',
      badge: 'Season Context',
      description: 'Measured vegetation and land-surface indicators (MODIS NDVI, EVI, NDWI) tracked each season on the Farmer Dashboard as context. The deployed model predicts from weather, soil, and historical branches; satellite was a fourth branch in the earlier benchmark model.',
    },
    {
      icon: CloudRain,
      title: 'Weather',
      badge: 'Hydroclimatic',
      description: 'Precipitation, thermal extrema, nighttime minimums, and stress metrics (monsoon anomaly, extreme heat days >= 35°C, dry spells).',
    },
    {
      icon: Sprout,
      title: 'Soil',
      badge: 'Edaphic Profile',
      description: 'Physicochemical soil properties governing nutrient holding and root-zone water retention (pH, organic carbon, nitrogen, clay %).',
    },
    {
      icon: History,
      title: 'Historical',
      badge: 'Agricultural Momentum',
      description: 'Prior-year production baselines, district multi-year moving averages, and total cultivated acreage trends.',
    },
  ];

  const steps = [
    {
      num: '01',
      title: 'Input Data',
      desc: 'Enter district environmental conditions across weather, soil, and historical features (satellite indices are carried as measured season context).',
    },
    {
      num: '02',
      title: 'Multimodal Processing',
      desc: 'Dedicated neural encoders extract normalized representation vectors for each distinct modality.',
    },
    {
      num: '03',
      title: 'Prediction',
      desc: 'Cross-modal attention weights branches dynamically to infer expected rice yield (tonnes/hectare).',
    },
    {
      num: '04',
      title: 'Explainability + Uncertainty',
      desc: 'Monte Carlo Dropout generates predictive intervals, and cross-modal attention weights show how the deployed model weighed each input branch (SHAP analysis for the benchmark model is on the Explainability page).',
    },
  ];

  return (
    <div className="space-y-14 py-4 sm:py-8">
      {/* Hero Section — green photo band */}
      <section className="hero-enter hero-photo text-center">
        <img
          src="https://upload.wikimedia.org/wikipedia/commons/thumb/7/70/Terrace_field_yunnan_china_denoised.jpg/1280px-Terrace_field_yunnan_china_denoised.jpg"
          alt="Lush green terraced rice fields"
          loading="eager"
        />
        <div className="absolute inset-0 bg-gradient-to-b from-brand-950/70 via-leaf-900/55 to-brand-950/80" aria-hidden="true" />
        <div className="relative mx-auto max-w-3xl space-y-6 px-5 py-12 sm:px-8 sm:py-16">
        <div className="inline-flex items-center space-x-2 bg-white/15 text-leaf-50 border border-white/30 backdrop-blur px-3 py-1 rounded-full text-xs font-semibold">
          <span>Live Season · Kharif 2026 — 25 Districts</span>
        </div>

        <h1 className="kinetic text-4xl sm:text-6xl md:text-7xl text-white leading-[0.95] drop-shadow-[4px_4px_0_rgba(12,10,7,0.85)]">
          Climate-Aware Multimodal <br className="hidden sm:block" />
          <span className="text-sun-300">Rice Yield Prediction</span>
        </h1>

        <p className="text-base sm:text-lg text-leaf-50/95 leading-relaxed max-w-2xl mx-auto">
          Predict rice yield using weather, soil, and historical agricultural information with dynamic cross-modal attention and calibrated predictive intervals — with measured satellite vegetation data tracked alongside as season context.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
          <button
            onClick={() => onNavigate('predict')}
            className="btn-primary w-full sm:w-auto"
          >
            <span>Predict Rice Yield</span>
            <ArrowRight aria-hidden="true" className="h-4 w-4" />
          </button>

          <button
            onClick={() => onNavigate('about')}
            className="btn-secondary w-full sm:w-auto"
          >
            <span>Learn About the Model</span>
          </button>
        </div>

        {/* Trust strip: the numbers a first-time visitor should see */}
        <div className="flex flex-wrap items-stretch justify-center gap-y-3 pt-4 text-center">
          {[
            ['25', 'districts served', ''],
            ['427', 'recorded panel records', ''],
            ['85.42', 'calibrated coverage', '%'],
            ['2024', 'recorded data through', ''],
          ].map(([num, label, suffix], i) => (
            <div key={label} className={`px-5 ${i > 0 ? 'border-l border-white/30' : ''}`}>
              <div className="font-display text-2xl sm:text-4xl text-sun-300" data-count={num} data-suffix={suffix}>{num}{suffix}</div>
              <div className="text-[11px] uppercase tracking-wider text-leaf-100/90 font-medium">{label}</div>
            </div>
          ))}
        </div>
        </div>
      </section>

      {/* Marquee ticker — animatic strip, existing facts only */}
      <div className="marquee" aria-hidden="true">
        <div className="marquee-track">
          {[0, 1].map((half) => (
            <span key={half} className="flex gap-10 pr-10">
              <span>25 Districts</span><span>Kharif 2026 Live</span><span>Calibrated Intervals</span>
              <span>Weather · Soil · History</span><span>NASA POWER Season Tracking</span><span>85.42% Coverage</span>
            </span>
          ))}
        </div>
      </div>

      {/* 4 Modality Cards */}
      <section className="space-y-6">
        <div className="text-center space-y-1">
          <h2 className="text-xl sm:text-2xl font-bold text-stone-900">Heterogeneous Input Modalities</h2>
          <p className="text-xs sm:text-sm text-stone-500">
            Four scientifically grounded environmental sources harmonized into unified panel records — the deployed model predicts from weather, soil and historical; satellite is measured season context.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {modalities.map((m, idx) => {
            const Icon = m.icon;
            return (
              <div
                key={idx}
                className="card card-hover p-5 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <div className="h-11 w-11 rounded-2xl bg-gradient-to-br from-leaf-500 to-brand-700 text-white shadow-md shadow-leaf-700/30 flex items-center justify-center">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="text-[11px] font-semibold text-leaf-800 bg-leaf-100 px-2.5 py-1 rounded-full">
                    {m.badge}
                  </span>
                </div>
                <div>
                  <h3 className="font-bold text-stone-900 text-base">{m.title}</h3>
                  <p className="text-xs text-stone-600 mt-1 leading-relaxed">{m.description}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works Section */}
      <section className="card p-6 sm:p-10 space-y-8 bg-gradient-to-br from-white to-leaf-50">
        <div className="text-center max-w-xl mx-auto space-y-1">
          <span className="eyebrow">Pipeline Flow</span>
          <h2 className="text-xl sm:text-2xl font-bold text-stone-900">How It Works</h2>
          <p className="text-xs sm:text-sm text-stone-500">
            End-to-end processing pipeline from environmental inputs to calibrated predictions.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6 relative">
          {steps.map((s, idx) => (
            <div key={idx} className="space-y-2 relative">
              <div className="text-2xl font-extrabold text-leaf-600 font-mono">{s.num}</div>
              <h3 className="text-sm font-bold text-stone-900">{s.title}</h3>
              <p className="text-xs text-stone-600 leading-relaxed">{s.desc}</p>
            </div>
          ))}
        </div>

        <div className="pt-4 border-t border-stone-100 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-stone-500">
          <span>Grounded in validated biophysical crop response functions (Peng et al., Lobell et al.).</span>
          <button
            onClick={() => onNavigate('predict')}
            className="text-emerald-700 font-semibold hover:underline flex items-center space-x-1"
          >
            <span>Open Prediction Studio</span>
            <ArrowRight aria-hidden="true" className="h-3.5 w-3.5" />
          </button>
        </div>
      </section>
    </div>
  );
}
