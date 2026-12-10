import React, { useEffect, useRef, useState } from 'react';
import { Icon } from '@iconify/react';
import {
    sendOtp, verifyOtp, setSession, getOtpProvider, isTestNumber, verifyFirebaseLogin, verifyGoogleLogin,
} from '../services/api';
import { firebaseConfigured, sendPhoneCode, confirmPhoneCode, googleSignIn } from '../services/firebasePhone';

const RESEND_SECONDS = 30;
const RECAPTCHA_ID = 'login-recaptcha';

/**
 * Two-step phone + OTP login, or "Continue with Google". Same account as the mobile app
 * (same phone number, or same Google email).
 * The SMS goes through the provider the admin setting picks, like the app:
 * Firebase phone auth, or MSG91 (server code). Tester numbers use the server code.
 * Props: open, onClose(), onSuccess(user), title?, subtitle?
 */
const PhoneLoginModal = ({ open, onClose, onSuccess, title = 'Sign in', subtitle = 'Use your mobile number. Same account as the AstroTech Wealth app.' }) => {
    const [step, setStep] = useState('phone'); // 'phone' | 'otp'
    const [countryCode, setCountryCode] = useState('+91');
    const [contactNo, setContactNo] = useState('');
    const [otp, setOtp] = useState('');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [resendIn, setResendIn] = useState(0);
    const otpInput = useRef(null);
    // Firebase confirmation for the current number; null = server (MSG91 / tester) code.
    const confirmation = useRef(null);

    useEffect(() => {
        if (!open) {
            setStep('phone'); setOtp(''); setError(''); setLoading(false);
            confirmation.current = null;
        }
    }, [open]);

    useEffect(() => {
        if (resendIn <= 0) return;
        const t = setTimeout(() => setResendIn(s => s - 1), 1000);
        return () => clearTimeout(t);
    }, [resendIn]);

    useEffect(() => {
        if (step === 'otp') otpInput.current?.focus();
    }, [step]);

    if (!open) return null;

    const requestOtp = async (e) => {
        e?.preventDefault();
        setError('');
        setLoading(true);
        try {
            const [provider, tester] = await Promise.all([
                getOtpProvider().catch(() => 'msg91'),
                isTestNumber(countryCode, contactNo).catch(() => false),
            ]);
            if (provider === 'firebase' && !tester && firebaseConfigured) {
                confirmation.current = await sendPhoneCode(countryCode, contactNo, RECAPTCHA_ID);
            } else {
                confirmation.current = null;
                await sendOtp(countryCode, contactNo);
            }
            setStep('otp');
            setResendIn(RESEND_SECONDS);
        } catch (err) {
            setError(err.message || 'Could not send OTP. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    const submitOtp = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);
        try {
            const data = confirmation.current
                ? await verifyFirebaseLogin(countryCode, contactNo,
                    await confirmPhoneCode(confirmation.current, otp))
                : await verifyOtp(countryCode, contactNo, otp);
            setSession(data.access_token, data.user);
            onSuccess?.(data.user);
            onClose?.();
        } catch (err) {
            setError(err.message || 'Invalid OTP. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    const continueWithGoogle = async () => {
        setError('');
        setLoading(true);
        try {
            const idToken = await googleSignIn();
            if (!idToken) return; // popup closed
            const data = await verifyGoogleLogin(idToken);
            setSession(data.access_token, data.user);
            onSuccess?.(data.user);
            onClose?.();
        } catch (err) {
            setError(err.message || 'Could not sign in with Google. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    const inputCls = 'w-full border border-slate-300 rounded-lg px-4 py-2.5 focus:ring-2 focus:ring-amber-500 focus:border-amber-500 outline-none transition-all';

    return (
        <div className="fixed inset-0 z-[400] flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <div className="bg-white rounded-2xl w-full max-w-md p-8 relative shadow-2xl">
                <button onClick={onClose} disabled={loading} aria-label="Close"
                    className="absolute top-4 right-4 text-slate-400 hover:text-slate-600 transition-colors">
                    <Icon icon="ph:x-circle-fill" className="text-2xl" />
                </button>

                <div className="text-center mb-6">
                    <div className="w-16 h-16 bg-gradient-to-br from-amber-400 to-amber-600 rounded-full flex items-center justify-center mx-auto mb-4 shadow-lg">
                        <Icon icon={step === 'phone' ? 'ph:device-mobile-bold' : 'ph:shield-check-bold'} className="text-white text-2xl" />
                    </div>
                    <h2 className="text-2xl font-bold text-slate-800">{step === 'phone' ? title : 'Enter OTP'}</h2>
                    <p className="text-slate-500 text-sm mt-1">
                        {step === 'phone' ? subtitle : `We sent a 6-digit code to ${countryCode} ${contactNo}`}
                    </p>
                </div>

                {error && (
                    <div className="flex items-center gap-2 text-red-600 text-sm mb-4 bg-red-50 p-3 rounded-lg border border-red-200">
                        <Icon icon="ph:warning-circle-fill" className="text-xl flex-shrink-0" />
                        <span>{error}</span>
                    </div>
                )}

                {step === 'phone' ? (
                    <form onSubmit={requestOtp} className="space-y-4">
                        <label className="block text-sm font-medium text-slate-600">Mobile Number</label>
                        <div className="flex gap-2">
                            <input type="text" value={countryCode} onChange={e => setCountryCode(e.target.value)}
                                className={`${inputCls} w-20 text-center`} aria-label="Country code" disabled={loading} />
                            <input type="tel" inputMode="numeric" autoComplete="tel-national" required autoFocus
                                placeholder="98765 43210" value={contactNo}
                                onChange={e => setContactNo(e.target.value.replace(/[^\d]/g, '').slice(0, 12))}
                                className={inputCls} disabled={loading} />
                        </div>
                        <button type="submit" disabled={loading || contactNo.length < 6}
                            className="w-full bg-gradient-to-r from-amber-500 to-amber-700 text-white font-bold py-3 rounded-lg shadow-lg hover:opacity-90 transition-all disabled:opacity-50 flex items-center justify-center gap-2">
                            <Icon icon={loading ? 'ph:circle-notch' : 'ph:paper-plane-tilt-bold'} className={`text-xl ${loading ? 'animate-spin' : ''}`} />
                            {loading ? 'Sending OTP...' : 'Send OTP'}
                        </button>
                    </form>
                ) : null}
                {step === 'phone' && firebaseConfigured && (
                    <>
                        <div className="flex items-center gap-3 my-5 text-xs text-slate-400 uppercase tracking-widest">
                            <span className="flex-1 h-px bg-slate-200" />or<span className="flex-1 h-px bg-slate-200" />
                        </div>
                        <button type="button" onClick={continueWithGoogle} disabled={loading}
                            className="w-full border border-slate-300 bg-white text-slate-700 font-semibold py-3 rounded-lg hover:bg-slate-50 transition-all disabled:opacity-50 flex items-center justify-center gap-2">
                            <Icon icon="logos:google-icon" className="text-lg" />
                            Continue with Google
                        </button>
                    </>
                )}
                {step === 'otp' && (
                    <form onSubmit={submitOtp} className="space-y-4">
                        <input ref={otpInput} type="text" inputMode="numeric" autoComplete="one-time-code" required
                            placeholder="••••••" value={otp}
                            onChange={e => setOtp(e.target.value.replace(/[^\d]/g, '').slice(0, 6))}
                            className={`${inputCls} text-center text-2xl tracking-[0.5em] font-bold`} disabled={loading} />
                        <button type="submit" disabled={loading || otp.length !== 6}
                            className="w-full bg-gradient-to-r from-amber-500 to-amber-700 text-white font-bold py-3 rounded-lg shadow-lg hover:opacity-90 transition-all disabled:opacity-50 flex items-center justify-center gap-2">
                            <Icon icon={loading ? 'ph:circle-notch' : 'ph:sign-in-bold'} className={`text-xl ${loading ? 'animate-spin' : ''}`} />
                            {loading ? 'Verifying...' : 'Verify & Continue'}
                        </button>
                        <div className="flex justify-between text-sm">
                            <button type="button" onClick={() => { setStep('phone'); setOtp(''); setError(''); confirmation.current = null; }}
                                className="text-slate-500 hover:text-slate-700" disabled={loading}>Change number</button>
                            <button type="button" onClick={requestOtp} disabled={loading || resendIn > 0}
                                className="text-amber-600 font-bold hover:underline disabled:text-slate-400 disabled:no-underline">
                                {resendIn > 0 ? `Resend in ${resendIn}s` : 'Resend OTP'}
                            </button>
                        </div>
                    </form>
                )}
                {/* Invisible reCAPTCHA used by Firebase phone auth */}
                <div id={RECAPTCHA_ID} />
            </div>
        </div>
    );
};

export default PhoneLoginModal;
