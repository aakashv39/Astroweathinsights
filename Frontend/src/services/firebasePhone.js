// Firebase phone auth and "Continue with Google" for the website login (same Firebase
// project as the mobile apps).
// The SDK is loaded only when a Firebase login actually starts.
//
// Needs a Firebase *web* app (Firebase console > Project settings > Your apps > Web):
//   VITE_FIREBASE_API_KEY, VITE_FIREBASE_APP_ID   (public values, safe in the bundle)
// and the website's domains under Authentication > Settings > Authorized domains.

const config = {
    apiKey: import.meta.env.VITE_FIREBASE_API_KEY || '',
    authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || 'astrotech-partner.firebaseapp.com',
    projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || 'astrotech-partner',
    appId: import.meta.env.VITE_FIREBASE_APP_ID || '',
    messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || '224325833370',
};

export const firebaseConfigured = Boolean(config.apiKey && config.appId);

let authPromise = null;
let verifier = null;

const getAuthModule = () => {
    if (!authPromise) {
        authPromise = Promise.all([import('firebase/app'), import('firebase/auth')]).then(([app, auth]) => {
            const fbApp = app.getApps().length ? app.getApp() : app.initializeApp(config);
            const instance = auth.getAuth(fbApp);
            instance.useDeviceLanguage();
            return { auth, instance };
        });
    }
    return authPromise;
};

const resetVerifier = () => {
    try { verifier?.clear(); } catch { /* already cleared */ }
    verifier = null;
};

/**
 * Sends the SMS. `containerId` is an empty element for the invisible reCAPTCHA.
 * Returns a confirmation object for confirmPhoneCode().
 */
export const sendPhoneCode = async (countryCode, contactNo, containerId) => {
    const { auth, instance } = await getAuthModule();
    resetVerifier();
    verifier = new auth.RecaptchaVerifier(instance, containerId, { size: 'invisible' });
    const phone = `+${String(countryCode).replace(/\D/g, '')}${contactNo}`;
    try {
        return await auth.signInWithPhoneNumber(instance, phone, verifier);
    } catch (err) {
        resetVerifier();
        throw new Error(firebaseMessage(err));
    }
};

/** Checks the typed code; returns a Firebase ID token for the backend. */
export const confirmPhoneCode = async (confirmation, code) => {
    const { auth, instance } = await getAuthModule();
    try {
        const result = await confirmation.confirm(code);
        const idToken = await result.user.getIdToken();
        // The website keeps its own session; the Firebase one is not needed afterwards.
        auth.signOut(instance).catch(() => {});
        resetVerifier();
        return idToken;
    } catch (err) {
        throw new Error(firebaseMessage(err));
    }
};

/**
 * "Continue with Google" popup. Returns a Firebase ID token for the backend
 * (POST /auth/google/verify), or null when the user closes the popup.
 */
export const googleSignIn = async () => {
    const { auth, instance } = await getAuthModule();
    const provider = new auth.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: 'select_account' });
    try {
        const result = await auth.signInWithPopup(instance, provider);
        const idToken = await result.user.getIdToken();
        auth.signOut(instance).catch(() => {});
        return idToken;
    } catch (err) {
        if (err?.code === 'auth/popup-closed-by-user' || err?.code === 'auth/cancelled-popup-request') return null;
        if (err?.code === 'auth/popup-blocked') throw new Error('Please allow pop-ups for this site and try again.');
        if (err?.code === 'auth/account-exists-with-different-credential') {
            throw new Error('This email is linked to another sign-in method. Please sign in with your mobile number.');
        }
        throw new Error(firebaseMessage(err, 'Google'));
    }
};

const firebaseMessage = (err, what = 'Phone') => {
    switch (err?.code) {
        case 'auth/invalid-verification-code':
            return 'Invalid OTP. Please try again.';
        case 'auth/code-expired':
            return 'OTP expired. Please request a new one.';
        case 'auth/invalid-phone-number':
            return 'Please enter a valid mobile number.';
        case 'auth/too-many-requests':
        case 'auth/quota-exceeded':
            return 'Too many attempts. Please try again later.';
        case 'auth/captcha-check-failed':
            return 'Verification failed. Please refresh the page and try again.';
        case 'auth/unauthorized-domain':
        case 'auth/operation-not-allowed':
            return `${what} login is not available on this site yet. Please try again later.`;
        case 'auth/network-request-failed':
            return 'Unable to connect. Please check your connection.';
        default:
            return what === 'Google' ? 'Could not sign in with Google. Please try again.' : 'Could not complete phone verification. Please try again.';
    }
};
