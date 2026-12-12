// Muhurat finder: activity, place and dates -> best dates with their best time
// windows. Design: "Muhurat Finder" board of the Panchang & Muhurat mock-ups.
import React, { useEffect, useState } from 'react';
import { Icon } from '@iconify/react';
import { getMuhuratCategories, loadBirth, loadPlace, saveBirth, savePlace, searchMuhurat } from '../../services/panchangService';
import { addDays, fmtSpan, fmtTime, parseYmd, shortDate, ymd } from './dayGuideRules';
import { BirthModal, Card, GoldButton, PageShell, PlaceChip, PlaceModal, Spinner, WindowRow } from './shared';

const MAX_DAYS = 120;
const SHOWN_CHIPS = 4;

const chipClass = (on) =>
  `text-[13px] font-semibold rounded-full px-3 py-2 transition ${on ? 'bg-[#d97706] text-white' : 'bg-[#fff4e0] text-amber-700 hover:bg-[#fde9c8]'}`;

const gradeTag = (grade) =>
  grade === 'Excellent' ? { bg: '#d1fae5', fg: '#047857' } : grade === 'Good' ? { bg: '#fef3c7', fg: '#b45309' } : { bg: '#f1f5f9', fg: '#475569' };

const ResultCard = ({ r }) => {
  const [open, setOpen] = useState(false);
  const tag = gradeTag(r.grade);
  const windows = r.windows || [];
  return (
    <Card>
      <div className="flex justify-between items-start gap-3">
        <div>
          <div className="text-[17px] font-extrabold">{shortDate(parseYmd(r.date))}</div>
          <div className="text-xs text-slate-500 mt-0.5">{[r.tithi, r.nakshatra, r.yoga && `${r.yoga} yoga`].filter(Boolean).join(' · ')}</div>
        </div>
        <span className="text-[11px] font-bold rounded-full px-2 py-1 whitespace-nowrap" style={{ background: tag.bg, color: tag.fg }}>
          {r.grade} · {r.score}
        </span>
      </div>
      {windows.length > 0 ? (
        <>
          <div className="text-[13px] mt-2 font-bold">Best time {fmtSpan(windows[0], r.date)}</div>
          {windows.map((w, i) => (
            <WindowRow key={i} w={w} date={r.date} />
          ))}
        </>
      ) : (
        <div className="text-[13px] mt-2 text-slate-600">Sunrise {fmtTime(r.sunrise)} · Sunset {fmtTime(r.sunset)}</div>
      )}
      {(r.tara || r.chandra) && (
        <div className="flex flex-wrap gap-2 mt-2.5">
          {r.tara && (
            <span className="text-[11px] text-slate-600 bg-slate-100 rounded-full px-2 py-1">
              Tara: {r.tara.name} · {r.tara.favourable ? 'good' : 'weak'}
            </span>
          )}
          {r.chandra && (
            <span className="text-[11px] text-slate-600 bg-slate-100 rounded-full px-2 py-1">
              Chandra: {r.chandra.house}th · {r.chandra.strength}
            </span>
          )}
        </div>
      )}
      {r.reasons?.length > 0 && (
        <>
          <button onClick={() => setOpen(!open)} className="text-xs text-amber-700 font-semibold mt-2 hover:underline">
            {open ? 'Hide why' : 'Why this date'}
          </button>
          {open && (
            <ul className="mt-1.5 space-y-1 text-[13px] leading-snug list-disc pl-5">
              {r.reasons.map((x, i) => (
                <li key={i}>{x}</li>
              ))}
            </ul>
          )}
        </>
      )}
    </Card>
  );
};

// Ranked options: points per panchang element, in the order tithi, vara,
// nakshatra, yoga, karana, Tara Bala, Chandra Bala, lagna. Other doshas are
// listed under the option; they never hide a date.
const GRADE_STYLE = {
  Uttam: { bg: '#d1fae5', fg: '#047857', label: 'Uttam' },
  Madhyam: { bg: '#fef3c7', fg: '#b45309', label: 'Madhyam' },
  Samanya: { bg: '#f1f5f9', fg: '#475569', label: 'Samanya' },
  Weak: { bg: '#fee2e2', fg: '#b91c1c', label: 'Weak' },
};
const STATUS = {
  good: { icon: 'ph:check-bold', fg: '#047857', bg: '#ecfdf5', text: 'good' },
  care: { icon: 'ph:minus-bold', fg: '#b45309', bg: '#fffbeb', text: 'half' },
  bad: { icon: 'ph:x-bold', fg: '#b91c1c', bg: '#fef2f2', text: 'dosha' },
};

const OptionCard = ({ o }) => {
  const [open, setOpen] = useState(false);
  const g = GRADE_STYLE[o.grade] || GRADE_STYLE.Samanya;
  const notes = [...(o.dayDoshas || []), ...(o.cautions || [])];
  const lost = (o.elements || []).filter((e) => e.status !== 'good');
  return (
    <Card>
      <div className="flex justify-between items-start gap-3">
        <div>
          <div className="text-[17px] font-extrabold">{shortDate(parseYmd(o.date))}</div>
          <div className="text-[15px] font-bold text-amber-800 mt-0.5">{fmtSpan(o, o.date)}</div>
          <div className="text-xs text-slate-500 mt-0.5">{[o.tithi, o.nakshatra].filter(Boolean).join(' · ')}</div>
        </div>
        <div className="text-right shrink-0">
          <span className="text-[11px] font-bold rounded-full px-2 py-1 whitespace-nowrap" style={{ background: g.bg, color: g.fg }}>
            {g.label}
          </span>
          <div className="text-xs text-slate-500 mt-1.5">
            <b className="text-slate-800 text-sm">{o.points}</b> / {o.maxPoints} points
          </div>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 mt-3">
        {(o.elements || []).map((e) => {
          const s = STATUS[e.status] || STATUS.good;
          return (
            <span
              key={e.element}
              className="inline-flex items-center gap-1 text-[11px] font-semibold rounded-full px-2 py-1"
              style={{ background: s.bg, color: s.fg }}
              title={`${e.label}: ${e.points} of ${e.weight} points${e.why?.length ? ` · ${e.why.join(', ')}` : ''}`}
            >
              <Icon icon={s.icon} />
              {e.label} <span className="opacity-70">{e.weight}</span>
            </span>
          );
        })}
      </div>

      {notes.length > 0 && (
        <div className="mt-2.5 px-3 py-2 rounded-xl bg-[#fff7ed] text-[12px] text-[#9a3412] leading-snug">
          <b>Also note:</b> {notes.slice(0, open ? notes.length : 2).join(' · ')}
          {!open && notes.length > 2 ? ` · +${notes.length - 2} more` : ''}
        </div>
      )}

      {(lost.length > 0 || o.goodPoints?.length > 0 || notes.length > 2) && (
        <>
          <button onClick={() => setOpen(!open)} className="text-xs text-amber-700 font-semibold mt-2 hover:underline">
            {open ? 'Hide details' : 'Why these points'}
          </button>
          {open && (
            <ul className="mt-1.5 space-y-1 text-[13px] leading-snug">
              {(o.elements || []).map((e) => (
                <li key={e.element} className="flex gap-2">
                  <span className="w-24 shrink-0 text-slate-500">{e.label}</span>
                  <span>
                    <b>{e.points}</b> / {e.weight}
                    {e.why?.length ? <span className="text-slate-600"> · {e.why.join(', ')}</span> : null}
                  </span>
                </li>
              ))}
              {o.goodPoints?.length > 0 && (
                <li className="pt-1 text-emerald-700">
                  <b>Good:</b> {o.goodPoints.join(' · ')}
                </li>
              )}
            </ul>
          )}
        </>
      )}
    </Card>
  );
};

const MuhuratFinder = () => {
  const today = new Date();
  const [categories, setCategories] = useState([]);
  const [catError, setCatError] = useState('');
  const [category, setCategory] = useState(null);
  const [subcategory, setSubcategory] = useState('');
  const [custom, setCustom] = useState('');
  const [showAll, setShowAll] = useState(false);
  const [from, setFrom] = useState(ymd(today));
  const [to, setTo] = useState(ymd(addDays(today, 59)));
  const [place, setPlace] = useState(loadPlace);
  const [birth, setBirth] = useState(loadBirth);
  const [personalise, setPersonalise] = useState(true);
  const [modal, setModal] = useState(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [sortBy, setSortBy] = useState('date');

  const loadCategories = () => {
    setCatError('');
    getMuhuratCategories()
      .then(setCategories)
      .catch((e) => setCatError(e.message));
  };
  useEffect(loadCategories, []);

  const isCustom = category?.id === 'other_custom';
  const days = Math.round((parseYmd(to) - parseYmd(from)) / 86400000) + 1;
  const rangeError = days < 1 ? 'The end date is before the start date.' : days > MAX_DAYS ? `Please choose up to ${MAX_DAYS} days.` : '';
  const canSearch = category && !rangeError && (!isCustom || custom.trim().length >= 3);

  const chips = showAll ? categories : categories.slice(0, SHOWN_CHIPS);
  if (!showAll && category && !chips.includes(category)) chips.push(category);

  const pick = (c) => {
    setCategory(c);
    setSubcategory('');
    setResult(null);
  };

  const search = async () => {
    setSearching(true);
    setError('');
    setResult(null);
    try {
      setResult(
        await searchMuhurat({
          place,
          category: category.id,
          subcategory: subcategory || null,
          customActivity: isCustom ? custom.trim() : null,
          dateFrom: from,
          dateTo: to,
          birth: personalise ? birth : null,
          maxResults: 15,
        }),
      );
    } catch (e) {
      setError(e.message);
    } finally {
      setSearching(false);
    }
  };

  const field = 'w-full border border-[#fcd9a5] rounded-xl px-2.5 py-2 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500';

  return (
    <PageShell title="Muhurat Finder">
      <div className="max-w-3xl mx-auto">
        <Card>
          <div className="text-xs text-slate-500 font-semibold">What is it for?</div>
          {catError ? (
            <div className="text-sm text-red-600 mt-2">
              {catError}{' '}
              <button onClick={loadCategories} className="text-amber-700 font-semibold underline">
                Retry
              </button>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2 mt-2">
              {!categories.length && <span className="text-sm text-slate-500">Loading…</span>}
              {chips.map((c) => (
                <button key={c.id} onClick={() => pick(c)} className={chipClass(category?.id === c.id)}>
                  {c.display_name}
                </button>
              ))}
              {categories.length > SHOWN_CHIPS && (
                <button onClick={() => setShowAll(!showAll)} className={chipClass(false)}>
                  {showAll ? 'Less' : 'More'}
                </button>
              )}
            </div>
          )}

          {category?.subcategories?.length > 0 && (
            <select
              value={subcategory}
              onChange={(e) => {
                setSubcategory(e.target.value);
                setResult(null);
              }}
              className={`${field} mt-3 text-sm`}
              aria-label="More specific (optional)"
            >
              <option value="">Any ({category.display_name})</option>
              {category.subcategories.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.display_name}
                </option>
              ))}
            </select>
          )}
          {isCustom && (
            <input
              value={custom}
              maxLength={200}
              onChange={(e) => setCustom(e.target.value)}
              placeholder="Describe it, e.g. open a dental clinic"
              className={`${field} mt-3 text-sm`}
            />
          )}

          <div className="flex gap-2 mt-3.5">
            <label className="flex-1 border border-[#fcd9a5] rounded-xl px-2.5 py-2">
              <span className="block text-[11px] text-slate-500">From</span>
              <input type="date" value={from} min={ymd(today)} onChange={(e) => e.target.value && setFrom(e.target.value)} className="font-semibold text-sm w-full bg-transparent focus:outline-none" />
            </label>
            <label className="flex-1 border border-[#fcd9a5] rounded-xl px-2.5 py-2">
              <span className="block text-[11px] text-slate-500">To</span>
              <input type="date" value={to} min={from} onChange={(e) => e.target.value && setTo(e.target.value)} className="font-semibold text-sm w-full bg-transparent focus:outline-none" />
            </label>
          </div>
          {rangeError && <p className="text-xs text-red-600 mt-1.5">{rangeError}</p>}

          <div className="mt-3 flex items-center gap-2 flex-wrap">
            <span className="text-xs text-slate-500">Place</span>
            <PlaceChip place={place} onClick={() => setModal('place')} />
          </div>

          {birth ? (
            <div className="flex items-center justify-between mt-3 px-3 py-2.5 bg-[#fffaf2] rounded-xl gap-3">
              <div className="min-w-0">
                <div className="text-sm font-semibold">Use my birth details</div>
                <div className="text-xs text-slate-500 truncate">
                  {shortDate(parseYmd(birth.date))} · {birth.time} · {birth.place.name} ·{' '}
                  <button onClick={() => setModal('birth')} className="text-amber-700 font-semibold hover:underline">
                    edit
                  </button>
                </div>
              </div>
              <button
                role="switch"
                aria-checked={personalise}
                aria-label="Use my birth details"
                onClick={() => {
                  setPersonalise(!personalise);
                  setResult(null);
                }}
                className={`w-11 h-[26px] rounded-full p-[3px] flex shrink-0 transition ${personalise ? 'bg-emerald-600 justify-end' : 'bg-slate-300 justify-start'}`}
              >
                <span className="w-5 h-5 rounded-full bg-white" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => setModal('birth')}
              className="w-full mt-3 flex items-center gap-2 px-3 py-2.5 border border-[#fcd9a5] rounded-xl text-sm text-left"
            >
              <Icon icon="ph:user" className="text-amber-700" /> Add birth details for Tara &amp; Chandra Bala
            </button>
          )}

          <GoldButton className="mt-3.5" disabled={!canSearch} busy={searching} onClick={search}>
            Find muhurat
          </GoldButton>
        </Card>

        {searching && <Spinner text="Checking every day in your range…" />}
        {error && <p className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">{error}</p>}

        {result && result.options.length > 0 && (
          <>
            <div className="mt-5 mb-1.5 mx-1 text-[13px] text-slate-600">
              Best options for <b>{subcategory ? category.subcategories.find((s) => s.id === subcategory)?.display_name : category.display_name}</b>
              {result.personalised ? ' · with your Tara & Chandra Bala' : ''}
              <div className="text-[12px] text-slate-500 mt-1">
                A perfect muhurat is rare. Each time gets points for Tithi 1, Vara 4, Nakshatra 8, Yoga 16, Karana 32
                {result.personalised ? ', Tara Bala 160, Chandra Bala 100' : ''} and Lagna 160. Choose the one that suits you.
              </div>
            </div>
            <div className="flex gap-1.5 mx-1 mb-2.5 text-xs">
              {[['date', 'Soonest first'], ['score', 'Best first']].map(([k, label]) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setSortBy(k)}
                  className={`px-3 py-1 rounded-full border ${sortBy === k ? 'bg-amber-500 border-amber-500 text-white font-semibold' : 'bg-white border-slate-200 text-slate-600'}`}
                >
                  {label}
                </button>
              ))}
            </div>
            <div className="grid gap-3">
              {[...result.options]
                .sort((a, b) => (sortBy === 'date' ? (a.date + a.start).localeCompare(b.date + b.start) : 0))
                .map((o) => (
                  <OptionCard key={o.date + o.start} o={o} />
                ))}
            </div>
          </>
        )}

        {result && !result.options.length && (
          <>
            <div className="mt-5 mb-1.5 mx-1 text-[13px] text-slate-600">
              {result.results.length ? (
                <>
                  Top dates for <b>{subcategory ? category.subcategories.find((s) => s.id === subcategory)?.display_name : category.display_name}</b>
                  {result.personalised ? ' · personalised' : ''}
                </>
              ) : (
                'No good dates found in this range. Try a longer range or a different activity.'
              )}
            </div>
            {result.results.length > 1 && (
              <div className="flex gap-1.5 mx-1 mb-2.5 text-xs">
                {[['date', 'Soonest first'], ['score', 'Best first']].map(([k, label]) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setSortBy(k)}
                    className={`px-3 py-1 rounded-full border ${sortBy === k ? 'bg-amber-500 border-amber-500 text-white font-semibold' : 'bg-white border-slate-200 text-slate-600'}`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            )}
            <div className="grid gap-3">
              {[...result.results]
                .sort((a, b) => (sortBy === 'date' ? a.date.localeCompare(b.date) : (b.score ?? 0) - (a.score ?? 0) || a.date.localeCompare(b.date)))
                .map((r) => (
                <ResultCard key={r.date} r={r} />
              ))}
            </div>
          </>
        )}

        <p className="mt-4 mx-1 text-[11px] text-slate-500 leading-normal">
          Muhurat times are a guide based on traditional Panchang rules. Suggested times never fall in Rahu Kaal, Yamaganda, Gulika or the other
          inauspicious periods of the day; other doshas lower the points or are listed under the time. For important events, confirm with an astrologer.
        </p>
      </div>

      {modal === 'place' && (
        <PlaceModal
          onClose={() => setModal(null)}
          onPick={(p) => {
            savePlace(p);
            setPlace(p);
            setResult(null);
            setModal(null);
          }}
        />
      )}
      {modal === 'birth' && (
        <BirthModal
          initial={birth}
          onClose={() => setModal(null)}
          onSave={(b) => {
            saveBirth(b);
            setBirth(b);
            setPersonalise(true);
            setResult(null);
            setModal(null);
          }}
        />
      )}
    </PageShell>
  );
};

export default MuhuratFinder;
