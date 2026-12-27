import React, { useEffect, useRef, useState } from 'react';

export default function Navbar({ activeTab, setActiveTab, healthInfo }) {
  const isLegacy = healthInfo?.status === 'healthy' && (!healthInfo.model_version || !healthInfo.model_backend);
  const isOnline = healthInfo?.status === 'healthy' && healthInfo.models_loaded === true && !isLegacy;
  const isChecking = healthInfo === null || healthInfo?.status === 'waking';

  // After ~4 s of checking, the backend is almost certainly cold-starting:
  // say so honestly instead of showing a bare "Connecting…" for minutes.
  const [slowCheck, setSlowCheck] = useState(false);
  const checkingSince = useRef(null);
  useEffect(() => {
    if (isChecking) {
      if (checkingSince.current === null) checkingSince.current = Date.now();
      const elapsed = Date.now() - checkingSince.current;
      if (elapsed >= 4000) {
        setSlowCheck(true);
        return;
      }
      const t = setTimeout(() => setSlowCheck(true), 4000 - elapsed);
      return () => clearTimeout(t);
    }
    checkingSince.current = null;
    setSlowCheck(false);
  }, [isChecking, healthInfo]);

  const navItems = [
    { id: 'home', label: 'Home' },
    { id: 'predict', label: 'Predict' },
    { id: 'advisory', label: 'Advisory' },
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'benchmark', label: 'Benchmarks' },
    { id: 'explain', label: 'Explainability' },
    { id: 'map', label: 'Map' },
    { id: 'about', label: 'About' },
  ];

  return (
    <header className="manga-nav sticky top-0 z-50">
      <div className="wrap-x">
        <div className="flex items-center justify-between h-16 gap-2">
          {/* Brand */}
          <button
            type="button"
            aria-label="ClimateRice-AI — go to Home"
            className="flex min-h-[44px] items-center space-x-2.5 cursor-pointer select-none shrink-0 min-w-0 rounded-lg"
            onClick={() => setActiveTab('home')}
          >
            <img
              src="/logo.svg"
              alt=""
              width="36"
              height="36"
              className="h-8 w-8 sm:h-9 sm:w-9 rounded-lg shadow-sm"
            />
            <div>
              <div className="flex items-center space-x-1.5">
                <span className="font-display text-lg sm:text-xl text-ink tracking-display uppercase">
                  ClimateRice<span className="text-leaf-700">-AI</span>
                </span>
                <span className="hidden lg:inline-flex items-center gap-1 text-[11px] bg-sun-400 text-ink border-2 border-ink font-mono font-bold px-1.5 py-0.5 rounded font-medium">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  Kharif 2026 · Live
                </span>
              </div>
            </div>
          </button>

          {/* Navigation Links (scrollable on smaller devices) */}
          <nav aria-label="Main" className="flex flex-1 items-center space-x-0.5 overflow-x-auto no-scrollbar py-1 min-w-0">
            {navItems.map((item) => {
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveTab(item.id)}
                  aria-current={active ? 'page' : undefined}
                  className="nav-link"
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* API Status Indicator with Cold-Start friendly state */}
          <div role="status" aria-live="polite" className="flex items-center space-x-2 text-xs shrink-0">
            {isChecking ? (
              <div className="flex items-center space-x-1.5 text-ink font-bold text-[11px] font-mono">
                <span className="h-2 w-2 rounded-full bg-amber-400 animate-pulse"></span>
                <span className="hidden sm:inline">{slowCheck ? 'Waking server… (~30–60 s)' : 'Connecting…'}</span>
              </div>
            ) : isLegacy ? (
              <div title="Backend is reachable but does not report the current model metadata. Redeploy the API." className="flex items-center space-x-1.5 text-amber-800 font-bold text-[11px] font-mono">
                <span aria-hidden="true" className="h-2 w-2 rounded-full bg-amber-500"></span>
                <span>API outdated</span>
              </div>
            ) : isOnline ? (
              <div className="flex items-center space-x-1.5 text-ink font-bold text-[11px] font-mono">
                <span className="h-2 w-2 rounded-full bg-emerald-600 ring-2 ring-emerald-100"></span>
                <span className="hidden min-[480px]:inline">API Online</span>
              </div>
            ) : (
              <div className="flex items-center space-x-1.5 text-rose-700 font-bold text-[11px] font-mono">
                <span className="h-2 w-2 rounded-full bg-rose-500 ring-2 ring-rose-100"></span>
                <span className="hidden min-[480px]:inline">API Offline</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
