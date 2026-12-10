import React, { useEffect, useState } from 'react';
import { Icon } from '@iconify/react';
import { getMyReports, downloadReport } from '../services/api';

const STATUS = {
    pending: { label: 'Preparing', cls: 'bg-amber-50 text-amber-700' },
    generating: { label: 'Preparing', cls: 'bg-amber-50 text-amber-700' },
    ready: { label: 'Ready', cls: 'bg-green-50 text-green-700' },
    emailed: { label: 'Ready', cls: 'bg-green-50 text-green-700' },
    failed: { label: 'Failed', cls: 'bg-red-50 text-red-600' },
};

const formatDate = (iso) => {
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
};

/** Paid reports of the signed-in user, from the website and the mobile app. */
const MyReportsModal = ({ open, onClose }) => {
    const [reports, setReports] = useState(null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState('');

    useEffect(() => {
        if (!open) return;
        setReports(null); setError('');
        getMyReports().then(setReports).catch(err => setError(err.message || 'Could not load your reports.'));
    }, [open]);

    if (!open) return null;

    const download = async (r) => {
        setBusy(r.order_id); setError('');
        try {
            const blob = await downloadReport(r.order_id);
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${r.title.replace(/\s+/g, '_')}_${r.order_id}.pdf`;
            document.body.appendChild(a); a.click(); a.remove();
            setTimeout(() => URL.revokeObjectURL(url), 10000);
        } catch (err) {
            setError(err.message || 'Could not download the report.');
        } finally {
            setBusy('');
        }
    };

    return (
        <div className="fixed inset-0 z-[400] flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <div className="bg-white rounded-2xl w-full max-w-lg p-6 sm:p-8 relative shadow-2xl max-h-[85vh] flex flex-col">
                <button onClick={onClose} aria-label="Close"
                    className="absolute top-4 right-4 text-slate-400 hover:text-slate-600 transition-colors">
                    <Icon icon="ph:x-circle-fill" className="text-2xl" />
                </button>
                <h2 className="text-2xl font-bold text-slate-800">My reports</h2>
                <p className="text-slate-500 text-sm mt-1 mb-5">Reports bought on this website or in the AstroTech Wealth app.</p>

                {error && (
                    <div className="flex items-center gap-2 text-red-600 text-sm mb-4 bg-red-50 p-3 rounded-lg border border-red-200">
                        <Icon icon="ph:warning-circle-fill" className="text-xl flex-shrink-0" />
                        <span>{error}</span>
                    </div>
                )}

                <div className="overflow-y-auto -mx-1 px-1">
                    {reports === null && !error && (
                        <div className="flex justify-center py-10 text-slate-400">
                            <Icon icon="ph:circle-notch" className="text-3xl animate-spin" />
                        </div>
                    )}
                    {reports?.length === 0 && (
                        <p className="text-center text-slate-500 py-10">You have not bought any reports yet.</p>
                    )}
                    <ul className="space-y-3">
                        {reports?.map(r => {
                            const st = STATUS[r.report_status] || { label: r.report_status, cls: 'bg-slate-100 text-slate-600' };
                            return (
                                <li key={r.order_id} className="border border-slate-200 rounded-xl p-4 flex items-center gap-3">
                                    <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center flex-shrink-0">
                                        <Icon icon="ph:file-pdf-bold" className="text-xl" />
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <p className="font-bold text-slate-800 truncate">{r.title}</p>
                                        <p className="text-xs text-slate-500 truncate">
                                            {[r.client_name, formatDate(r.created_at), r.source === 'app' ? 'Bought in app' : 'Bought on website']
                                                .filter(Boolean).join(' · ')}
                                        </p>
                                        <span className={`inline-block mt-1 text-[11px] font-bold px-2 py-0.5 rounded-full ${st.cls}`}>{st.label}</span>
                                    </div>
                                    {r.downloadable && (
                                        <button onClick={() => download(r)} disabled={busy === r.order_id}
                                            className="text-amber-700 hover:bg-amber-50 rounded-lg px-3 py-2 text-sm font-bold flex items-center gap-1 disabled:opacity-50">
                                            <Icon icon={busy === r.order_id ? 'ph:circle-notch' : 'ph:download-simple-bold'}
                                                className={busy === r.order_id ? 'animate-spin' : ''} />
                                            PDF
                                        </button>
                                    )}
                                </li>
                            );
                        })}
                    </ul>
                </div>
            </div>
        </div>
    );
};

export default MyReportsModal;
