// Time helpers and the "Day guide" rules: turns one /panchang/day response into
// warnings, times to avoid and what to do, following the Panchang & Muhurat notes
// (Sessions 1-10). The app has the same rules in day_guide_rules.dart: change both.
//
// Interim: a dedicated day-guide endpoint on the engine will replace this later.

const pad = (n) => String(n).padStart(2, '0');

export const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
export const niceDate = (d) =>
  d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'short', year: 'numeric' });
export const shortDate = (d) =>
  d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
export const parseYmd = (s) => {
  const [y, m, d] = String(s).slice(0, 10).split('-').map(Number);
  return new Date(y, m - 1, d);
};

/** "1:38 PM" from an ISO time, keeping the place's own clock (no browser time zone). */
export const fmtTime = (iso) => {
  const m = /T(\d{2}):(\d{2})/.exec(String(iso || ''));
  if (!m) return '–';
  const h = Number(m[1]);
  return `${h % 12 === 0 ? 12 : h % 12}:${m[2]} ${h < 12 ? 'AM' : 'PM'}`;
};

/** Time, with "(next day)" / "(prev day)" when it falls outside the given date. */
export const fmtOn = (iso, dateYmd) => {
  const base = fmtTime(iso);
  const d = String(iso || '').slice(0, 10);
  if (!dateYmd || d.length < 10 || d === dateYmd) return base;
  return `${base} (${d > dateYmd ? 'next day' : 'prev day'})`;
};

export const fmtSpan = (p, dateYmd) => (p ? `${fmtOn(p.start, dateYmd)} – ${fmtOn(p.end, dateYmd)}` : '–');

/** Minutes from the date's midnight (can pass 1440 for the next day). */
export const minutesOf = (iso, dateYmd) => {
  const s = String(iso || '');
  const m = /T(\d{2}):(\d{2})/.exec(s);
  if (!m) return null;
  let min = Number(m[1]) * 60 + Number(m[2]);
  const d = s.slice(0, 10);
  if (dateYmd && d !== dateYmd) min += d > dateYmd ? 1440 : -1440;
  return min;
};

const ordinal = (n) => `${n}${n === 1 ? 'st' : n === 2 ? 'nd' : n === 3 ? 'rd' : 'th'}`;

export const COLORS = { red: '#dc2626', orange: '#f59e0b', green: '#047857' };

/** Every time to avoid (or use) in the day, in time order. */
export const timesOfDay = (d) => {
  const list = [];
  const add = (k, p, color, note) => p && p.start && list.push({ k, start: p.start, end: p.end, color, note });
  add('Rahu Kaal', d.rahuKaal, 'red');
  add('Yamaganda', d.yamaganda, 'red');
  add('Gulika', d.gulika, 'red');
  (d.durMuhurtam || []).forEach((p) => add('Dur Muhurtam', p, 'orange', p.part === 'night' ? 'night' : null));
  add('Kulik', d.kulik, 'orange');
  add('Kaal Vela', d.kaalVela, 'orange');
  add('Yamghant', d.yamghant, 'orange');
  add('Kantak', d.kantak, 'orange');
  if (d.abhijit) add('Abhijit', d.abhijit, d.abhijit.avoid ? 'red' : 'green', d.abhijit.avoid ? 'avoid (Wednesday)' : null);
  (d.varjyam || []).forEach((v) => add('Varjyam', v, 'red', v.nakshatra ? `vish ghati of ${v.nakshatra}` : null));
  (d.badra || []).forEach((b) => add('Badra', b, b.harmful ? 'red' : 'orange', `${b.lok} lok`));
  (d.gandanta || []).forEach((g) => add('Gandanta', g, 'orange', g.name));
  add('Gulika (night)', d.gulikaNight, 'red');
  return list.sort((a, b) => String(a.start).localeCompare(String(b.start)));
};

/** Warnings, good and bad points for one day. */
export const buildGuide = (d) => {
  const date = d.date;
  const flags = [];
  const good = [];
  const bad = [];
  const span = (p) => fmtSpan(p, date);
  const rise = minutesOf(d.sunrise, date);
  const set = minutesOf(d.sunset, date);
  const coversDay = (p) => minutesOf(p.start, date) <= rise + 1 && minutesOf(p.end, date) >= set - 1;
  const when = (p) => (coversDay(p) ? `all day till ${fmtOn(p.end, date)}` : span(p));
  const flag = (tone, title, text) => flags.push({ tone, title, text });

  if (d.holashtak) {
    flag('red', 'Holashtak', 'Phalguna Shukla Ashtami to Purnima: no ceremonies or new starts.');
    bad.push('All ceremonies and new starts: Holashtak.');
  }

  const malefic = new Map((d.maleficNakshatras || []).map((m) => [m.nakshatra, m.planet]));
  const grahan = new Map((d.grahanNakshatras || []).map((g) => [g.nakshatra, g]));
  (d.nakshatras || []).forEach((n) => {
    const planet = malefic.get(n.name);
    if (planet) {
      flag('red', `Moon in ${planet}'s nakshatra`, `${n.name} (${span(n)}) holds ${planet}, a malefic: avoid muhurat.`);
      bad.push(`Muhurat while the Moon is in ${n.name}, ${planet}'s nakshatra.`);
    }
    const g = grahan.get(n.name);
    if (g) {
      flag('red', 'Eclipse nakshatra', `${n.name} (${span(n)}) had the ${g.type} eclipse on ${g.date}: avoid muhurat for 6 months.`);
      bad.push(`Muhurat while the Moon is in ${n.name}, an eclipse nakshatra.`);
    }
  });

  (d.sunMoonYogas || []).forEach((y) => {
    if (y.name === 'Ravi') {
      flag('green', 'Ravi yoga', `${when(y)}: very favourable, any work can be done.`);
      good.push(`Ravi yoga ${span(y)}: any work can be done.`);
    } else {
      flag('red', `${y.name} yoga`, `${when(y)} (Moon ${ordinal(y.countFromSun)} from the Sun's nakshatra).`);
      bad.push(`Good work while ${y.name} yoga runs, ${span(y)}.`);
    }
  });

  (d.varaTithiNakshatra || []).forEach((c) => {
    const extra = c.especially ? `, above all ${c.especially}` : '';
    flag('red', 'Weekday, tithi and nakshatra', `${when(c)}: tithi ${c.tithiBase} with ${c.nakshatra} on this weekday. Avoid good work${extra}.`);
    bad.push(`Good work${extra} while tithi ${c.tithiBase} and ${c.nakshatra} meet on this weekday, ${span(c)}.`);
  });

  (d.pushkarYogas || []).forEach((y) => flag('orange', `${y.name} yoga`, `${span(y)}: ${y.effect}`));

  const badYogas = (d.yogas || []).filter((y) => /inauspicious/i.test(y.nature || ''));
  if (badYogas.length) {
    flag('orange', 'Inauspicious yogas', badYogas.map((y) => `${y.name} till ${fmtOn(y.end, date)}`).join(', then '));
    bad.push(`New work in ${badYogas.map((y) => y.name).join(' or ')} yoga.`);
  }

  (d.moonPanchak || []).forEach((p) => {
    flag('orange', 'Moon panchak', `${when(p)}: avoid cremation work and travel towards the south.`);
    bad.push('Cremation work and travel towards the south: Moon panchak.');
  });

  if (d.baanPanchak) {
    const b = d.baanPanchak;
    const whenText = String(b.when || '').replace(/_/g, ' ');
    flag('orange', `${b.name} panchak`, `${whenText}: avoid ${b.avoid}.`);
    bad.push(`${b.avoid[0].toUpperCase()}${b.avoid.slice(1)}: ${b.name} panchak, ${whenText}.`);
  }

  (d.badra || []).forEach((b) => {
    if (b.harmful) {
      flag('red', `Badra (${b.lok} lok)`, `${span(b)}: avoid shubh work.`);
      bad.push(`Shubh work during Badra, ${span(b)}.`);
    }
  });

  (d.tithis || [])
    .filter((t) => t.group === 'Rikta')
    .forEach((t) => bad.push(`New starts on ${t.name}, a Rikta tithi, till ${fmtOn(t.end, date)}.`));

  if (d.abhijit?.avoid) bad.push('Abhijit muhurta: avoided on Wednesday.');

  good.unshift('Puja, japa and routine work.');
  if (d.abhijit && !d.abhijit.avoid) good.push(`Important work in Abhijit muhurta, ${span(d.abhijit)}.`);
  if (d.currentHora?.planet) {
    const g = (d.currentHora.goodFor || []).join(', ');
    good.push(`${d.currentHora.planet} hora now till ${fmtTime(d.currentHora.end)}${g ? `: ${g}` : ''}.`);
  }

  return { flags, good, bad };
};

/** Why no window was found, from the strongest warnings of the day. */
export const noWindowReason = (guide) => {
  const red = guide.flags.filter((f) => f.tone === 'red').map((f) => f.title);
  return red.length
    ? `${red.join(', ')} block${red.length === 1 ? 's' : ''} the day for this activity.`
    : 'The muhurat rules reject this day for this activity.';
};

export const TONE = {
  red: { bg: '#fef2f2', fg: '#991b1b' },
  orange: { bg: '#fff7ed', fg: '#9a3412' },
  green: { bg: '#ecfdf5', fg: '#065f46' },
};

/** Clock text for minutes after midnight of the day (can run past 24h). */
export const hmText = (min) => {
  const m = Math.round(min);
  const h = Math.floor(m / 60) % 24;
  return `${h % 12 === 0 ? 12 : h % 12}:${String(((m % 60) + 60) % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
};

/**
 * Sunrise-to-sunset plan: the day cut into blocks in time order.
 * kind = 'avoid' (one or more bad periods, merged), 'good' (free) or 'best' (Abhijit, when usable).
 * Periods that fall wholly outside the daytime are returned in `night`.
 */
export const dayPlan = (d) => {
  const date = d.date;
  const rise = minutesOf(d.sunrise, date);
  const set = minutesOf(d.sunset, date);
  const times = timesOfDay(d).map((t) => ({ ...t, a: minutesOf(t.start, date), b: minutesOf(t.end, date) }));
  const clip = (t) => ({ ...t, a: Math.max(rise, t.a), b: Math.min(set, t.b) });

  const bad = times.filter((t) => t.color !== 'green').map(clip).filter((t) => t.b > t.a).sort((x, y) => x.a - y.a);
  const avoid = [];
  bad.forEach((t) => {
    const last = avoid[avoid.length - 1];
    if (last && t.a <= last.b) {
      last.b = Math.max(last.b, t.b);
      if (!last.names.includes(t.k)) last.names.push(t.k);
    } else avoid.push({ kind: 'avoid', a: t.a, b: t.b, names: [t.k] });
  });

  const blocks = [];
  let cur = rise;
  const pushGood = (a, b) => {
    if (b - a < 3) return;
    const abhijit = times.find((t) => t.k === 'Abhijit' && t.color === 'green');
    if (abhijit && abhijit.a < b && abhijit.b > a) {
      const ba = Math.max(a, abhijit.a);
      const bb = Math.min(b, abhijit.b);
      if (ba - a >= 3) blocks.push({ kind: 'good', a, b: ba, names: [] });
      blocks.push({ kind: 'best', a: ba, b: bb, names: ['Abhijit muhurta'] });
      if (b - bb >= 3) blocks.push({ kind: 'good', a: bb, b, names: [] });
    } else blocks.push({ kind: 'good', a, b, names: [] });
  };
  avoid.forEach((p) => {
    if (p.a > cur) pushGood(cur, p.a);
    blocks.push(p);
    cur = Math.max(cur, p.b);
  });
  if (set > cur) pushGood(cur, set);

  // Long spans that stop shubh (good) work even outside the kaal periods: free time under them is routine-only.
  const blockers = [];
  const addBlocker = (p, name) => {
    const a = Math.max(rise, minutesOf(p.start, date) ?? rise);
    const b = Math.min(set, minutesOf(p.end, date) ?? set);
    if (b > a) blockers.push({ a, b, name });
  };
  if (d.holashtak) blockers.push({ a: rise, b: set, name: 'Holashtak' });
  const malefic = new Map((d.maleficNakshatras || []).map((m) => [m.nakshatra, m.planet]));
  const grahan = new Set((d.grahanNakshatras || []).map((g) => g.nakshatra));
  (d.nakshatras || []).forEach((n) => {
    if (malefic.has(n.name)) addBlocker(n, `Moon in ${malefic.get(n.name)}'s nakshatra`);
    else if (grahan.has(n.name)) addBlocker(n, 'Eclipse nakshatra');
  });
  (d.sunMoonYogas || []).filter((y) => y.name !== 'Ravi').forEach((y) => addBlocker(y, `${y.name} yoga`));
  (d.varaTithiNakshatra || []).forEach((c) => addBlocker(c, 'Weekday + tithi + nakshatra'));

  const split = [];
  blocks.forEach((blk) => {
    if (blk.kind === 'avoid') return split.push(blk);
    const cuts = new Set([blk.a, blk.b]);
    blockers.forEach((x) => [x.a, x.b].forEach((m) => m > blk.a && m < blk.b && cuts.add(m)));
    const pts = [...cuts].sort((x, y) => x - y);
    for (let i = 0; i < pts.length - 1; i += 1) {
      const a = pts[i];
      const b = pts[i + 1];
      const under = blockers.filter((x) => x.a < b && x.b > a).map((x) => x.name);
      const piece = under.length ? { kind: 'okay', a, b, names: [...new Set(under)], abhijit: blk.kind === 'best' } : { ...blk, a, b };
      const last = split[split.length - 1];
      if (last && last.kind === piece.kind && last.kind !== 'avoid' && last.b === a && String(last.names) === String(piece.names)) last.b = b;
      else split.push(piece);
    }
  });

  const night = times.filter((t) => t.color !== 'green' && (t.b <= rise || t.a >= set));
  return { rise, set, blocks: split, night };
};

/** "Right now" status for a plan, or null when `nowMin` is outside the daytime. */
export const nowStatus = (plan, nowMin) => {
  if (nowMin < plan.rise) return { kind: 'night', text: `Before sunrise. The day starts at ${hmText(plan.rise)}.` };
  if (nowMin >= plan.set) return { kind: 'night', text: 'After sunset. Check tomorrow for good times.' };
  const i = plan.blocks.findIndex((b) => nowMin >= b.a && nowMin < b.b);
  if (i < 0) return null;
  const b = plan.blocks[i];
  if (b.kind === 'avoid') {
    const next = plan.blocks.slice(i + 1).find((x) => x.kind !== 'avoid');
    return {
      kind: 'avoid',
      text: `Avoid till ${hmText(b.b)} (${b.names.join(', ')}).`,
      next: next ? `Next good time: ${hmText(next.a)}` : 'No more good time before sunset.',
    };
  }
  if (b.kind === 'okay') {
    const next = plan.blocks.slice(i + 1).find((x) => x.kind === 'good' || x.kind === 'best');
    return {
      kind: 'okay',
      text: `Routine work only till ${hmText(b.b)} (${b.names.join(', ')}).`,
      next: next ? `Next good time: ${hmText(next.a)}` : 'No clean time for important work before sunset.',
    };
  }
  return {
    kind: b.kind,
    text: `${b.kind === 'best' ? 'Best time (Abhijit muhurta)' : 'Good time'} till ${hmText(b.b)}.`,
  };
};
