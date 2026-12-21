import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import HomePage from './pages/HomePage';
import PredictPage from './pages/PredictPage';
import AdvisoryPage from './pages/AdvisoryPage';
import DashboardPage from './pages/DashboardPage';
import BenchmarkPage from './pages/BenchmarkPage';
import ExplainabilityPage from './pages/ExplainabilityPage';
import MapPage from './pages/MapPage';
import AboutPage from './pages/AboutPage';
import { checkHealth, getLocations } from './api/client';

export default function App() {
  const [activeTab, setActiveTab] = useState('home');
  const [healthInfo, setHealthInfo] = useState(null);
  const [locations, setLocations] = useState([]);
  // District handed from the Map's "Simulate in Yield Predictor" to Predict.
  // Consumed once: navigating anywhere else clears it, so a later plain
  // visit to Predict opens on the page default again.
  const [predictDistrict, setPredictDistrict] = useState(null);
  const goTo = (tab) => {
    if (tab !== 'predict') setPredictDistrict(null);
    setActiveTab(tab);
  };

  // Every page opens at the top — without this, the previous page's scroll
  // position carries over and the sticky header clips the new page's heading.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [activeTab]);

  // Animatic layer (design only): scroll-reveal panels + count-up numbers.
  useEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    // Observe cards/panels, NOT whole <section> containers: on desktop a
    // tall section is already intersecting at load, so it fired instantly
    // and nothing appeared to animate on scroll.
    const SEL = '#main-content .card, #main-content .manga-stat, #main-content .page-band';
    const els = document.querySelectorAll(SEL);
    if (reduced || !('IntersectionObserver' in window)) return;
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        e.target.classList.add('inview');
        e.target.querySelectorAll('[data-count]').forEach((n) => {
          const target = parseFloat(n.dataset.count);
          const suffix = n.dataset.suffix || '';
          const decimals = (n.dataset.count.split('.')[1] || '').length;
          const t0 = performance.now();
          const tick = (t) => {
            const p = Math.min(1, (t - t0) / 900);
            n.textContent = (target * (1 - Math.pow(1 - p, 3))).toFixed(decimals) + suffix;
            if (p < 1) requestAnimationFrame(tick);
          };
          requestAnimationFrame(tick);
        });
        io.unobserve(e.target);
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -18% 0px' });
    let n = 0;
    const watch = (el) => {
      if (el.classList.contains('reveal-init')) return;
      el.style.setProperty('--reveal-delay', `${(n++ % 4) * 120}ms`);
      el.classList.add('reveal-init');
      io.observe(el);
    };
    els.forEach(watch);
    const mo = new MutationObserver(() => {
      document.querySelectorAll(SEL).forEach(watch);
    });
    const main = document.getElementById('main-content');
    if (main) mo.observe(main, { childList: true, subtree: true });
    return () => { io.disconnect(); mo.disconnect(); };
  }, [activeTab]);

  useEffect(() => {
    // Initial health and location check
    const fetchStatus = () => {
      checkHealth().then((res) => setHealthInfo(res));
    };
    fetchStatus();
    getLocations().then((res) => {
      if (Array.isArray(res)) setLocations(res);
    });

    // Rapid initial retry for cloud cold-start (after 3 seconds)
    const initialRetry = setTimeout(fetchStatus, 3000);

    // Periodic health check every 15 seconds
    const interval = setInterval(fetchStatus, 15000);
    return () => {
      clearTimeout(initialRetry);
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="min-h-screen bg-paper text-ink flex flex-col font-sans">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[60] focus:rounded-lg focus:bg-brand-700 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>
      <Navbar activeTab={activeTab} setActiveTab={goTo} healthInfo={healthInfo} />

      <main id="main-content" className="flex-1 wrap-x py-6">
        {activeTab === 'home' && (
          <HomePage onNavigate={goTo} />
        )}
        {activeTab === 'predict' && (
          <PredictPage locations={locations} initialDistrict={predictDistrict} />
        )}
        {activeTab === 'advisory' && (
          <AdvisoryPage onNavigate={goTo} />
        )}
        {activeTab === 'dashboard' && (
          <DashboardPage />
        )}
        {activeTab === 'benchmark' && (
          <BenchmarkPage />
        )}
        {activeTab === 'explain' && (
          <ExplainabilityPage />
        )}
        {activeTab === 'map' && (
          <MapPage
            locations={locations}
            onSelectDistrict={(d) => {
              setPredictDistrict(d);
              goTo('predict');
            }}
          />
        )}
        {activeTab === 'about' && (
          <AboutPage onNavigate={goTo} />
        )}
      </main>

      <footer className="manga-footer py-8 text-center text-xs text-leaf-100 mt-auto">
        <div className="wrap-x space-y-2">
          <p className="font-display font-semibold text-white text-sm">
            ClimateRice-AI &bull; B.Tech CSE Final Year Capstone Project
          </p>
          <p className="text-leaf-100/90 max-w-xl mx-auto text-xs">
            Climate-Aware Rice Yield Prediction Using Weather, Soil, and Historical Agricultural Features.
          </p>
          <p className="text-[11px] text-leaf-200/70 pt-1">
            Engineered with PyTorch 2.6 &bull; XGBoost &bull; FastAPI &bull; SHAP &bull; React & Tailwind CSS
          </p>
          <p className="text-[10px] text-leaf-200/60">
            Hero photo: terrace rice fields by Jialiang Gao,{' '}
            <a className="underline" href="https://commons.wikimedia.org/wiki/File:Terrace_field_yunnan_china_denoised.jpg" target="_blank" rel="noreferrer">Wikimedia Commons</a>
            {' '}(CC BY-SA 3.0)
          </p>
        </div>
      </footer>
    </div>
  );
}
