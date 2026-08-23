import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Icon } from '@iconify/react';
import { astroLabEngines } from '../services/api';

const ENGINES = [
    { key: 'planets', label: 'Planets (D1+D9)', icon: 'ph:planet-bold', fn: astroLabEngines.planets },
    { key: 'nakshatra', label: 'Nakshatra', icon: 'ph:star-bold', fn: astroLabEngines.nakshatra },
    { key: 'tithi', label: 'Tithi', icon: 'ph:moon-stars-bold', fn: astroLabEngines.tithi },
    { key: 'rashi', label: 'Rashi', icon: 'ph:circles-four-bold', fn: astroLabEngines.rashi },
    { key: 'combust', label: 'Combust', icon: 'ph:fire-bold', fn: astroLabEngines.combust },
    { key: 'aspects', label: 'Aspects', icon: 'ph:binoculars-bold', fn: astroLabEngines.aspects },
    { key: 'papKhatriYog', label: 'Pap Khatri Yog', icon: 'ph:spiral-bold', fn: astroLabEngines.papKhatriYog },
    { key: 'budhSpecial', label: 'Budh Special', icon: 'ph:planet-bold', fn: astroLabEngines.budhSpecial },
    { key: 'navansh', label: 'Navansh', icon: 'ph:diamond-bold', fn: astroLabEngines.navansh },
    { key: 'reversal', label: 'Reversal', icon: 'ph:arrows-clockwise-bold', fn: astroLabEngines.reversal },
    { key: 'sbc', label: 'SBC Chakra', icon: 'ph:squares-four-bold', fn: astroLabEngines.sbc },
    { key: 'sbcGrid', label: 'SBC Grid', icon: 'ph:table-bold', fn: astroLabEngines.sbcGrid },
    { key: 'rashiParivartan', label: 'Rashi Parivartan', icon: 'ph:arrow-bend-up-right-bold', fn: astroLabEngines.rashiParivartan },
    { key: 'sharParivartan', label: 'Shar Parivartan', icon: 'ph:globe-hemisphere-west-bold', fn: astroLabEngines.sharParivartan },
    { key: 'kpIntraday', label: 'KP Intraday', icon: 'ph:clock-bold', fn: astroLabEngines.kpIntraday },
    { key: 'dailyPrediction', label: 'Daily Prediction', icon: 'ph:chart-line-up-bold', fn: astroLabEngines.dailyPrediction },
    { key: 'hora', label: 'Hora', icon: 'ph:hourglass-medium-bold', fn: astroLabEngines.hora },
    { key: 'sector', label: 'Sector Analysis', icon: 'ph:chart-pie-slice-bold', fn: astroLabEngines.sector },
    { key: 'yearlyView', label: 'Yearly View', icon: 'ph:calendar-star-bold', fn: astroLabEngines.yearlyView },
];

const isPlainObject = (val) => val !== null && typeof val === 'object' && !Array.isArray(val);

const ISO_DATETIME_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;

// Safety net: any raw ISO-8601 datetime string from any engine renders human-readable
// instead of e.g. "2026-08-24T00:00:00+05:30".
const formatDisplayValue = (value) => {
    if (typeof value === 'string' && ISO_DATETIME_RE.test(value)) {
        const parsed = new Date(value);
        if (!isNaN(parsed.getTime())) {
            return parsed.toLocaleString('en-IN', {
                day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: true,
            });
        }
    }
    return value;
};

const ValueCell = ({ value }) => {
    if (typeof value === 'boolean') {
        return <span className={`font-bold ${value ? 'text-emerald-600' : 'text-slate-400'}`}>{String(value)}</span>;
    }
    if (typeof value === 'number') {
        return <span className={`font-bold ${value > 0 ? 'text-emerald-600' : value < 0 ? 'text-red-600' : 'text-slate-500'}`}>{value}</span>;
    }
    return <span className="text-slate-900 font-medium">{String(formatDisplayValue(value))}</span>;
};

// Flattens one level of nested plain objects (e.g. { a: 1, b: { c: 2 } } -> { a: 1, 'b.c': 2 })
// so table columns stay flat instead of nesting a sub-table inside a cell.
const flattenRow = (obj) => {
    const flat = {};
    Object.entries(obj).forEach(([key, value]) => {
        if (isPlainObject(value)) {
            Object.entries(value).forEach(([childKey, childValue]) => {
                flat[`${key}.${childKey}`] = childValue;
            });
        } else {
            flat[key] = value;
        }
    });
    return flat;
};

// Returns the shared column list if every row (excluding __-prefixed meta
// keys like __label/__rowClass) has exactly the same set of keys, otherwise
// null (data isn't uniform enough for a table).
const getUniformColumns = (rows) => {
    if (rows.length < 2) return null;
    const keysOf = (r) => Object.keys(r).filter((k) => !k.startsWith('__'));
    const columns = keysOf(rows[0]);
    const columnSet = new Set(columns);
    const uniform = rows.every((r) => {
        const keys = keysOf(r);
        return keys.length === columnSet.size && keys.every((k) => columnSet.has(k));
    });
    return uniform ? columns : null;
};

// Astrotech brand convention (already used for trend badges elsewhere):
// emerald = bullish/positive, red = bearish/negative, amber = brand accent
// for a "watch/hold" state, slate = neutral/unknown.
const NATURE_COLORS = {
    '+': 'bg-emerald-50 text-emerald-700 border-emerald-200',
    '-': 'bg-red-50 text-red-700 border-red-200',
};
const SIGNAL_COLORS = {
    'Buy': 'bg-emerald-50 text-emerald-700 border-emerald-200',
    'Strong Buy': 'bg-emerald-100 text-emerald-800 border-emerald-300',
    'Sell': 'bg-red-50 text-red-700 border-red-200',
    'Strong Sell': 'bg-red-100 text-red-800 border-red-300',
    'Hold': 'bg-amber-50 text-amber-700 border-amber-200',
};
const BADGE_COLUMNS = { Nature: NATURE_COLORS, Signal: SIGNAL_COLORS, Trend: NATURE_COLORS };

const Badge = ({ value, colorMap }) => (
    <span className={`inline-block px-2 py-0.5 rounded-full border text-[11px] font-bold ${colorMap[value] || 'bg-slate-50 text-slate-500 border-slate-200'}`}>
        {value}
    </span>
);

// SBC Grid-specific badge colors (Vedh Type / Hits Moon / Motion columns).
const VEDH_TYPE_COLORS = {
    'Shubh': 'bg-emerald-50 text-emerald-700 border-emerald-200',
    'Ashubh': 'bg-red-50 text-red-700 border-red-200',
    'Neutral': 'bg-slate-50 text-slate-500 border-slate-200',
};
const HITS_MOON_COLORS = {
    'Teji': 'bg-emerald-50 text-emerald-700 border-emerald-200',
    'Mandi': 'bg-red-50 text-red-700 border-red-200',
    'No': 'bg-slate-50 text-slate-400 border-slate-200',
    'Neutral': 'bg-slate-50 text-slate-500 border-slate-200',
};
const MOTION_COLORS = {
    'Fast (Vam)': 'bg-amber-50 text-amber-700 border-amber-200',
    'Retrograde': 'bg-red-50 text-red-700 border-red-200',
    'Normal (Samukh)': 'bg-slate-50 text-slate-600 border-slate-200',
    'Direct (3-dir)': 'bg-indigo-50 text-indigo-700 border-indigo-200',
};
const SBC_ROW_BADGE_COLORS = { 'Motion': MOTION_COLORS, 'Vedh Type': VEDH_TYPE_COLORS, 'Hits Moon': HITS_MOON_COLORS };

// Planet-as-column SBC grid (transposed vs. every other engine's table) —
// matches the layout reference SBC software uses: attributes down the left,
// one column per planet.
const SbcGridView = ({ data }) => {
    if (!data || !data.planets) return <DataView data={data} />;
    const planetNames = Object.keys(data.planets);
    const rowKeys = Object.keys(data.planets[planetNames[0]] || {});
    return (
        <div>
            {data.moon_nakshatra_name && (
                <div className="mb-3 text-xs text-slate-500">
                    Moon Nakshatra: <span className="font-bold text-slate-700">{data.moon_nakshatra_name}</span>
                </div>
            )}
            <div className="overflow-x-auto rounded-xl border border-slate-100">
                <table className="w-full text-xs border-collapse table-auto">
                    <thead>
                        <tr className="bg-slate-900 text-white">
                            <th className="px-2 py-1.5 text-left font-bold uppercase tracking-wide text-[10px] whitespace-nowrap sticky left-0 bg-slate-900">Attribute</th>
                            {planetNames.map((p) => (
                                <th key={p} className="px-2 py-1.5 text-left font-bold uppercase tracking-wide text-[10px] whitespace-nowrap">
                                    {p.charAt(0).toUpperCase() + p.slice(1)}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {rowKeys.map((rowKey, i) => {
                            const colorMap = SBC_ROW_BADGE_COLORS[rowKey];
                            return (
                                <tr key={rowKey} className={i % 2 === 0 ? 'bg-white' : 'bg-slate-50/60'}>
                                    <td className="px-2 py-1.5 border-t border-slate-100 font-bold text-slate-700 whitespace-nowrap sticky left-0 bg-inherit">
                                        {rowKey}
                                    </td>
                                    {planetNames.map((p) => {
                                        const value = data.planets[p][rowKey];
                                        return (
                                            <td key={p} className="px-2 py-1.5 border-t border-slate-100 whitespace-nowrap">
                                                {colorMap
                                                    ? <Badge value={value} colorMap={colorMap} />
                                                    : <span className="text-slate-900">{value === null || value === undefined ? '—' : String(value)}</span>}
                                            </td>
                                        );
                                    })}
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
        </div>
    );
};

const TableView = ({ rows, columns, hasLabelColumn }) => (
    <div className="overflow-x-auto rounded-xl border border-slate-100">
        <table className="w-full text-xs border-collapse table-auto">
            <thead>
                <tr className="bg-slate-900 text-white">
                    {hasLabelColumn && (
                        <th className="px-2 py-1.5 text-left font-bold uppercase tracking-wide text-[10px] whitespace-nowrap">Planet</th>
                    )}
                    {columns.map((col) => (
                        <th key={col} className="px-2 py-1.5 text-left font-bold uppercase tracking-wide text-[10px] whitespace-nowrap">
                            {col.replace(/_/g, ' ').replace(/\./g, ' ')}
                        </th>
                    ))}
                </tr>
            </thead>
            <tbody>
                {rows.map((row, i) => (
                    <tr
                        key={i}
                        title={row.__rowTitle}
                        className={row.__rowClass || (i % 2 === 0 ? 'bg-white' : 'bg-slate-50/60')}
                    >
                        {hasLabelColumn && (
                            <td className="px-2 py-1.5 border-t border-slate-100 font-bold text-slate-700 capitalize whitespace-nowrap">
                                {row.__label}
                            </td>
                        )}
                        {columns.map((col) => (
                            <td key={col} className="px-2 py-1.5 border-t border-slate-100 whitespace-nowrap">
                                {BADGE_COLUMNS[col]
                                    ? <Badge value={row[col]} colorMap={BADGE_COLUMNS[col]} />
                                    : <DataView data={row[col]} depth={2} />}
                            </td>
                        ))}
                    </tr>
                ))}
            </tbody>
        </table>
    </div>
);

const DataView = ({ data, depth = 0 }) => {
    if (data === null || data === undefined || data === '') {
        return <span className="text-slate-400 italic text-sm">—</span>;
    }

    if (Array.isArray(data)) {
        if (data.length === 0) return <span className="text-slate-400 italic text-sm">None</span>;
        if (data.every(isPlainObject)) {
            const flatRows = data.map(flattenRow);
            const columns = getUniformColumns(flatRows);
            if (columns) return <TableView rows={flatRows} columns={columns} hasLabelColumn={false} />;
        }
        return (
            <div className="space-y-2">
                {data.map((item, i) => (
                    <div key={i} className="rounded-xl border border-slate-100 bg-slate-50/60 p-3">
                        <DataView data={item} depth={depth + 1} />
                    </div>
                ))}
            </div>
        );
    }

    if (isPlainObject(data)) {
        // Object-of-objects with a uniform shape (e.g. per-planet results keyed
        // by planet name) reads far better as a table than stacked key/value rows.
        if (depth === 0) {
            const entries = Object.entries(data);
            if (entries.length > 1 && entries.every(([, v]) => isPlainObject(v))) {
                const flatRows = entries.map(([label, v]) => ({ __label: label, ...flattenRow(v) }));
                const columns = getUniformColumns(flatRows);
                if (columns) return <TableView rows={flatRows} columns={columns} hasLabelColumn={true} />;
            }
        }
        if (depth === 0) {
            // Wide values (arrays, especially — they usually become a table) get
            // the full row width instead of being squeezed next to a label column.
            return (
                <div className="divide-y divide-slate-100">
                    {Object.entries(data).map(([key, value]) => {
                        const isWide = Array.isArray(value);
                        return (
                            <div key={key} className="py-3">
                                {isWide ? (
                                    <div>
                                        <div className="font-bold text-slate-700 capitalize text-sm mb-2">{key.replace(/_/g, ' ')}</div>
                                        <DataView data={value} depth={depth + 1} />
                                    </div>
                                ) : (
                                    <div className="grid grid-cols-[minmax(0,1fr)] sm:grid-cols-[180px_minmax(0,1fr)] gap-1 sm:gap-4 items-start">
                                        <span className="font-bold text-slate-700 capitalize text-sm">{key.replace(/_/g, ' ')}</span>
                                        <span className="text-sm">
                                            {isPlainObject(value) ? <DataView data={value} depth={depth + 1} /> : <ValueCell value={value} />}
                                        </span>
                                    </div>
                                )}
                            </div>
                        );
                    })}
                </div>
            );
        }
        return (
            <div className="space-y-1.5">
                {Object.entries(data).map(([key, value]) => (
                    <div key={key} className="flex items-start justify-between gap-3 text-sm">
                        <span className="text-slate-500 capitalize flex-shrink-0">{key.replace(/_/g, ' ')}</span>
                        <span className="text-right">
                            {isPlainObject(value) || Array.isArray(value)
                                ? <DataView data={value} depth={depth + 1} />
                                : <ValueCell value={value} />}
                        </span>
                    </div>
                ))}
            </div>
        );
    }
    return <ValueCell value={data} />;
};

// The raw /debug/aspects-advanced payload has 24 fields per row, several of
// which duplicate each other (raw ISO "Start Time"/"End Time" vs the already
// human-readable "start_str"/"end_str"/"start_full"/"end_full", and separate
// "Planet 1"/"Planet 2" vs a single combined pair). Trim to what's actually
// useful to read and merge pairs into one column so the table fits the page.
// A retrograde, combust, or debilitated planet can flip the expected reading
// (per combust_engine.py's own rule: "combust + retrograde + neech -> result
// reverses"), so mark the specific planet(s) inline and flag the whole row.
const planetAfflictions = (a, suffix) => {
    const flags = [];
    if (a[`Retrograde ${suffix}`]) flags.push('R');
    if (a[`Combust ${suffix}`]) flags.push('C');
    if (a[`Debilitated ${suffix}`]) flags.push('D');
    return flags;
};

const planetLabel = (name, flags) => (flags.length ? `${name} (${flags.join(',')})` : name);

const cleanAspectsAdvanced = (result) => {
    if (!result || !Array.isArray(result.aspects)) return result;
    return {
        date: result.date,
        aspects: result.aspects.map((a) => {
            const flags1 = planetAfflictions(a, 1);
            const flags2 = planetAfflictions(a, 2);
            const afflicted = flags1.length > 0 || flags2.length > 0;
            const noteParts = [
                flags1.length ? `${a['Planet 1']}: ${flags1.map(f => ({ R: 'Retrograde', C: 'Combust', D: 'Debilitated' }[f])).join(', ')}` : null,
                flags2.length ? `${a['Planet 2']}: ${flags2.map(f => ({ R: 'Retrograde', C: 'Combust', D: 'Debilitated' }[f])).join(', ')}` : null,
            ].filter(Boolean);
            return {
                Start: a.start_str,
                End: a.end_str,
                'Duration (mins)': a['Duration (mins)'],
                Planets: `${planetLabel(a['Planet 1'], flags1)} ↔ ${planetLabel(a['Planet 2'], flags2)}`,
                Angle: a.Angle,
                Signs: `${a['Sign 1']} ↔ ${a['Sign 2']}`,
                Nakshatras: `${a['Nakshatra 1']} ↔ ${a['Nakshatra 2']}`,
                Nature: a.Nature,
                Victory: a.Victory || '—',
                Signal: a.Signal,
                __rowClass: afflicted ? 'bg-orange-50 border-l-4 border-l-orange-400' : undefined,
                __rowTitle: afflicted ? `May give a reversed result — ${noteParts.join('; ')}` : undefined,
            };
        }),
    };
};

// /debug/shar-parivartan/all-crossings returns every crossing for every
// tracked planet within the search window (not just each planet's single
// nearest one — a fast mover like the Moon crosses ~twice a month, so
// "nearest only" was hiding its second crossing even within the same
// displayed month). Flatten to a Planet/Date/Direction/Trend table, sorted
// chronologically, and highlight rows crossing today. Trend is shown as a
// +/- badge (Teji=+, Mandi=-) matching the Nature column style elsewhere,
// instead of spelling out "Teji"/"Mandi" or a "Teji -> Mandi" pair.
const cleanSharParivartan = (result) => {
    if (!result || !Array.isArray(result.crossings)) return result;
    return result.crossings.map((c) => {
        const resultingTrend = c.trend.split('→').pop().trim();
        return {
            Planet: c.planet.charAt(0).toUpperCase() + c.planet.slice(1),
            Date: c.cross_date,
            Direction: c.direction,
            Trend: resultingTrend === 'Teji' ? '+' : '-',
            __rowClass: c.today ? 'bg-emerald-50 border-l-4 border-l-emerald-400' : undefined,
            __rowTitle: c.today ? 'Shar Parivartan happens today' : undefined,
        };
    });
};

// ── Hourly Timeline (shared shell for Advanced Aspects + KP Intraday) ──
const LEGEND_SWATCH = (color, label) => (
    <span key={label} className="flex items-center gap-1.5"><span className={`w-3 h-3 rounded-sm ${color}`}></span> {label}</span>
);

const HourlyTimeline = ({ title, blocks, legend, badgeLabel }) => (
    <div className="mt-6">
        <div className="flex items-center gap-2 mb-3">
            <Icon icon="ph:clock-countdown-bold" className="text-amber-500 text-lg" />
            <h3 className="text-sm font-bold uppercase tracking-widest text-slate-500">{title}</h3>
        </div>
        <div className="flex rounded-xl overflow-hidden border border-slate-200">
            {blocks.map((b) => (
                <div
                    key={b.key}
                    title={b.tooltip}
                    className={`relative flex-1 border-r last:border-r-0 border-white/40 py-3 flex flex-col items-center justify-center ${b.tone}`}
                >
                    {b.badgeCount > 0 && (
                        <span className="absolute -top-1.5 -right-1 bg-slate-900 text-white text-[9px] font-bold rounded-full w-4 h-4 flex items-center justify-center ring-2 ring-white">
                            {b.badgeCount}
                        </span>
                    )}
                    <span className="text-[10px] font-bold">{b.label}</span>
                </div>
            ))}
        </div>
        <div className="flex flex-wrap items-center gap-5 mt-3 text-[11px] text-slate-500">
            {legend}
            <span className="flex items-center gap-1.5">
                <span className="bg-slate-900 text-white text-[9px] font-bold rounded-full w-3.5 h-3.5 flex items-center justify-center">N</span>
                {badgeLabel}
            </span>
        </div>
    </div>
);

// ── Advanced Aspects timeline ──
// Buckets every raw aspect into the hours it overlaps, picks the strongest
// active signal per hour (Strong Buy/Sell > Buy/Sell > Hold, tie-broken by
// shortest duration — a near-exact but all-day aspect between slow outer
// planets would otherwise win every single hour), and counts how many
// aspects newly begin in that hour.
const SIGNAL_RANK = { 'Strong Buy': 3, 'Strong Sell': 3, 'Buy': 2, 'Sell': 2, 'Hold': 1 };

const toMinutes = (hhmm) => {
    const [h, m] = hhmm.split(':').map(Number);
    return h * 60 + m;
};

const signalTone = (signal) => {
    if (!signal) return 'bg-slate-100 text-slate-300 border-slate-200';
    if (signal === 'Buy' || signal === 'Strong Buy') return 'bg-emerald-500 text-white border-emerald-600';
    if (signal === 'Sell' || signal === 'Strong Sell') return 'bg-red-500 text-white border-red-600';
    return 'bg-amber-400 text-white border-amber-500';
};

const buildHourlyTimeline = (rawAspects) => {
    const hours = Array.from({ length: 24 }, (_, h) => ({
        hour: h,
        label: `${String(h).padStart(2, '0')}:00`,
        top: null,
        count: 0,
        newCount: 0,
    }));

    rawAspects.forEach((a) => {
        const startMin = toMinutes(a.start_str);
        const endMin = Math.max(startMin + 1, toMinutes(a.end_str));
        const startHour = Math.floor(startMin / 60);
        const endHour = Math.min(23, Math.floor((endMin - 1) / 60));

        for (let h = startHour; h <= endHour; h++) {
            const bucket = hours[h];
            bucket.count += 1;
            if (h === startHour) bucket.newCount += 1;
            const rank = SIGNAL_RANK[a.Signal] ?? 1;
            const topRank = bucket.top ? (SIGNAL_RANK[bucket.top.Signal] ?? 1) : -1;
            const duration = a['Duration (mins)'];
            const topDuration = bucket.top ? bucket.top['Duration (mins)'] : Infinity;
            if (!bucket.top || rank > topRank || (rank === topRank && duration < topDuration)) {
                bucket.top = a;
            }
        }
    });

    return hours.map((bucket) => ({
        key: bucket.hour,
        label: bucket.label,
        tone: signalTone(bucket.top?.Signal),
        badgeCount: bucket.newCount,
        tooltip: bucket.top
            ? `${bucket.label} — ${bucket.top['Planet 1']} ↔ ${bucket.top['Planet 2']}: ${bucket.top.Signal} (${bucket.count} aspect${bucket.count > 1 ? 's' : ''} active)`
            : `${bucket.label} — no active aspects`,
    }));
};

const AspectsTimeline = ({ hours }) => (
    <HourlyTimeline
        title="Hourly Timeline"
        blocks={hours}
        badgeLabel="New aspects starting that hour"
        legend={[
            LEGEND_SWATCH('bg-emerald-500', 'Buy'),
            LEGEND_SWATCH('bg-red-500', 'Sell'),
            LEGEND_SWATCH('bg-amber-400', 'Hold'),
            LEGEND_SWATCH('bg-slate-100 border border-slate-200', 'No data'),
        ]}
    />
);

// ── KP Intraday timeline ──
// KP has no start/end ranges (each slot is an independent 5-min snapshot from
// 09:00-15:30), so "best per hour" instead picks the most-frequent, highest-
// ranked outcome among that hour's ~12 slots, and "new" becomes "how many
// times the outcome actually changed" within the hour — the moments a trader
// would notice the reading shift.
const KP_BULLISH = new Set(['Buy', 'Strong Buy', 'Sudden Positive Move', 'High Volatility Buy']);
const KP_BEARISH = new Set(['Sell', 'Strong Sell', 'Sudden Negative Move', 'High Volatility Sell']);
const KP_RANK = {
    'Strong Buy': 3, 'Strong Sell': 3, 'High Volatility Buy': 3, 'High Volatility Sell': 3,
    'Buy': 2, 'Sell': 2, 'Sudden Positive Move': 2, 'Sudden Negative Move': 2,
    'Trap Bears': 1, 'Trap Bulls': 1, 'Volatile': 1, 'Neutral': 0,
};

const kpTone = (outcome) => {
    if (!outcome) return 'bg-slate-100 text-slate-300 border-slate-200';
    if (KP_BULLISH.has(outcome)) return 'bg-emerald-500 text-white border-emerald-600';
    if (KP_BEARISH.has(outcome)) return 'bg-red-500 text-white border-red-600';
    return 'bg-amber-400 text-white border-amber-500';
};

const buildKpHourlyTimeline = (slots) => {
    const byHour = {};
    slots.forEach((s) => {
        const hour = parseInt(s.time.split(':')[0], 10);
        if (!byHour[hour]) byHour[hour] = { hour, tally: {}, changeCount: 0, total: 0 };
        byHour[hour].tally[s.outcome] = (byHour[hour].tally[s.outcome] || 0) + 1;
        byHour[hour].total += 1;
    });
    slots.forEach((s, i) => {
        if (i === 0 || s.outcome === slots[i - 1].outcome) return;
        const hour = parseInt(s.time.split(':')[0], 10);
        if (byHour[hour]) byHour[hour].changeCount += 1;
    });

    return Object.values(byHour).sort((a, b) => a.hour - b.hour).map((h) => {
        let best = null;
        Object.entries(h.tally).forEach(([outcome, count]) => {
            const rank = KP_RANK[outcome] ?? 0;
            const bestRank = best ? (KP_RANK[best.outcome] ?? 0) : -1;
            if (!best || rank > bestRank || (rank === bestRank && count > best.count)) {
                best = { outcome, count };
            }
        });
        const label = `${String(h.hour).padStart(2, '0')}:00`;
        return {
            key: h.hour,
            label,
            tone: kpTone(best?.outcome),
            badgeCount: h.changeCount,
            tooltip: best
                ? `${label} — most common outcome: ${best.outcome} (${best.count}/${h.total} slots, ${h.changeCount} change${h.changeCount === 1 ? '' : 's'})`
                : `${label} — no data`,
        };
    });
};

const KpTimeline = ({ hours }) => (
    <HourlyTimeline
        title="Hourly Timeline"
        blocks={hours}
        badgeLabel="Times the outcome changed that hour"
        legend={[
            LEGEND_SWATCH('bg-emerald-500', 'Bullish'),
            LEGEND_SWATCH('bg-red-500', 'Bearish'),
            LEGEND_SWATCH('bg-amber-400', 'Trap / Volatile / Neutral'),
        ]}
    />
);

const AstroLab = () => {
    const [activeKey, setActiveKey] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const [data, setData] = useState(null);
    const [timeline, setTimeline] = useState(null);
    const [aspectDate, setAspectDate] = useState(() => new Date().toISOString().slice(0, 10));

    const runEngine = async (key, fn) => {
        setActiveKey(key);
        setLoading(true);
        setError(null);
        setData(null);
        setTimeline(null);
        try {
            const result = await fn();
            setData(result);
        } catch (err) {
            setError(err.message || 'Failed to fetch engine output.');
        } finally {
            setLoading(false);
        }
    };

    const runAdvancedAspects = () => runEngine('aspectsAdvanced', async () => {
        const result = await astroLabEngines.aspectsAdvanced(aspectDate);
        if (result && Array.isArray(result.aspects)) {
            setTimeline(buildHourlyTimeline(result.aspects));
        }
        return cleanAspectsAdvanced(result);
    });

    const runKpIntraday = () => runEngine('kpIntraday', async () => {
        const result = await astroLabEngines.kpIntraday(aspectDate);
        if (result && Array.isArray(result.slots)) {
            setTimeline(buildKpHourlyTimeline(result.slots));
        }
        return result;
    });

    // Every engine now accepts the selected date (default: today). Advanced
    // Aspects and KP Intraday need extra post-processing (building the hourly
    // timeline) so they keep dedicated runners; every other engine just calls
    // its API function with the current date.
    const runForKey = (key) => {
        if (key === 'aspectsAdvanced') return runAdvancedAspects();
        if (key === 'kpIntraday') return runKpIntraday();
        const engine = ENGINES.find((e) => e.key === key);
        if (engine) return runEngine(engine.key, () => engine.fn(aspectDate));
    };

    const activeLabel = activeKey === 'aspectsAdvanced'
        ? 'Advanced Aspects'
        : ENGINES.find(e => e.key === activeKey)?.label;

    return (
        <div className="min-h-screen py-32 px-4 md:px-6 relative overflow-hidden bg-slate-50">
            <div className="absolute top-0 left-0 w-full h-full pointer-events-none">
                <div className="absolute top-[-10%] right-[-5%] w-[600px] h-[600px] bg-amber-200/20 rounded-full blur-[120px]"></div>
                <div className="absolute bottom-[-10%] left-[-10%] w-[500px] h-[500px] bg-indigo-200/20 rounded-full blur-[120px]"></div>
            </div>

            <motion.div
                className="w-full max-w-6xl mx-auto relative z-10"
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6 }}
            >
                <div className="text-center mb-10">
                    <div className="inline-flex items-center justify-center w-14 h-14 rounded-full bg-gradient-to-br from-amber-100 to-amber-200 text-amber-600 mb-5 shadow-inner">
                        <Icon icon="ph:flask-bold" className="text-2xl" />
                    </div>
                    <h1 className="text-3xl md:text-4xl font-serif font-black text-slate-900 mb-3 tracking-tight">Astro Lab</h1>
                    <p className="text-slate-500 text-sm max-w-xl mx-auto leading-relaxed">
                        Internal engine-testing tool — each button calls the real Astrotechengine module and shows its live output. Not a customer-facing feature.
                    </p>
                </div>

                {/* Engine Buttons */}
                <div className="bg-white/80 backdrop-blur-lg border border-slate-100 rounded-3xl p-5 md:p-6 shadow-lg shadow-slate-200/50 mb-6">
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        {ENGINES.map((engine) => (
                            <button
                                key={engine.key}
                                onClick={() => runForKey(engine.key)}
                                className={`flex items-center gap-2 px-3 py-3 rounded-xl text-xs font-bold uppercase tracking-wide transition-all duration-200 ${activeKey === engine.key
                                    ? 'bg-slate-900 text-white shadow-lg'
                                    : 'bg-slate-50 text-slate-600 hover:bg-amber-50 hover:text-amber-700 border border-slate-100'
                                    }`}
                            >
                                <Icon icon={engine.icon} className="text-base flex-shrink-0" />
                                <span className="text-left leading-tight">{engine.label}</span>
                            </button>
                        ))}
                    </div>

                    <div className="mt-4 pt-4 border-t border-slate-100 flex flex-wrap items-center gap-3">
                        <Icon icon="ph:calendar-blank-bold" className="text-amber-500 text-lg" />
                        <span className="text-xs font-bold uppercase tracking-widest text-slate-500">Date</span>
                        <input
                            type="date"
                            value={aspectDate}
                            onChange={(e) => setAspectDate(e.target.value)}
                            className="border border-slate-200 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500"
                        />
                        <button
                            onClick={() => runForKey(activeKey || 'aspectsAdvanced')}
                            className="px-4 py-1.5 rounded-lg text-xs font-bold uppercase tracking-wide transition-all bg-amber-500 text-white hover:bg-amber-600"
                        >
                            Refetch{activeLabel ? ` "${activeLabel}"` : ''}
                        </button>
                        <span className="text-[11px] text-slate-400">Every engine above uses this date when clicked</span>
                    </div>
                </div>

                {/* Output */}
                <div className="bg-white/80 backdrop-blur-lg border border-slate-100 rounded-3xl p-6 md:p-8 shadow-lg shadow-slate-200/50 min-h-[200px]">
                    {!activeKey && (
                        <div className="text-center py-12 text-slate-400 text-sm">
                            Click any engine above to fetch its live output.
                        </div>
                    )}
                    {activeKey && (
                        <>
                            <h2 className="text-lg font-serif font-bold text-slate-900 mb-4">{activeLabel}</h2>
                            {activeKey === 'sharParivartan' && (
                                <div className="flex items-start gap-2.5 mb-4 bg-amber-50 border-2 border-amber-300 rounded-lg px-4 py-3">
                                    <Icon icon="ph:warning-diamond-fill" className="text-amber-600 text-lg flex-shrink-0 mt-0.5" />
                                    <p className="text-sm font-bold text-amber-900 leading-snug">
                                        Disclaimer: Shar Parivartan carries the highest weightage of all signals — when active,
                                        it overrides most other factors and the prevailing trend is expected to continue. The
                                        trend highlighted in the table below is most likely to play out in that trading session
                                        if the crossing falls within market hours — otherwise, treat it as a caution for both
                                        adjoining trading days.
                                    </p>
                                </div>
                            )}
                            {loading && (
                                <div className="text-center py-12">
                                    <Icon icon="ph:spinner-gap-bold" className="text-3xl text-amber-500 animate-spin mx-auto" />
                                </div>
                            )}
                            {!loading && error && (
                                <div className="text-center py-8">
                                    <Icon icon="ph:warning-circle-fill" className="text-3xl text-red-400 mb-3 mx-auto" />
                                    <p className="text-slate-600 text-sm">{error}</p>
                                    <p className="text-slate-400 text-xs mt-2">Is Astrotechengine running on port 8001?</p>
                                </div>
                            )}
                            {!loading && !error && data && activeKey === 'aspectsAdvanced' && (
                                <div className="flex items-center gap-2 mb-3 text-[11px] text-slate-500 bg-orange-50 border border-orange-100 rounded-lg px-3 py-2">
                                    <Icon icon="ph:warning-fill" className="text-orange-500 text-sm flex-shrink-0" />
                                    <span>
                                        Rows highlighted in <span className="font-bold text-orange-700">orange</span> involve a{' '}
                                        <span className="font-bold">R</span>etrograde, <span className="font-bold">C</span>ombust,
                                        or <span className="font-bold">D</span>ebilitated planet — these can reverse the expected result. Hover a row for details.
                                    </span>
                                </div>
                            )}
                            {!loading && !error && data && activeKey === 'sharParivartan' && (() => {
                                const today = (data.crossings || [])
                                    .filter((c) => c.today)
                                    .map((c) => c.planet.charAt(0).toUpperCase() + c.planet.slice(1));
                                return today.length > 0 ? (
                                    <div className="flex items-center gap-2 mb-3 text-sm font-bold text-emerald-700 bg-emerald-50 border border-emerald-100 rounded-lg px-3 py-2">
                                        <Icon icon="ph:star-four-fill" className="text-emerald-500 text-base flex-shrink-0" />
                                        <span>Shar Parivartan today: {today.join(', ')}</span>
                                    </div>
                                ) : (
                                    <div className="flex items-center gap-2 mb-3 text-sm font-bold text-slate-600 bg-slate-50 border border-slate-100 rounded-lg px-3 py-2">
                                        <Icon icon="ph:info-fill" className="text-slate-400 text-base flex-shrink-0" />
                                        <span>No planet crosses the celestial equator (Shar Parivartan) today.</span>
                                    </div>
                                );
                            })()}
                            {!loading && !error && data && activeKey === 'sharParivartan' && (
                                <DataView data={cleanSharParivartan(data)} />
                            )}
                            {!loading && !error && data && activeKey === 'sbcGrid' && <SbcGridView data={data} />}
                            {!loading && !error && data && activeKey !== 'sharParivartan' && activeKey !== 'sbcGrid' && <DataView data={data} />}
                            {!loading && !error && timeline && activeKey === 'aspectsAdvanced' && <AspectsTimeline hours={timeline} />}
                            {!loading && !error && timeline && activeKey === 'kpIntraday' && <KpTimeline hours={timeline} />}
                        </>
                    )}
                </div>
            </motion.div>
        </div>
    );
};

export default AstroLab;
