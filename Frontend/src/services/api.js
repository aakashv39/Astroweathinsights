import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';
const PANCHANG_API_URL = import.meta.env.VITE_PANCHANG_API_URL || '/panchang-api';
const ASTROTECH_API_URL = import.meta.env.VITE_ASTROTECH_API_URL || '/astrotech-api';

console.log('API URL set to:', API_URL);

const api = axios.create({
    baseURL: API_URL,
    timeout: 60000, // 60 second timeout for very cold starts
    headers: {
        'Content-Type': 'application/json',
    },
});

const panchangApi = axios.create({
    baseURL: PANCHANG_API_URL,
    timeout: 60000,
    headers: {
        'Content-Type': 'application/json',
    },
});

const astrotechApi = axios.create({
    baseURL: ASTROTECH_API_URL,
    timeout: 60000,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor to add auth token
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('token');
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor for error handling
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response) {
            // Server responded with error status
            const detail = error.response.data?.detail;
            // FastAPI validation errors arrive as a list of { msg, loc }.
            error.message = Array.isArray(detail)
                ? detail.map(d => d.msg?.replace(/^Value error, /, '')).filter(Boolean).join('. ')
                : (detail || 'An error occurred');
        } else if (error.request) {
            // Request was made but no response received
            error.message = 'Unable to connect to server. Please check your connection.';
        }
        return Promise.reject(error);
    }
);

// ── Auth: phone OTP (same account as the mobile app) ──────────────────────────
export const AUTH_EVENT = 'auth-changed';

export const sendOtp = async (countryCode, contactNo) => {
    const response = await api.post('/auth/otp/send', { countryCode, contactNo });
    return response.data;
};

export const verifyOtp = async (countryCode, contactNo, otp) => {
    const response = await api.post('/auth/otp/verify', { countryCode, contactNo, otp });
    return response.data; // { access_token, token_type, user }
};

// Which SMS provider to use ('firebase' | 'msg91'); the admin setting shared with the app.
export const getOtpProvider = async () => {
    const response = await api.get('/auth/otp/config');
    return response.data.provider;
};

// Tester numbers always use the server's fixed code (msg91 flow, no SMS).
export const isTestNumber = async (countryCode, contactNo) => {
    const response = await api.post('/auth/otp/check', { countryCode, contactNo });
    return Boolean(response.data.testNumber);
};

export const verifyFirebaseLogin = async (countryCode, contactNo, idToken) => {
    const response = await api.post('/auth/firebase/verify', { countryCode, contactNo, idToken });
    return response.data; // { access_token, token_type, user }
};

// "Continue with Google": same account as the app's Google login (matched by email).
export const verifyGoogleLogin = async (idToken) => {
    const response = await api.post('/auth/google/verify', { idToken });
    return response.data; // { access_token, token_type, user }
};

// Paid reports of the signed-in user, bought on the website or in the app.
export const getMyReports = async () => {
    const response = await api.get('/my-reports');
    return response.data;
};

// Store/clear the session and tell other components (Navbar, Pricing, ...).
export const setSession = (token, user = null) => {
    if (token) localStorage.setItem('token', token);
    else localStorage.removeItem('token');
    window.dispatchEvent(new CustomEvent(AUTH_EVENT, { detail: { user } }));
};

export const getMe = async () => {
    const response = await api.get('/users/me');
    return response.data;
};

// The server sets the price from `product` (bnn_report | varshphal_report | consultation).
export const createOrder = async (product, birthDetails = null, deliveryEmail = null) => {
    const response = await api.post('/create-order', {
        product,
        birth_details: birthDetails,
        delivery_email: deliveryEmail,
    });
    return response.data;
};

export const verifyPayment = async (data) => {
    const response = await api.post('/verify-payment', data);
    return response.data;
};

export const getReportStatus = async (orderId) => {
    const response = await api.get(`/report-status/${orderId}`);
    return response.data;
};

export const downloadReport = async (orderId) => {
    const response = await api.get(`/report/${orderId}/download`, {
        responseType: 'blob'
    });
    return response.data;
};

export const submitConsultation = async (data) => {
    const response = await api.post('/consultation', data);
    return response.data;
};


export const sendChatbotMessage = async (message) => {
    const response = await api.post('/chat', { query: message });
    return response.data;
};

export const searchPlace = async (q) => {
    const response = await api.get('/geocode', { params: { q } });
    return response.data; // [{ name, lat, lon }]
};

export const getTradingInsights = async () => {
    const response = await api.get('/trading-insights/daily');
    return response.data;
};

export const getPanchangSnapshot = async (payload) => {
    const response = await panchangApi.post('/api/muhurat/panchang-snapshot', payload);
    return response.data;
};

export const getActivityMuhurat = async (payload) => {
    const response = await panchangApi.post('/api/muhurat/activity-evaluate', payload);
    return response.data;
};

// Astro Lab (Astrotechengine) — direct proxy, no auth, testing/debug tool only.
// Every engine accepts an optional `date` (YYYY-MM-DD) — omitted means "now".
const dateParams = (date) => (date ? { date } : {});
export const astroLabEngines = {
    planets: (date) => astrotechApi.get('/astro/d1d9', { params: dateParams(date) }).then(r => r.data),
    nakshatra: (date) => astrotechApi.get('/debug/nakshatra', { params: dateParams(date) }).then(r => r.data),
    tithi: (date) => astrotechApi.get('/debug/tithi', { params: dateParams(date) }).then(r => r.data),
    rashi: (date) => astrotechApi.get('/debug/rashi', { params: dateParams(date) }).then(r => r.data),
    combust: (date) => astrotechApi.get('/debug/combust', { params: dateParams(date) }).then(r => r.data),
    aspects: (date) => astrotechApi.get('/debug/aspects', { params: dateParams(date) }).then(r => r.data),
    papKhatriYog: (date) => astrotechApi.get('/yog/pap-khatri', { params: dateParams(date) }).then(r => r.data),
    budhSpecial: (date) => astrotechApi.get('/budh/evaluate', { params: dateParams(date) }).then(r => r.data),
    navansh: (date) => astrotechApi.get('/debug/navansh', { params: dateParams(date) }).then(r => r.data),
    reversal: (date) => astrotechApi.get('/debug/reversal', { params: dateParams(date) }).then(r => r.data),
    sbc: (date) => astrotechApi.get('/sbc/calculate', { params: dateParams(date) }).then(r => r.data),
    sbcGrid: (date) => astrotechApi.get('/sbc/grid', { params: dateParams(date) }).then(r => r.data),
    rashiParivartan: (date) => astrotechApi.get('/rashi-parivartan/calculate', { params: dateParams(date) }).then(r => r.data),
    sharParivartan: (date) => astrotechApi.get('/debug/shar-parivartan/all-crossings', { params: { days: 45, ...dateParams(date) } }).then(r => r.data),
    kpIntraday: (date) => astrotechApi.get('/debug/kp-intraday', { params: dateParams(date) }).then(r => r.data),
    aspectsAdvanced: (date) => astrotechApi.get('/debug/aspects-advanced', { params: dateParams(date) }).then(r => r.data),
    dailyPrediction: (date) => astrotechApi.get('/predict/daily', { params: dateParams(date) }).then(r => r.data),
    hora: (date) => astrotechApi.get('/debug/hora', { params: dateParams(date) }).then(r => r.data),
    sector: (date) => astrotechApi.get('/debug/sector', { params: dateParams(date) }).then(r => r.data),
    yearlyView: (date) => astrotechApi.get('/debug/yearly-view', { params: dateParams(date) }).then(r => r.data),
};

export default api;
