// Client for our own Panchang & Muhurat API: the same Laravel endpoints the customer
// app uses (PanchangServiceController in the Astroway backend). Laravel allows any
// origin (CORS), so the website calls it directly. Point VITE_APP_API_URL elsewhere
// to switch servers.
import axios from 'axios';

const APP_API_URL = import.meta.env.VITE_APP_API_URL || 'https://api.astrotechwealth.com/api';

const appApi = axios.create({
  baseURL: APP_API_URL,
  timeout: 90000,
  headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
});

const message = (err) =>
  (err?.response?.status === 429 ? 'Too many searches in a short time. Please wait a minute and try again.' : '') ||
  err?.response?.data?.message ||
  (err?.code === 'ECONNABORTED' ? 'This is taking too long. Please try again.' : 'Could not load. Please try again.');

const post = async (path, body) => {
  try {
    const { data } = await appApi.post(path, body);
    return data;
  } catch (err) {
    throw new Error(message(err));
  }
};

// ---- place and birth details, remembered in this browser ----------------------

export const FALLBACK_PLACE = { name: 'New Delhi, India', lat: 28.6139, lng: 77.209, tz: 5.5 };
const PLACE_KEY = 'panchang_place_v1';
const BIRTH_KEY = 'panchang_birth_v1';

const readJson = (key) => {
  try {
    return JSON.parse(localStorage.getItem(key) || 'null');
  } catch {
    return null;
  }
};

export const loadPlace = () => {
  const p = readJson(PLACE_KEY);
  return p && typeof p.lat === 'number' && typeof p.lng === 'number' ? p : FALLBACK_PLACE;
};
export const savePlace = (p) => localStorage.setItem(PLACE_KEY, JSON.stringify(p));

/** { date: 'YYYY-MM-DD', time: 'HH:mm', place: {name, lat, lng, tz} } or null. */
export const loadBirth = () => {
  const b = readJson(BIRTH_KEY);
  return b && b.date && b.time && b.place ? b : null;
};
export const saveBirth = (b) => localStorage.setItem(BIRTH_KEY, JSON.stringify(b));
export const clearBirth = () => localStorage.removeItem(BIRTH_KEY);

const placeBody = (p) => ({ latitude: p.lat, longitude: p.lng, timezoneOffset: p.tz, place: p.name });
const birthBody = (b) => ({
  birthDate: b.date,
  birthTime: b.time,
  birthLatitude: b.place.lat,
  birthLongitude: b.place.lng,
  birthTimezoneOffset: b.place.tz,
});

// ---- endpoints ----------------------------------------------------------------

const dayCache = new Map();

/** One day's panchang at a place (date 'YYYY-MM-DD'). */
export const getPanchangDay = async (place, date) => {
  const key = `${place.lat},${place.lng},${place.tz},${date}`;
  if (dayCache.has(key)) return dayCache.get(key);
  const request = post('/panchang/day', { ...placeBody(place), date }).then((r) => r.recordList);
  dayCache.set(key, request);
  request.catch(() => dayCache.delete(key));
  return request;
};

/** "How will my day go" (Session 4) for the birth details. */
export const getMyDay = async (place, birth) =>
  (await post('/panchang/myday', { ...placeBody(place), ...birthBody(birth) })).recordList;

let categoriesRequest = null;
export const getMuhuratCategories = () => {
  if (!categoriesRequest) {
    categoriesRequest = appApi
      .get('/muhurat/categories')
      .then(({ data }) => data.recordList)
      .catch((err) => {
        categoriesRequest = null;
        throw new Error(message(err));
      });
  }
  return categoriesRequest;
};

/** Best dates and time windows for an activity. */
export const searchMuhurat = async ({ place, category, subcategory, customActivity, dateFrom, dateTo, birth, maxResults = 10 }) => {
  const r = await post('/muhurat/search', {
    ...placeBody(place),
    ...(birth ? birthBody(birth) : {}),
    category,
    ...(subcategory ? { subcategory } : {}),
    ...(customActivity ? { customActivity } : {}),
    dateFrom,
    dateTo,
    maxResults,
  });
  return {
    results: r.recordList || [],
    options: r.options || [],
    personalised: !!r.personalised,
    daysScanned: r.daysScanned,
  };
};
