// "Today's Panchang": one day at a chosen place, from our own Panchang service.
// Design: "Today's Panchang" board of the Panchang & Muhurat mock-ups.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Icon } from '@iconify/react';
import { Link } from 'react-router-dom';
import { getMyDay, getPanchangDay, loadBirth, loadPlace, saveBirth, savePlace } from '../../services/panchangService';
import { addDays, fmtOn, fmtSpan, niceDate, ymd } from './dayGuideRules';
import { BirthModal, Card, ErrorBox, PageShell, PlaceModal, Row, Spinner } from './shared';

const RED = '#b91c1c';
const GREEN = '#047857';

/** "Pratipada till 08:46" + "then Dwitiya till 11:23 tomorrow" for a list of spans. */
const element = (items, date, extra = () => '') => {
  if (!items?.length) return null;
  const [a, ...rest] = items;
  const value = `${a.name} till ${fmtOn(a.end, date)}`;
  const sub = [
    extra(a),
    ...rest.map((x) => `then ${x.name} till ${fmtOn(x.end, date)}${extra(x) ? ` (${extra(x)})` : ''}`),
  ]
    .filter(Boolean)
    .join(' · ');
  return { value, sub };
};

const TodayPanchang = () => {
  const [place, setPlace] = useState(loadPlace);
  const [birth, setBirth] = useState(loadBirth);
  const [date, setDate] = useState(() => new Date());
  const [day, setDay] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [myDay, setMyDay] = useState(null);
  const [myDayError, setMyDayError] = useState('');
  const [modal, setModal] = useState(null);
  const [allHoras, setAllHoras] = useState(false);
  const [showMuhurtas, setShowMuhurtas] = useState(false);
  const dateInput = useRef(null);

  const dateYmd = ymd(date);
  const isToday = dateYmd === ymd(new Date());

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
  }, [load]);

  useEffect(() => {
    if (!isToday || !birth) return;
    let live = true;
    setMyDay(null);
    setMyDayError('');
    getMyDay(place, birth)
      .then((r) => live && setMyDay(r))
      .catch((e) => live && setMyDayError(e.message));
    return () => {
      live = false;
    };
  }, [isToday, birth, place]);

  const d = day;
  const tithi = d && element(d.tithis, dateYmd, (t) => t.group);
  const nak = d && element(d.nakshatras, dateYmd, (n) => (n.lord ? `lord ${n.lord}` : ''));
  const yoga = d && element(d.yogas, dateYmd, (y) => String(y.nature || '').replace(/_/g, ' '));
  const karana = d && element(d.karanas, dateYmd);
  const horas = d?.horas || [];
  const now = d?.currentHora;

  return (
    <PageShell title="Today's Panchang">
      <div className="max-w-3xl mx-auto">
        <div className="bg-white border border-[#fde9c8] rounded-[18px] p-2 flex items-center justify-between">
          <button aria-label="Previous day" onClick={() => setDate(addDays(date, -1))} className="w-11 h-11 rounded-full bg-[#fff4e0] text-amber-700 flex items-center justify-center">
            <Icon icon="ph:caret-left-bold" />
          </button>
          <div className="text-center">
            <button onClick={() => dateInput.current?.showPicker?.()} className="font-bold text-[15px] hover:text-amber-700">
              {niceDate(date)}
              {isToday && <span className="ml-1 text-amber-700 text-xs">· Today</span>}
            </button>
            <input
              ref={dateInput}
              type="date"
              className="sr-only"
              value={dateYmd}
              onChange={(e) => e.target.value && setDate(new Date(`${e.target.value}T12:00:00`))}
              tabIndex={-1}
              aria-hidden="true"
            />
            <div className="text-xs text-slate-500 mt-0.5">
              {place.name} ·{' '}
              <button onClick={() => setModal('place')} className="text-amber-700 font-semibold hover:underline">
                change place
              </button>
            </div>
          </div>
          <button aria-label="Next day" onClick={() => setDate(addDays(date, 1))} className="w-11 h-11 rounded-full bg-[#fff4e0] text-amber-700 flex items-center justify-center">
            <Icon icon="ph:caret-right-bold" />
          </button>
        </div>

        {loading && <Spinner text="Reading the panchang…" />}
        {!loading && error && (
          <div className="mt-4">
            <ErrorBox error={error} onRetry={load} />
          </div>
        )}

        {!loading && !error && d && (
          <>
            <div className="mt-3.5 rounded-[18px] p-5 bg-[#b45309] text-white">
              <div className="text-xs tracking-[.08em] uppercase opacity-85">
                {[d.adhikMaas ? `Adhik ${d.lunarMonth}` : d.lunarMonth || d.hinduMonth, d.paksha && `${d.paksha} paksha`].filter(Boolean).join(' · ')}
              </div>
              <div className="text-[26px] font-extrabold mt-1.5">{d.tithi}</div>
              <div className="text-[13px] mt-1.5 leading-normal opacity-95">
                {[d.ritu && `${d.ritu} ritu`, d.ayana].filter(Boolean).join(' · ')}
                {d.sankranti && ' · Sankranti today'}
                <br />
                {[d.samvat && `Vikram Samvat ${d.samvat}`, d.yearLord && `Year lord ${d.yearLord}`].filter(Boolean).join(' · ')}
              </div>
              <div className="flex gap-2.5 mt-4">
                {[
                  ['Sunrise', fmtOn(d.sunrise, dateYmd)],
                  ['Sunset', fmtOn(d.sunset, dateYmd)],
                  ['Weekday lord', d.weekdayLord || '–'],
                ].map(([k, v]) => (
                  <div key={k} className="flex-1 bg-white/15 rounded-xl px-3 py-2.5">
                    <div className="text-[11px] opacity-85">{k}</div>
                    <div className="font-bold text-base">{v}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-3.5 mt-3.5">
              {isToday && (
                <YourDay
                  birth={birth}
                  myDay={myDay}
                  error={myDayError}
                  onEdit={() => setModal('birth')}
                  className="md:col-span-2"
                />
              )}

              <Card title="Panchang of the day" subtitle="From sunrise to next sunrise">
                <div className="mt-1.5">
                  {tithi && <Row label="Tithi" value={`${d.tithis[0].paksha} ${tithi.value}`} sub={tithi.sub} />}
                  {nak && <Row label="Nakshatra" value={nak.value} sub={nak.sub} />}
                  {yoga && <Row label="Yoga" value={yoga.value} sub={yoga.sub} />}
                  {karana && <Row label="Karana" value={karana.value} sub={karana.sub} />}
                  {d.sukshmaTithi && (
                    <Row label="Sukshma tithi" value={d.sukshmaTithi.name} sub={`${d.sukshmaTithi.number} of 15 · ${isToday ? 'now' : 'at sunrise'}`} />
                  )}
                  <Row label="Moon · Sun" value={`${d.moonSign || '–'} · ${d.sunSign || '–'}`} />
                </div>
              </Card>

              <Card title="Good and bad times">
                <div className="mt-1.5">
                  <Row label="Rahu Kaal" value={fmtSpan(d.rahuKaal, dateYmd)} color={RED} />
                  <Row label="Yamaganda" value={fmtSpan(d.yamaganda, dateYmd)} color={RED} />
                  <Row label="Gulika" value={fmtSpan(d.gulika, dateYmd)} color={RED} />
                  {d.gulikaNight && <Row label="Gulika (night)" value={fmtSpan(d.gulikaNight, dateYmd)} color={RED} />}
                  {d.abhijit && (
                    <Row
                      label="Abhijit"
                      value={fmtSpan(d.abhijit, dateYmd)}
                      sub={d.abhijit.avoid ? 'not used on Wednesday' : null}
                      color={d.abhijit.avoid ? RED : GREEN}
                    />
                  )}
                  {(d.durMuhurtam || []).map((p, i) => (
                    <Row key={`dm${i}`} label="Dur Muhurtam" value={fmtSpan(p, dateYmd)} color="#b45309" />
                  ))}
                  {[
                    ['Kulik', d.kulik],
                    ['Kaal Vela', d.kaalVela],
                    ['Yamghant', d.yamghant],
                    ['Kantak', d.kantak],
                  ].map(([k, p]) => p && <Row key={k} label={k} value={fmtSpan(p, dateYmd)} color="#b45309" />)}
                  {d.badra?.length ? (
                    d.badra.map((b, i) => (
                      <Row
                        key={`b${i}`}
                        label={`Badra (${b.lok} lok)`}
                        value={fmtSpan(b, dateYmd)}
                        sub={[b.harmful ? 'avoid shubh work' : 'less harmful', b.mukh && `Mukh ${fmtSpan(b.mukh, dateYmd)}`].filter(Boolean).join(' · ')}
                        color={b.harmful ? RED : '#b45309'}
                      />
                    ))
                  ) : (
                    <Row label="Badra" value="None today" />
                  )}
                  {d.varjyam?.length ? (
                    d.varjyam.map((v, i) => <Row key={`v${i}`} label="Varjyam" value={fmtSpan(v, dateYmd)} sub={`vish ghati of ${v.nakshatra}`} color={RED} />)
                  ) : (
                    <Row label="Varjyam" value="None today" />
                  )}
                  {d.gandanta?.length ? (
                    d.gandanta.map((g, i) => <Row key={`g${i}`} label="Gandanta" value={fmtSpan(g, dateYmd)} sub={`${g.name} junction`} color={RED} />)
                  ) : (
                    <Row label="Gandanta" value="None today" />
                  )}
                </div>
              </Card>

              {horas.length > 0 && (
                <Card title="Hora" subtitle="Each hour is ruled by a planet: start work in the hora that suits it">
                  {isToday && now && (
                    <div className="mt-2.5 bg-[#fff4e0] border border-[#fcd9a5] rounded-xl px-3 py-2.5 flex justify-between gap-3 text-sm">
                      <span>
                        <b>Now: {now.planet} hora</b>
                        <span className="block text-xs text-slate-500">{(now.goodFor || []).join(', ')}</span>
                      </span>
                      <span className="font-semibold whitespace-nowrap">{fmtSpan(now, dateYmd)}</span>
                    </div>
                  )}
                  <div className="mt-1">
                    {(allHoras ? horas : horas.slice(0, 4)).map((h) => (
                      <Row key={h.number} label={h.planet} value={fmtSpan(h, dateYmd)} />
                    ))}
                  </div>
                  <button onClick={() => setAllHoras(!allHoras)} className="text-xs text-amber-700 font-semibold mt-1.5 hover:underline">
                    {allHoras ? 'Show fewer' : `Show all ${horas.length} horas`}
                  </button>
                </Card>
              )}

              {d.muhurtas?.length > 0 && (
                <Card>
                  <button onClick={() => setShowMuhurtas(!showMuhurtas)} className="w-full flex justify-between items-center text-left">
                    <span>
                      <span className="block text-base font-bold">30 muhurtas</span>
                      <span className="block text-xs text-slate-500 mt-0.5">15 day + 15 night, shubh / ashubh</span>
                    </span>
                    <Icon icon={showMuhurtas ? 'ph:caret-up' : 'ph:caret-down'} className="text-slate-500" width="18" />
                  </button>
                  {showMuhurtas && (
                    <div className="mt-2">
                      {d.muhurtas.map((m) => (
                        <Row
                          key={m.number}
                          label={`${m.number}. ${m.nakshatra}`}
                          value={fmtSpan(m, dateYmd)}
                          sub={m.nature}
                          color={m.nature === 'shubh' ? GREEN : m.nature === 'ashubh' ? RED : undefined}
                        />
                      ))}
                    </div>
                  )}
                </Card>
              )}

              <Card title="Planning something?" className="md:col-span-2">
                <p className="text-sm text-slate-600 mt-1">See what to do and avoid on each day, or find the best dates for an event.</p>
                <div className="flex flex-wrap gap-2 mt-3">
                  <Link to="/panchang/day-guide" className="px-4 py-2.5 rounded-full bg-[#fff4e0] text-amber-800 font-semibold text-sm">
                    Day guide
                  </Link>
                  <Link to="/panchang/muhurat" className="px-4 py-2.5 rounded-full bg-[#d97706] text-white font-semibold text-sm">
                    Find a muhurat
                  </Link>
                </div>
              </Card>
            </div>

            <p className="mt-4 mx-1 text-[11px] text-slate-500 leading-normal">
              As per our Panchang &amp; Muhurat notes (Sessions 1–10). Lahiri ayanamsa.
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
      {modal === 'birth' && (
        <BirthModal
          initial={birth}
          onClose={() => setModal(null)}
          onSave={(b) => {
            saveBirth(b);
            setBirth(b);
            setModal(null);
          }}
        />
      )}
    </PageShell>
  );
};

const YourDay = ({ birth, myDay, error, onEdit, className }) => {
  if (!birth) {
    return (
      <Card title="How will your day go?" className={`bg-[#fff4e0] ${className}`}>
        <p className="text-sm text-slate-600 mt-1.5">
          Add your birth details to see your day, Tara Bala and Chandra Bala. They also make the Muhurat finder personal to you.
        </p>
        <button onClick={onEdit} className="mt-3 px-4 py-2.5 rounded-full bg-[#d97706] text-white font-semibold text-sm">
          Add birth details
        </button>
      </Card>
    );
  }
  if (error) {
    return (
      <Card title="Your day" className={className}>
        <p className="text-sm text-slate-600 mt-1.5">{error}</p>
      </Card>
    );
  }
  if (!myDay) {
    return (
      <Card title="Your day" className={className}>
        <p className="text-sm text-slate-600 mt-1.5">Reading your day…</p>
      </Card>
    );
  }
  const overall = String(myDay.overall || '');
  const tone = overall.startsWith('Good') ? GREEN : overall.startsWith('Difficult') ? RED : '#b45309';
  const tile = (k, v, color) => (
    <div className="bg-[#fffaf2] rounded-xl p-2.5">
      <div className="text-[11px] text-slate-500">{k}</div>
      <div className="font-bold text-sm" style={color ? { color } : undefined}>
        {v}
      </div>
    </div>
  );
  return (
    <Card
      title="Your day"
      className={className}
      right={
        <span className="text-xs font-bold rounded-full px-2.5 py-1 bg-[#fff4e0]" style={{ color: tone }}>
          {overall || '–'}
        </span>
      }
    >
      <div className="text-[13px] text-slate-600 mt-1.5">
        Birth star {myDay.birthNakshatra || '–'}
        {myDay.birthMoonSign && ` · Moon sign ${myDay.birthMoonSign}`} ·{' '}
        <button onClick={onEdit} className="text-amber-700 font-semibold hover:underline">
          edit
        </button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mt-3">
        {tile(
          'Method 1',
          `${myDay.method1?.result ?? '–'}${myDay.method1?.number != null ? ` (${myDay.method1.number})` : ''}`,
          myDay.method1?.good ? GREEN : RED,
        )}
        {tile('Method 2', `${myDay.method2?.result ?? '–'}${myDay.method2?.number != null ? ` (${myDay.method2.number})` : ''}`)}
        {myDay.tara && tile('Tara Bala', `${myDay.tara.name} · ${myDay.tara.nature}`, myDay.tara.favourable ? GREEN : RED)}
        {myDay.chandra && tile('Chandra Bala', `${myDay.chandra.house}th · ${myDay.chandra.strength}`, myDay.chandra.favourable ? GREEN : '#b45309')}
      </div>
    </Card>
  );
};

export default TodayPanchang;
