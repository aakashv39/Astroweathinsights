import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Icon } from '@iconify/react';
import { Link } from 'react-router-dom';
import { getTradingInsights } from '../services/api';

const getTrendTone = (trend = '') => {
    if (trend.includes('Mandi')) {
        return { color: 'text-red-600', bg: 'bg-red-50', border: 'border-red-100', icon: 'ph:trend-down-bold' };
    }
    if (trend.includes('Teji')) {
        return { color: 'text-emerald-600', bg: 'bg-emerald-50', border: 'border-emerald-100', icon: 'ph:trend-up-bold' };
    }
    return { color: 'text-slate-600', bg: 'bg-slate-50', border: 'border-slate-200', icon: 'ph:minus-bold' };
};

const formatRuleName = (key) => {
    return key.replace(/^\d+_/, '').replace(/_/g, ' ');
};

const TradingInsights = () => {
    const [isAuthed, setIsAuthed] = useState(true);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [data, setData] = useState(null);

    useEffect(() => {
        window.scrollTo(0, 0);
        const token = localStorage.getItem('token');
        if (!token) {
            setIsAuthed(false);
            setLoading(false);
            return;
        }

        (async () => {
            try {
                const result = await getTradingInsights();
                setData(result);
            } catch (err) {
                setError(err.message || 'Unable to load trading insights right now.');
            } finally {
                setLoading(false);
            }
        })();
    }, []);

    const tone = data ? getTrendTone(data.trend) : null;

    return (
        <div className="min-h-screen py-32 px-4 md:px-6 relative overflow-hidden bg-slate-50">
            {/* Background Atmosphere */}
            <div className="absolute top-0 left-0 w-full h-full pointer-events-none">
                <div className="absolute top-[-10%] right-[-5%] w-[600px] h-[600px] bg-amber-200/20 rounded-full blur-[120px]"></div>
                <div className="absolute bottom-[-10%] left-[-10%] w-[500px] h-[500px] bg-indigo-200/20 rounded-full blur-[120px]"></div>
            </div>

            <motion.div
                className="w-full max-w-3xl mx-auto bg-white/80 backdrop-blur-2xl p-8 md:p-12 rounded-[2.5rem] border border-white shadow-2xl relative z-10"
                initial={{ opacity: 0, y: 40 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.8, ease: "easeOut" }}
            >
                <div className="mb-10 text-center">
                    <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-br from-amber-100 to-amber-200 text-amber-600 mb-6 shadow-inner">
                        <Icon icon="ph:chart-line-up-fill" className="text-3xl" />
                    </div>
                    <h1 className="text-3xl md:text-4xl font-serif font-black text-slate-900 mb-3 tracking-tight">
                        Today's <span className="text-transparent bg-clip-text bg-gradient-to-r from-amber-500 to-amber-700">Astrological Market Outlook</span>
                    </h1>
                    <p className="text-slate-500 text-sm max-w-xl mx-auto leading-relaxed">
                        A directional market-astrology signal derived from real-time planetary positions. Astrology-based, for informational purposes only — not financial advice.
                    </p>
                </div>

                {!isAuthed && (
                    <div className="text-center py-12">
                        <Icon icon="ph:lock-key-fill" className="text-4xl text-amber-500 mb-4 mx-auto" />
                        <p className="text-slate-700 font-semibold mb-2">Please sign in to view today's insights.</p>
                        <p className="text-slate-500 text-sm mb-6">Use the sign-in button in the navigation bar, then come back to this page.</p>
                        <Link to="/" className="inline-flex items-center gap-2 text-amber-600 font-bold text-sm hover:text-amber-700 transition-colors">
                            <Icon icon="ph:arrow-left-bold" /> Back to Home
                        </Link>
                    </div>
                )}

                {isAuthed && loading && (
                    <div className="text-center py-16">
                        <Icon icon="ph:spinner-gap-bold" className="text-4xl text-amber-500 animate-spin mx-auto" />
                    </div>
                )}

                {isAuthed && !loading && error && (
                    <div className="text-center py-12">
                        <Icon icon="ph:warning-circle-fill" className="text-4xl text-red-400 mb-4 mx-auto" />
                        <p className="text-slate-700 font-semibold mb-2">Insights temporarily unavailable</p>
                        <p className="text-slate-500 text-sm">{error}</p>
                    </div>
                )}

                {isAuthed && !loading && !error && data && (
                    <div className="space-y-8">
                        {/* Trend Badge */}
                        <div className={`rounded-2xl border ${tone.border} ${tone.bg} p-6 flex items-center gap-4`}>
                            <Icon icon={tone.icon} className={`text-4xl ${tone.color}`} />
                            <div>
                                <p className="text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Trend</p>
                                <p className={`text-2xl font-serif font-bold ${tone.color}`}>{data.trend}</p>
                            </div>
                        </div>

                        {/* Stats */}
                        <div className="grid grid-cols-2 gap-4">
                            <div className="rounded-2xl border border-slate-100 bg-white p-5 text-center">
                                <p className="text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Score</p>
                                <p className="text-3xl font-black text-slate-900">{data.score}</p>
                            </div>
                            <div className="rounded-2xl border border-slate-100 bg-white p-5 text-center">
                                <p className="text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Confidence</p>
                                <p className="text-3xl font-black text-slate-900">{data.confidence}%</p>
                            </div>
                        </div>

                        {/* Alerts */}
                        {Array.isArray(data.alerts) && data.alerts.length > 0 && (
                            <div className="space-y-2">
                                <h3 className="text-sm font-bold uppercase tracking-widest text-slate-500 mb-2">Alerts</h3>
                                {data.alerts.map((alert, i) => (
                                    <div key={i} className="flex items-start gap-2 text-sm font-medium text-amber-800 bg-amber-50 border border-amber-100 rounded-xl px-4 py-3">
                                        <Icon icon="ph:warning-fill" className="text-amber-500 text-base flex-shrink-0 mt-0.5" />
                                        <span>{alert}</span>
                                    </div>
                                ))}
                            </div>
                        )}

                        {/* Rule Breakdown */}
                        {data.breakdown && (
                            <div>
                                <h3 className="text-sm font-bold uppercase tracking-widest text-slate-500 mb-3">Rule Breakdown</h3>
                                <div className="space-y-2">
                                    {Object.entries(data.breakdown).map(([key, rule]) => (
                                        <div key={key} className="flex items-start justify-between gap-4 text-sm border-b border-slate-100 pb-2">
                                            <div>
                                                <p className="font-semibold text-slate-700 capitalize">{formatRuleName(key)}</p>
                                                {rule.description && <p className="text-slate-500 text-xs mt-0.5">{rule.description}</p>}
                                            </div>
                                            <span className={`font-bold flex-shrink-0 ${rule.score > 0 ? 'text-emerald-600' : rule.score < 0 ? 'text-red-600' : 'text-slate-400'}`}>
                                                {rule.score > 0 ? '+' : ''}{rule.score}
                                            </span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </motion.div>
        </div>
    );
};

export default TradingInsights;
