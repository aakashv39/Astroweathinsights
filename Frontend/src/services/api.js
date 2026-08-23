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
            const message = error.response.data?.detail || 'An error occurred';
            error.message = message;
        } else if (error.request) {
            // Request was made but no response received
            error.message = 'Unable to connect to server. Please check your connection.';
        }
        return Promise.reject(error);
    }
);

export const login = async (email, password) => {
    // FastAPI expects form-data for OAuth2PasswordRequestForm 
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const response = await api.post('/token', formData, {
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
    });
    return response.data;
};

export const signup = async (email, password, fullName, phoneNumber) => {
    const response = await api.post('/signup', {
        email,
        password,
        full_name: fullName,
        phone_number: phoneNumber || null,
    });
    return response.data;
};

export const getMe = async () => {
    const response = await api.get('/users/me');
    return response.data;
};

export const createOrder = async (amount, birthDetails = null) => {
    const response = await api.post('/create-order', {
        amount,
        currency: "INR",
        birth_details: birthDetails,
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

export const generateReport = async (data) => {
    const response = await api.post('/generate-report', data, {
        responseType: 'blob' // Important for PDF
    });
    return response.data;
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
    vedh: (date) => astrotechApi.get('/vedh/calculate', { params: dateParams(date) }).then(r => r.data),
    papKhatriYog: (date) => astrotechApi.get('/yog/pap-khatri', { params: dateParams(date) }).then(r => r.data),
    budhSpecial: (date) => astrotechApi.get('/budh/evaluate', { params: dateParams(date) }).then(r => r.data),
    navansh: (date) => astrotechApi.get('/debug/navansh', { params: dateParams(date) }).then(r => r.data),
    reversal: (date) => astrotechApi.get('/debug/reversal', { params: dateParams(date) }).then(r => r.data),
    sbc: (date) => astrotechApi.get('/sbc/calculate', { params: dateParams(date) }).then(r => r.data),
    rashiParivartan: (date) => astrotechApi.get('/rashi-parivartan/calculate', { params: dateParams(date) }).then(r => r.data),
    sharParivartan: (date) => astrotechApi.get('/debug/shar-parivartan', { params: dateParams(date) }).then(r => r.data),
    kpIntraday: (date) => astrotechApi.get('/debug/kp-intraday', { params: dateParams(date) }).then(r => r.data),
    aspectsAdvanced: (date) => astrotechApi.get('/debug/aspects-advanced', { params: dateParams(date) }).then(r => r.data),
    dailyPrediction: (date) => astrotechApi.get('/predict/daily', { params: dateParams(date) }).then(r => r.data),
    hora: (date) => astrotechApi.get('/debug/hora', { params: dateParams(date) }).then(r => r.data),
    sector: (date) => astrotechApi.get('/debug/sector', { params: dateParams(date) }).then(r => r.data),
    yearlyView: (date) => astrotechApi.get('/debug/yearly-view', { params: dateParams(date) }).then(r => r.data),
    sharParivartanUpcoming: (planet, days = 30, date) =>
        astrotechApi.get('/debug/shar-parivartan/upcoming', { params: { planet, days, ...dateParams(date) } }).then(r => r.data),
};

export default api;
