import React, { useState } from 'react';
import { Mic, MessageCircleQuestion, Volume2, Send } from 'lucide-react';
import { startTalk, recognitionSupported, answerTextQuestion } from '../utils/talk';

// Talk panel — Phase 1 conversational voice for the Farmer Dashboard.
// Drop this component into DashboardPage.jsx, right under the existing
// "Listen / Bolkar chunein" voice bar. It needs no new dependency and no
// API key: talk.js parses the question against the dashboard data the page
// already has, and voice.js's browser speech reads the answer aloud.
//
// Props (all already exist in DashboardPage.jsx):
//   districts        — Object.keys(SEASON_ESTIMATES['2026'])
//   district, year   — currently selected district / season
//   data             — SEASON_ESTIMATES (the seasonEstimates.json object)
//   recordedActuals  — RECORDED_ACTUALS from the same file
//   voiceLang        — 'en-IN' | 'hi-IN' | 'te-IN' (mic listens in this lang)
//   onDistrictChange — setSelectedDistrict
//   onYearChange     — setSelectedYear
export default function TalkPanel({
  districts,
  district,
  year,
  data,
  recordedActuals,
  voiceLang,
  onDistrictChange,
  onYearChange,
}) {
  const [listening, setListening] = useState(false);
  const [heard, setHeard] = useState('');
  const [answer, setAnswer] = useState('');
  const [note, setNote] = useState('');
  const [typed, setTyped] = useState('');

  // Typed path — same parser and answers as the voice path, for anyone
  // without a microphone (or in a browser without speech recognition).
  const handleAsk = (e) => {
    e.preventDefault();
    const q = typed.trim();
    if (!q) return;
    const { parsed, answer: a } = answerTextQuestion(q, {
      districts,
      district,
      year,
      data,
      recordedActuals,
    });
    setHeard(q);
    setAnswer(a);
    setNote('');
    if (parsed.district !== district) onDistrictChange(parsed.district);
    if (parsed.year !== year) onYearChange(parsed.year);
  };

  const handleTalk = () => {
    if (listening) return;
    setListening(true);
    setNote('Listening… ask, e.g. "Krishna me is saal kitni paidavaar hogi?"');
    startTalk({
      districts,
      district,
      year,
      data,
      recordedActuals,
      voiceLang,
      onResult: ({ heard: h, parsed, answer: a }) => {
        setListening(false);
        setHeard(h);
        setAnswer(a);
        setNote('');
        if (parsed.district !== district) onDistrictChange(parsed.district);
        if (parsed.year !== year) onYearChange(parsed.year);
      },
      onError: (msg) => {
        setListening(false);
        setNote(msg);
      },
    });
  };

  return (
    <div className="card border-brand-200 p-4 space-y-2">
      <span className="eyebrow text-brand-900 flex items-center space-x-1.5">
        <MessageCircleQuestion aria-hidden="true" className="h-4 w-4" />
        <span>Talk to the dashboard — sawal puchein, jawab suniye</span>
      </span>
      <div className="flex flex-col sm:flex-row sm:items-center gap-3">
        <button
          type="button"
          onClick={handleTalk}
          disabled={!recognitionSupported() || listening}
          className="btn-primary text-xs"
        >
          <Mic aria-hidden="true" className="h-4 w-4" />
          <span>{listening ? 'Listening…' : '🎙️ Talk — bolkar puchein'}</span>
        </button>
        <span className="text-[11px] text-ink-muted">
          {note ||
            'Try: yield • barish • paani kab du? • keet ka khatra • 2024 me actual kitna tha? — English, Hindi ya Telugu me.'}
        </span>
      </div>
      <form onSubmit={handleAsk} className="flex items-center gap-2">
        <input
          type="text"
          name="question"
          autoComplete="off"
          aria-label="Type your question"
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          placeholder="Ya yahan likhkar puchein — e.g. Ludhiana me is saal kitni paidavaar hogi?"
          className="field flex-1 text-xs"
        />
        <button
          type="submit"
          className="btn-primary shrink-0 text-xs"
        >
          <Send aria-hidden="true" className="h-3.5 w-3.5" />
          <span>Puchein</span>
        </button>
      </form>
      <div aria-live="polite" className="space-y-2 empty:hidden">
        {heard && (
          <p className="text-xs text-ink-soft">
            <strong>You asked:</strong> “{heard}”
          </p>
        )}
        {answer && (
          <p className="text-xs text-ink bg-brand-50 border border-brand-100 rounded-lg p-2.5 flex items-start space-x-1.5">
            <Volume2 aria-hidden="true" className="h-3.5 w-3.5 shrink-0 mt-0.5 text-brand-700" />
            <span>{answer}</span>
          </p>
        )}
      </div>
    </div>
  );
}

// ---- one-line integration into DashboardPage.jsx ---------------------------
// 1. import TalkPanel from '../components/TalkPanel';   (or wherever you keep it)
//    import { recognitionSupported } from '../utils/talk';
// 2. Under the existing voice bar, add:
//      <TalkPanel
//        districts={districts}
//        district={selectedDistrict}
//        year={selectedYear}
//        data={SEASON_ESTIMATES}
//        recordedActuals={RECORDED_ACTUALS}
//        voiceLang={voiceLang}
//        onDistrictChange={setSelectedDistrict}
//        onYearChange={setSelectedYear}
//      />
// 3. No backend change, no new secret, no new dependency. Chrome works best;
//    speech recognition needs Chrome; spoken answers work in any browser
//    with speech synthesis. Design rule: "Answers come only from measured
//    dashboard data — no model, no key, no hallucinated number."
