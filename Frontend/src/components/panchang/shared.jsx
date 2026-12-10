// Shared look and pickers for the Panchang, Muhurat finder and Day guide pages
// (design: "Panchang & Muhurat screens" mock-ups; same palette as the customer app).
import React, { useState } from 'react';
import { Icon } from '@iconify/react';
import { Link } from 'react-router-dom';
import { fmtSpan } from './dayGuideRules';

export const CITIES = [
  ['New Delhi', 28.6139, 77.209],
  ['Mumbai', 19.076, 72.8777],
  ['Kolkata', 22.5726, 88.3639],
  ['Chennai', 13.0827, 80.2707],
  ['Bengaluru', 12.9716, 77.5946],
  ['Hyderabad', 17.385, 78.4867],
  ['Ahmedabad', 23.0225, 72.5714],
  ['Pune', 18.5204, 73.8567],
  ['Jaipur', 26.9124, 75.7873],
  ['Lucknow', 26.8467, 80.9462],
  ['Varanasi', 25.3176, 82.9739],
  ['Prayagraj', 25.4358, 81.8463],
  ['Ujjain', 23.1765, 75.7885],
  ['Haridwar', 29.9457, 78.1642],
  ['Jammu', 32.7266, 74.857],
  ['Srinagar', 34.0837, 74.7973],
  ['Amritsar', 31.634, 74.8723],
  ['Chandigarh', 30.7333, 76.7794],
  ['Ludhiana', 30.901, 75.8573],
  ['Dehradun', 30.3165, 78.0322],
  ['Shimla', 31.1048, 77.1734],
  ['Gurugram', 28.4595, 77.0266],
  ['Noida', 28.5355, 77.391],
  ['Agra', 27.1767, 78.0081],
  ['Kanpur', 26.4499, 80.3319],
  ['Patna', 25.5941, 85.1376],
  ['Ranchi', 23.3441, 85.3096],
  ['Bhubaneswar', 20.2961, 85.8245],
  ['Guwahati', 26.1445, 91.7362],
  ['Bhopal', 23.2599, 77.4126],
  ['Indore', 22.7196, 75.8577],
  ['Nagpur', 21.1458, 79.0882],
  ['Raipur', 21.2514, 81.6296],
  ['Surat', 21.1702, 72.8311],
  ['Vadodara', 22.3072, 73.1812],
  ['Nashik', 19.9975, 73.7898],
  ['Goa (Panaji)', 15.4909, 73.8278],
  ['Mangaluru', 12.9141, 74.856],
  ['Mysuru', 12.2958, 76.6394],
  ['Kochi', 9.9312, 76.2673],
  ['Thiruvananthapuram', 8.5241, 76.9366],
  ['Coimbatore', 11.0168, 76.9558],
  ['Madurai', 9.9252, 78.1198],
  ['Visakhapatnam', 17.6868, 83.2185],
  ['Vijayawada', 16.5062, 80.648],
  ['Tirupati', 13.6288, 79.4192],
].map(([name, lat, lng]) => ({ name: `${name}, India`, lat, lng, tz: 5.5 }));

export const PageShell = ({ title, back = '/', backLabel = 'Back', right, children }) => (
  <section className="min-h-screen pt-24 pb-16 px-4 bg-[#fffaf2] text-slate-900">
    <div className="max-w-5xl mx-auto">
      <div className="flex items-center gap-3 mb-4">
        <Link
          to={back}
          aria-label={backLabel}
          className="w-11 h-11 rounded-full flex items-center justify-center hover:bg-[#fff4e0] text-slate-900"
        >
          <Icon icon="ph:caret-left-bold" width="22" />
        </Link>
        <h1 className="text-2xl font-extrabold font-sans">{title}</h1>
        {right && <div className="ml-auto">{right}</div>}
      </div>
      {children}
    </div>
  </section>
);

export const Card = ({ title, subtitle, right, className = '', children }) => (
  <div className={`bg-white border border-[#fde9c8] rounded-[18px] p-4 ${className}`}>
    {(title || right) && (
      <div className="flex items-center justify-between gap-3">
        {title && <h2 className="text-base font-bold font-sans m-0">{title}</h2>}
        {right}
      </div>
    )}
    {subtitle && <div className="text-xs text-slate-500 mt-0.5">{subtitle}</div>}
    {children}
  </div>
);

export const Row = ({ label, value, sub, color }) => (
  <div className="flex justify-between items-baseline gap-3 py-2 border-b border-[#fde9c8] last:border-b-0 text-sm">
    <span className="text-slate-500 text-[13px] shrink-0 w-28">{label}</span>
    <span className="font-semibold text-right" style={color ? { color } : undefined}>
      {value}
      {sub && <span className="block text-slate-500 font-normal text-xs mt-0.5">{sub}</span>}
    </span>
  </div>
);

export const Pill = ({ children, bg = '#fff4e0', fg = '#b45309' }) => (
  <span className="text-[11px] font-bold rounded-full px-2.5 py-1 whitespace-nowrap" style={{ background: bg, color: fg }}>
    {children}
  </span>
);

export const Spinner = ({ text }) => (
  <div className="flex flex-col items-center gap-3 py-16 text-slate-600">
    <div className="w-9 h-9 border-4 border-amber-200 border-t-amber-600 rounded-full animate-spin" />
    {text && <div className="text-sm">{text}</div>}
  </div>
);

export const ErrorBox = ({ error, onRetry }) => (
  <Card className="text-center">
    <Icon icon="ph:cloud-slash" width="36" className="mx-auto text-slate-500" />
    <p className="text-slate-600 mt-2">{error}</p>
    {onRetry && (
      <button onClick={onRetry} className="mt-2 text-amber-700 font-semibold hover:underline">
        Try again
      </button>
    )}
  </Card>
);

export const GoldButton = ({ children, disabled, busy, onClick, type = 'button', className = '' }) => (
  <button
    type={type}
    onClick={onClick}
    disabled={disabled || busy}
    className={`w-full h-12 rounded-full bg-[#d97706] text-white font-bold text-[15px] hover:brightness-105 disabled:bg-slate-200 disabled:text-slate-500 transition ${className}`}
  >
    {busy ? 'Please wait…' : children}
  </button>
);

const Modal = ({ title, onClose, children }) => (
  <div className="fixed inset-0 z-[1000] bg-black/40 flex items-end sm:items-center justify-center p-0 sm:p-4" onClick={onClose}>
    <div
      role="dialog"
      aria-label={title}
      className="bg-white w-full sm:max-w-md rounded-t-3xl sm:rounded-3xl p-5 max-h-[85vh] overflow-y-auto"
      onClick={(e) => e.stopPropagation()}
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xl font-bold">{title}</h3>
        <button onClick={onClose} aria-label="Close" className="w-10 h-10 rounded-full hover:bg-slate-100 flex items-center justify-center">
          <Icon icon="ph:x-bold" />
        </button>
      </div>
      {children}
    </div>
  </div>
);

/** City list plus "use my location"; returns {name, lat, lng, tz}. */
export const PlaceModal = ({ onPick, onClose }) => {
  const [q, setQ] = useState('');
  const [locating, setLocating] = useState(false);
  const [err, setErr] = useState('');
  const list = CITIES.filter((c) => c.name.toLowerCase().includes(q.trim().toLowerCase()));

  const useMyLocation = () => {
    if (!navigator.geolocation) return setErr('Location is not available in this browser.');
    setLocating(true);
    setErr('');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        onPick({
          name: 'My location',
          lat: Math.round(pos.coords.latitude * 10000) / 10000,
          lng: Math.round(pos.coords.longitude * 10000) / 10000,
          tz: -new Date().getTimezoneOffset() / 60,
        });
      },
      () => {
        setLocating(false);
        setErr('Could not get your location. Please pick a city.');
      },
      { timeout: 15000 },
    );
  };

  return (
    <Modal title="Choose a place" onClose={onClose}>
      <button
        onClick={useMyLocation}
        disabled={locating}
        className="w-full flex items-center gap-2 px-3 py-3 rounded-xl bg-[#fff4e0] text-amber-800 font-semibold mb-3"
      >
        <Icon icon="ph:crosshair-bold" /> {locating ? 'Finding you…' : 'Use my current location'}
      </button>
      {err && <p className="text-sm text-red-600 mb-2">{err}</p>}
      <input
        autoFocus
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search a city"
        className="w-full border border-[#fcd9a5] bg-[#fffaf2] rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-amber-500"
      />
      <ul className="mt-2">
        {list.map((c) => (
          <li key={c.name}>
            <button onClick={() => onPick(c)} className="w-full text-left flex items-center gap-2 px-2 py-2.5 rounded-lg hover:bg-[#fffaf2]">
              <Icon icon="ph:map-pin" className="text-amber-600" /> {c.name}
            </button>
          </li>
        ))}
        {!list.length && <li className="text-sm text-slate-500 px-2 py-3">No match. Use your current location instead.</li>}
      </ul>
    </Modal>
  );
};

export const PlaceChip = ({ place, onClick }) => (
  <button
    onClick={onClick}
    className="inline-flex items-center gap-1.5 bg-white border border-[#fcd9a5] rounded-full px-3 py-2 text-sm font-semibold max-w-full"
  >
    <Icon icon="ph:map-pin" className="text-amber-600 shrink-0" />
    <span className="truncate">{place.name}</span>
    <Icon icon="ph:caret-down" className="text-slate-500 shrink-0" />
  </button>
);

/** Birth date, time and place (for Tara Bala, Chandra Bala, "Your day"). */
export const BirthModal = ({ initial, onSave, onClose }) => {
  const [date, setDate] = useState(initial?.date || '');
  const [time, setTime] = useState(initial?.time || '');
  const [place, setPlace] = useState(initial?.place || null);
  const [picking, setPicking] = useState(false);
  const today = new Date().toISOString().slice(0, 10);
  const ready = date && time && place;

  if (picking) {
    return (
      <PlaceModal
        onClose={() => setPicking(false)}
        onPick={(p) => {
          setPlace(p);
          setPicking(false);
        }}
      />
    );
  }
  const field = 'w-full border border-[#fcd9a5] bg-[#fffaf2] rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-amber-500';
  return (
    <Modal title="Your birth details" onClose={onClose}>
      <p className="text-sm text-slate-600 mb-3">Used for Tara Bala, Chandra Bala and "Your day". Saved in this browser only.</p>
      <label className="block text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Date of birth</label>
      <input type="date" max={today} value={date} onChange={(e) => setDate(e.target.value)} className={`${field} mb-3`} />
      <label className="block text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Time of birth</label>
      <input type="time" value={time} onChange={(e) => setTime(e.target.value)} className={`${field} mb-3`} />
      <label className="block text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Place of birth</label>
      <button onClick={() => setPicking(true)} className={`${field} text-left mb-4 ${place ? '' : 'text-amber-700'}`}>
        {place ? place.name : 'Choose a place'}
      </button>
      <GoldButton disabled={!ready} onClick={() => onSave({ date, time, place })}>
        Save
      </GoldButton>
    </Modal>
  );
};

/** One time window of a muhurat result (Best / Good / Use with care). */
export const WindowRow = ({ w, date }) => {
  const best = w.quality === 'Best';
  const care = w.quality === 'Use with care';
  const label = [w.quality, ...(w.goodPoints || []).slice(0, 1), ...(w.cautions || []).slice(0, 1)].join(' · ');
  return (
    <div
      className="flex justify-between items-center gap-2.5 px-3 py-2 rounded-xl text-sm mt-2"
      style={{ background: care ? '#fff7ed' : '#ecfdf5' }}
    >
      <span className="font-semibold whitespace-nowrap">{fmtSpan(w, date)}</span>
      <span
        className="text-[11px] font-bold rounded-full px-2 py-0.5 text-right"
        style={best ? { background: '#059669', color: '#fff' } : care ? { background: '#fed7aa', color: '#9a3412' } : { background: '#d1fae5', color: '#047857' }}
      >
        {label}
      </span>
    </div>
  );
};
