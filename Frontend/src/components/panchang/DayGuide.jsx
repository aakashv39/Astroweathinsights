// Day guide: yesterday / today / tomorrow at a place - warnings, times to avoid,
// best muhurat and what to do, as per the Panchang & Muhurat notes.
// Design: "Day guide" board of the Panchang & Muhurat mock-ups.
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { getMuhuratCategories, getPanchangDay, loadPlace, savePlace, searchMuhurat } from '../../services/panchangService';
import { COLORS, TONE, addDays, buildGuide, dayPlan, fmtOn, fmtSpan, hmText, niceDate, noWindowReason, nowStatus, timesOfDay, ymd } from './dayGuideRules';
import { Card, ErrorBox, PageShell, Pill, PlaceModal, Row, Spinner, WindowRow } from './shared';

const LABELS = ['Yesterday', 'Today', 'Tomorrow'];

const DEFAULT_ACTIVITY = { category: 'growth_beginning_auspicious', subcategory: 'general_auspicious_work', label: 'General auspicious work' };

const KIND = {
  avoid: { label: 'Avoid', icon: '✕', bar: '#ef4444', bg: '#fef2f2', border: '#fecaca', fg: '#b91c1c' },
  good: { label: 'Good', icon: '✓', bar: '#34d399', bg: '#ecfdf5', border: '#a7f3d0', fg: '#047857' },
  best: { label: 'Best', icon: '★', bar: '#059669', bg: '#d1fae5', border: '#6ee7b7', fg: '#065f46' },
  okay: { label: 'Routine only', icon: '•', bar: '#fbbf24', bg: '#fffbeb', border: '#fde68a', fg: '#b45309' },
};
const blockText = (b) => {
  if (b.kind === 'avoid') return b.names.join(', ');
  if (b.kind === 'best') return 'Abhijit muhurta: best for important work';
  if (b.kind === 'okay') return `${b.abhijit ? 'Abhijit muhurta, but ' : ''}${b.names.join(', ')} runs: no new or important work`;
  return 'Free of kaal and bad muhurtas';
};

/** The day as one list in time order: avoid / good / best blocks, with a "now" line for today. */
const DayPlanView = ({ day, dateYmd, isToday }) => {
  const [showAll, setShowAll] = useState(false);
  const plan = useMemo(() => dayPlan(day), [day]);
  const times = useMemo(() => timesOfDay(day), [day]);
  const now = new Date();
  const nowMin = now.getHours() * 60 + now.getMinutes();
  const status = isToday ? nowStatus(plan, nowMin) : null;
  const span = plan.set - plan.rise;
  const nowLeft = isToday && nowMin >= plan.rise && nowMin <= plan.set ? ((nowMin - plan.rise) / span) * 100 : null;
  const ST = status && (KIND[status.kind] || { bg: '#f1f5f9', border: '#e2e8f0', fg: '#334155' });

  return (
    <div className="mt-3">
      {status && (
        <div className="rounded-xl border px-3.5 py-2.5 mb-3 text-[14px] leading-snug" style={{ background: ST.bg, borderColor: ST.border, color: ST.fg }}>
          <b>Now {hmText(nowMin)}</b> · {status.text}
          {status.next && <span className="block text-slate-700 text-[13px] mt-0.5">{status.next}</span>}
        </div>
      )}

      <div className="relative h-3 rounded-full overflow-hidden flex" aria-hidden="true">
        {plan.blocks.map((b, i) => (
          <div key={i} style={{ width: `${((b.b - b.a) / span) * 100}%`, background: KIND[b.kind].bar }} />
        ))}
        {nowLeft != null && <div className="absolute -top-0.5 -bottom-0.5 w-1 bg-slate-900 rounded" style={{ left: `calc(${nowLeft}% - 2px)` }} />}
      </div>

      <ol className="mt-3 grid gap-1.5">
        {plan.blocks.map((b, i) => {
          const K = KIND[b.kind];
          const past = isToday && nowMin >= b.b;
          return (
            <li key={i} className={`flex items-center gap-3 rounded-xl border px-3 py-2 ${past ? 'opacity-45' : ''}`} style={{ background: K.bg, borderColor: K.border }}>
              <span className="w-[150px] shrink-0 text-[14px] font-semibold text-slate-900 tabular-nums">
                {hmText(b.a)} – {hmText(b.b)}
              </span>
              <span className="shrink-0 text-[12px] font-bold px-2 py-0.5 rounded-full text-white" style={{ background: K.fg }}>
                {K.icon} {K.label}
              </span>
              <span className="text-[13px] text-slate-700 min-w-0">
                {blockText(b)}
              </span>
            </li>
          );
        })}
      </ol>

      {plan.night.length > 0 && (
        <p className="text-[12px] text-slate-500 mt-3">
          <b className="text-slate-600">After sunset, avoid:</b> {plan.night.map((t) => `${t.k} ${fmtSpan(t, dateYmd)}`).join(' · ')}
        </p>
      )}

      <button type="button" onClick={() => setShowAll((v) => !v)} className="text-[12px] text-[#c2410c] font-semibold mt-2.5">
        {showAll ? 'Hide all periods' : 'Show all periods'}
      </button>
      {showAll && (
        <div className="mt-1 md:columns-2 md:gap-8">
          {times.map((t, i) => (
            <div key={i} className="break-inside-avoid">
              <Row label={t.k} value={fmtSpan(t, dateYmd)} sub={t.note} color={COLORS[t.color]} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const DayGuide = () => {
  const [place, setPlace] = useState(loadPlace);
  const [base, setBase] = useState(() => new Date());
  const [idx, setIdx] = useState(1);
  const [day, setDay] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [activity, setActivity] = useState(DEFAULT_ACTIVITY);
  const [categories, setCategories] = useState([]);
  const [best, setBest] = useState({ loading: false, result: null, error: '' });
  const [modal, setModal] = useState(null);
  const dateInput = useRef(null);

  const dates = useMemo(() => [-1, 0, 1].map((n) => addDays(base, n)), [base]);
  const date = dates[idx];
  const dateYmd = ymd(date);
  const baseIsToday = ymd(base) === ymd(new Date());
  const labels = baseIsToday ? LABELS : dates.map((x) => x.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }));

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setDay(await getPanchangDay(place, dateYmd));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [place, dateYmd]);

  useEffect(() => {
    load();
    // Warm the neighbouring days so switching is instant.
    dates.forEach((x) => getPanchangDay(place, ymd(x)).catch(() => {}));
  }, [load, dates, place]);

  useEffect(() => {
    getMuhuratCategories().then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    let live = true;
    setBest({ loading: true, result: null, error: '' });
    searchMuhurat({ place, category: activity.category, subcategory: activity.subcategory, dateFrom: dateYmd, dateTo: dateYmd, maxResults: 1 })
      .then((r) => live && setBest({ loading: false, result: r.results[0] || null, error: '' }))
      .catch((e) => live && setBest({ loading: false, result: null, error: e.message }));
    return () => {
      live = false;
    };
  }, [place, dateYmd, activity]);

  const guide = useMemo(() => (day ? buildGuide(day) : null), [day]);

  const activityOptions = categories.flatMap((c) =>
    (c.subcategories || []).map((s) => ({ category: c.id, subcategory: s.id, label: s.display_name, group: c.display_name })),
  );

  return (
    <PageShell title="Day guide" back="/panchang/today">
      <div className="max-w-3xl mx-auto">
        <div className="flex gap-2 bg-white border border-[#fde9c8] rounded-full p-1.5">
          {labels.map((label, i) => (
            <button
              key={label}
              onClick={() => setIdx(i)}
              className={`flex-1 h-11 rounded-full text-sm font-bold transition ${i === idx ? 'bg-[#d97706] text-white' : 'text-amber-700 hover:bg-[#fff4e0]'}`}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="text-center text-xs text-slate-500 mt-2">
          {place.name} ·{' '}
          <button onClick={() => dateInput.current?.showPicker?.()} className="text-amber-700 font-semibold hover:underline">
            pick another date
          </button>{' '}
          or{' '}
          <button onClick={() => setModal('place')} className="text-amber-700 font-semibold hover:underline">
            place
          </button>
          {!baseIsToday && (
            <>
              {' · '}
              <button
                onClick={() => {
                  setBase(new Date());
                  setIdx(1);
                }}
                className="text-amber-700 font-semibold hover:underline"
              >
                back to today
              </button>
            </>
          )}
          <input
            ref={dateInput}
            type="date"
            className="sr-only"
            tabIndex={-1}
            aria-hidden="true"
            value={ymd(base)}
            onChange={(e) => {
              if (!e.target.value) return;
              setBase(new Date(`${e.target.value}T12:00:00`));
              setIdx(1);
            }}
          />
        </div>

        {loading && <Spinner text="Reading the day…" />}
        {!loading && error && (
          <div className="mt-4">
            <ErrorBox error={error} onRetry={load} />
          </div>
        )}

        {!loading && !error && day && guide && (
          <>
            <div className="mt-3 rounded-[18px] p-5 bg-[#b45309] text-white">
              <div className="text-xs tracking-[.08em] uppercase opacity-85">{niceDate(date)}</div>
              <div className="text-2xl font-extrabold mt-1.5">
                {day.paksha} {day.tithi}
              </div>
              <div className="text-[13px] mt-1.5 leading-normal opacity-95">
                {[day.lunarMonth || day.hinduMonth, day.ritu && `${day.ritu} ritu`, day.ayana, day.samvat && `Samvat ${day.samvat}`].filter(Boolean).join(' · ')}
              </div>
              <div className="flex gap-2.5 mt-3.5">
                {[
                  ['Sunrise', fmtOn(day.sunrise, dateYmd)],
                  ['Sunset', fmtOn(day.sunset, dateYmd)],
                  ['Day lord', day.weekdayLord || '–'],
                ].map(([k, v]) => (
                  <div key={k} className="flex-1 bg-white/15 rounded-xl px-3 py-2">
                    <div className="text-[11px] opacity-85">{k}</div>
                    <div className="font-bold">{v}</div>
                  </div>
                ))}
              </div>
            </div>

            {guide.flags.length > 0 && (
              <div className="mt-3 flex flex-col gap-2">
                {guide.flags.map((f, i) => (
                  <div key={i} className="rounded-[14px] px-3 py-2.5 text-[13px] leading-snug" style={{ background: TONE[f.tone].bg, color: TONE[f.tone].fg }}>
                    <b>{f.title}</b> · {f.text}
                  </div>
                ))}
              </div>
            )}

            <div className="grid md:grid-cols-2 gap-3.5 mt-3.5">
              <Card title="Your day, hour by hour" subtitle={`Sunrise ${fmtOn(day.sunrise, dateYmd)} to sunset ${fmtOn(day.sunset, dateYmd)}`} className="md:col-span-2">
                <DayPlanView day={day} dateYmd={dateYmd} isToday={dateYmd === ymd(new Date())} />
              </Card>

              <Card title="Best muhurat" className="md:col-span-2">
                <div className="text-xs text-slate-500 mt-0.5 flex flex-wrap items-center gap-1">
                  For
                  <select
                    value={`${activity.category}|${activity.subcategory}`}
                    onChange={(e) => {
                      const o = activityOptions.find((x) => `${x.category}|${x.subcategory}` === e.target.value);
                      if (o) setActivity(o);
                    }}
                    className="border border-[#fcd9a5] rounded-lg px-2 py-1 bg-white text-slate-800 text-xs max-w-full"
                    aria-label="Activity"
                  >
                    {!activityOptions.length && <option value={`${activity.category}|${activity.subcategory}`}>{activity.label}</option>}
                    {categories.map((c) => (
                      <optgroup key={c.id} label={c.display_name}>
                        {(c.subcategories || []).map((s) => (
                          <option key={s.id} value={`${c.id}|${s.id}`}>
                            {s.display_name}
                          </option>
                        ))}
                      </optgroup>
                    ))}
                  </select>
                </div>
                {best.loading && <p className="text-sm text-slate-500 mt-3">Checking the day…</p>}
                {best.error && <p className="text-sm text-red-600 mt-3">{best.error}</p>}
                {!best.loading && !best.error && best.result?.windows?.length > 0 && (
                  <>
                    <div className="flex items-center gap-2 mt-2.5">
                      <Pill bg="#d1fae5" fg="#047857">
                        {best.result.grade} · {best.result.score}
                      </Pill>
                    </div>
                    {best.result.windows.map((w, i) => (
                      <WindowRow key={i} w={w} date={dateYmd} />
                    ))}
                  </>
                )}
                {!best.loading && !best.error && !best.result?.windows?.length && (
                  <div className="mt-2.5 bg-[#fff7ed] border border-[#fed7aa] rounded-xl p-3 text-[13px] leading-normal text-[#7c2d12]">
                    <b>No clean window in the daytime.</b> {noWindowReason(guide)}
                  </div>
                )}
              </Card>

              <Card title="What to do" subtitle="As per traditional Panchang rules">
                <div className="text-[13px] font-bold text-emerald-700 mt-3">Good for</div>
                {guide.good.map((g, i) => (
                  <div key={i} className="text-[13px] leading-snug py-1.5 border-b border-slate-100 last:border-b-0">
                    {g}
                  </div>
                ))}
                {guide.bad.length > 0 && (
                  <>
                    <div className="text-[13px] font-bold text-red-700 mt-3">Avoid</div>
                    {guide.bad.map((x, i) => (
                      <div key={i} className="text-[13px] leading-snug py-1.5 border-b border-slate-100 last:border-b-0">
                        {x}
                      </div>
                    ))}
                  </>
                )}
              </Card>

              <Card title="Nakshatras avoided now">
                <div className="text-[13px] leading-relaxed mt-2 text-slate-700">
                  {day.grahanNakshatras?.length > 0 && (
                    <div>
                      <b>Eclipse (6 months):</b> {day.grahanNakshatras.map((g) => `${g.nakshatra} (${g.type}, ${g.date})`).join(', ')}
                    </div>
                  )}
                  {day.maleficNakshatras?.length > 0 && (
                    <div className="mt-1">
                      <b>Malefics:</b> {day.maleficNakshatras.map((m) => `${m.planet} ${m.nakshatra}${m.entering ? ' (entering)' : ''}`).join(' · ')}
                    </div>
                  )}
                  {!day.grahanNakshatras?.length && !day.maleficNakshatras?.length && 'None today.'}
                </div>
              </Card>
            </div>

            <p className="mt-4 mx-1 text-[11px] text-slate-500 leading-normal">
              Based on traditional Panchang rules. For important events, confirm with an
              astrologer.
            </p>
          </>
        )}
      </div>

      {modal === 'place' && (
        <PlaceModal
          onClose={() => setModal(null)}
          onPick={(p) => {
            savePlace(p);
            setPlace(p);
            setModal(null);
          }}
        />
      )}
    </PageShell>
  );
};

export default DayGuide;
