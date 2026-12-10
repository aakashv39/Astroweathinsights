import React, { useEffect, useRef, useState } from 'react';
import { Icon } from '@iconify/react';
import { motion } from 'framer-motion';
import { searchPlace } from '../services/api';

/**
 * Birth details + delivery email for a paid report.
 * product: 'bnn_report' | 'varshphal_report'
 * onSubmit({ birthDetails, email }) — birthDetails is already in the shape the
 * backend expects for that product.
 */

const TZ_OPTIONS = [
    { label: 'India (IST, UTC+5:30)', value: 5.5 },
    { label: 'Nepal (UTC+5:45)', value: 5.75 },
    { label: 'UAE (UTC+4)', value: 4 },
    { label: 'UK (UTC+0)', value: 0 },
    { label: 'US Eastern (UTC−5)', value: -5 },
    { label: 'US Pacific (UTC−8)', value: -8 },
    { label: 'Singapore (UTC+8)', value: 8 },
    { label: 'Australia East (UTC+10)', value: 10 },
];

const offsetToString = (hours) => {
    const sign = hours < 0 ? '-' : '+';
    const abs = Math.abs(hours);
    const h = Math.floor(abs);
    const m = Math.round((abs - h) * 60);
    return `${sign}${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
};

const inputCls = 'w-full border border-slate-200 rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-amber-500';
const labelCls = 'block text-xs font-bold text-slate-500 mb-1.5 uppercase tracking-widest';

const ReportCheckoutModal = ({ open, product, title, price, defaultEmail = '', onClose, onSubmit }) => {
    const [form, setForm] = useState({
        client_name: '', birth_date: '', birth_time: '', place: '', lat: '', lon: '',
        tz: 5.5, target_year: String(new Date().getFullYear()), email: defaultEmail,
    });
    const [results, setResults] = useState([]);
    const [searching, setSearching] = useState(false);
    const [searchError, setSearchError] = useState('');
    const [showManual, setShowManual] = useState(false);
    const [error, setError] = useState('');
    const placeChosen = useRef(false);

    useEffect(() => {
        if (open) setForm(f => ({ ...f, email: f.email || defaultEmail }));
    }, [open, defaultEmail]);

    // Debounced place search.
    useEffect(() => {
        if (placeChosen.current) { placeChosen.current = false; return; }
        const q = form.place.trim();
        if (q.length < 3) { setResults([]); return; }
        const t = setTimeout(async () => {
            setSearching(true);
            setSearchError('');
            try {
                setResults(await searchPlace(q));
            } catch (err) {
                setSearchError(err.message);
                setShowManual(true);
            } finally {
                setSearching(false);
            }
        }, 450);
        return () => clearTimeout(t);
    }, [form.place]);

    if (!open) return null;

    const set = (name, value) => setForm(f => ({ ...f, [name]: value }));
    const onChange = (e) => set(e.target.name, e.target.value);

    const choosePlace = (p) => {
        placeChosen.current = true;
        setForm(f => ({ ...f, place: p.name, lat: String(p.lat), lon: String(p.lon) }));
        setResults([]);
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        setError('');
        const lat = parseFloat(form.lat);
        const lon = parseFloat(form.lon);
        if (Number.isNaN(lat) || Number.isNaN(lon)) {
            setError('Please pick your birth place from the list (or enter latitude/longitude).');
            return;
        }
        const [year, month, day] = form.birth_date.split('-').map(Number);
        const [hour, minute] = form.birth_time.split(':').map(Number);
        const tz = Number(form.tz);
        const placeName = form.place.split(',').slice(0, 3).join(',').trim() || null;

        const birthDetails = product === 'bnn_report'
            ? {
                client_name: form.client_name.trim(), year, month, day, hour, minute,
                timezone_offset: tz, latitude: lat, longitude: lon, place_name: placeName,
            }
            : {
                client_name: form.client_name.trim(), birth_date: form.birth_date, birth_time: form.birth_time,
                lat, lon, timezone: offsetToString(tz), target_year: parseInt(form.target_year, 10),
            };
        onSubmit({ birthDetails, email: form.email.trim() });
    };

    return (
        <div className="fixed inset-0 z-[300] flex items-center justify-center bg-slate-900/60 backdrop-blur-sm px-4 py-6 overflow-y-auto">
            <motion.div
                initial={{ opacity: 0, y: 20, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                className="w-full max-w-lg bg-white rounded-3xl shadow-2xl p-6 sm:p-8 relative my-auto"
            >
                <button onClick={onClose} aria-label="Close" className="absolute top-5 right-5 text-slate-400 hover:text-slate-700 transition-colors">
                    <Icon icon="ph:x-bold" className="text-xl" />
                </button>
                <h3 className="text-2xl font-serif font-bold text-slate-900 mb-1">{title}</h3>
                <p className="text-sm text-slate-500 mb-6">
                    Enter the birth details. Your report is generated right after payment and emailed to you as a PDF.
                </p>

                {error && (
                    <div className="flex items-center gap-2 text-red-600 text-sm mb-4 bg-red-50 p-3 rounded-lg border border-red-200">
                        <Icon icon="ph:warning-circle-fill" className="text-xl flex-shrink-0" />
                        <span>{error}</span>
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className={labelCls}>Full Name</label>
                        <input type="text" name="client_name" required maxLength={100} value={form.client_name}
                            onChange={onChange} className={inputCls} placeholder="Arjun Sharma" />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className={labelCls}>Birth Date</label>
                            <input type="date" name="birth_date" required value={form.birth_date} onChange={onChange}
                                min="1900-01-01" max={new Date().toISOString().slice(0, 10)} className={inputCls} />
                        </div>
                        <div>
                            <label className={labelCls}>Birth Time</label>
                            <input type="time" name="birth_time" required value={form.birth_time} onChange={onChange} className={inputCls} />
                        </div>
                    </div>

                    <div className="relative">
                        <label className={labelCls}>Birth Place</label>
                        <div className="relative">
                            <input type="text" name="place" required value={form.place} autoComplete="off"
                                onChange={(e) => { onChange(e); set('lat', ''); set('lon', ''); }}
                                className={`${inputCls} pr-10`} placeholder="Start typing a city, e.g. Jammu" />
                            <Icon icon={searching ? 'ph:circle-notch-bold' : form.lat ? 'ph:check-circle-fill' : 'ph:map-pin'}
                                className={`absolute right-3 top-1/2 -translate-y-1/2 text-lg ${searching ? 'animate-spin text-amber-500' : form.lat ? 'text-emerald-500' : 'text-slate-400'}`} />
                        </div>
                        {results.length > 0 && (
                            <ul className="absolute z-10 left-0 right-0 mt-1 bg-white border border-slate-200 rounded-xl shadow-xl max-h-56 overflow-y-auto">
                                {results.map((p, i) => (
                                    <li key={i}>
                                        <button type="button" onClick={() => choosePlace(p)}
                                            className="w-full text-left px-4 py-2.5 text-sm text-slate-700 hover:bg-amber-50">
                                            {p.name}
                                        </button>
                                    </li>
                                ))}
                            </ul>
                        )}
                        {searchError && <p className="text-xs text-red-500 mt-1">{searchError}</p>}
                        <button type="button" onClick={() => setShowManual(s => !s)} className="text-xs text-amber-700 font-semibold mt-1.5 hover:underline">
                            {showManual ? 'Hide coordinates' : 'Enter coordinates manually'}
                        </button>
                    </div>

                    {showManual && (
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className={labelCls}>Latitude</label>
                                <input type="number" step="any" min="-90" max="90" name="lat" value={form.lat} onChange={onChange} className={inputCls} placeholder="32.7266" />
                            </div>
                            <div>
                                <label className={labelCls}>Longitude</label>
                                <input type="number" step="any" min="-180" max="180" name="lon" value={form.lon} onChange={onChange} className={inputCls} placeholder="74.8570" />
                            </div>
                        </div>
                    )}

                    <div className={product === 'varshphal_report' ? 'grid grid-cols-2 gap-4' : ''}>
                        <div>
                            <label className={labelCls}>Time Zone at Birth</label>
                            <select name="tz" value={form.tz} onChange={onChange} className={inputCls}>
                                {TZ_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                            </select>
                        </div>
                        {product === 'varshphal_report' && (
                            <div>
                                <label className={labelCls}>Report Year</label>
                                <input type="number" name="target_year" required min="1900" max="2100" value={form.target_year} onChange={onChange} className={inputCls} />
                            </div>
                        )}
                    </div>

                    <div>
                        <label className={labelCls}>Email for the Report</label>
                        <input type="email" name="email" required value={form.email} onChange={onChange}
                            autoComplete="email" className={inputCls} placeholder="you@example.com" />
                    </div>

                    <button type="submit" className="w-full mt-2 bg-slate-900 text-white font-bold py-4 rounded-xl hover:bg-slate-800 transition-all flex items-center justify-center gap-2">
                        <span>Pay ₹{price.toLocaleString()} & Get Report</span>
                        <Icon icon="ph:arrow-right-bold" />
                    </button>
                </form>
            </motion.div>
        </div>
    );
};

export default ReportCheckoutModal;
