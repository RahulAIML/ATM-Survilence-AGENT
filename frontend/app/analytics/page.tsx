"use client";
import { useEffect, useState } from 'react';
import { api, Analytics } from '@/lib/api';

const LEVEL_HEX: Record<string, string> = {
    LOW: '#32D74B', MEDIUM: '#FFD60A', HIGH: '#FF9500', CRITICAL: '#FF3B30',
};

function StatCard({ label, value, accent }: { label: string; value: string | number; accent?: string }) {
    return (
        <div className="glass-card rounded-2xl p-5">
            <div className="text-3xl font-black mb-1" style={{ color: accent || 'white' }}>{value}</div>
            <div className="text-xs text-gray-500 uppercase tracking-wider">{label}</div>
        </div>
    );
}

function BarRow({ label, count, max, color }: { label: string; count: number; max: number; color: string }) {
    return (
        <div className="flex items-center gap-3 text-sm">
            <span className="w-40 text-gray-400 font-mono text-xs truncate">{label}</span>
            <div className="flex-1 h-5 bg-white/5 rounded overflow-hidden">
                <div className="h-full rounded transition-all"
                    style={{ width: `${max ? (count / max) * 100 : 0}%`, backgroundColor: color, minWidth: count ? 6 : 0 }} />
            </div>
            <span className="w-10 text-right font-bold">{count}</span>
        </div>
    );
}

export default function AnalyticsPage() {
    const [data, setData] = useState<Analytics | null>(null);

    useEffect(() => {
        api.get<Analytics>('/api/v1/incidents/analytics').then(setData).catch(console.error);
    }, []);

    if (!data) return <div className="text-center text-gray-500 pt-20 animate-pulse">Loading analytics…</div>;

    const maxLevel = Math.max(1, ...Object.values(data.incidents_by_level));
    const maxEvent = Math.max(1, ...data.top_event_types.map(e => e.count));
    const maxDay = Math.max(1, ...data.incidents_per_day.map(d => d.count));

    return (
        <div className="space-y-6">
            <h1 className="text-3xl font-bold">Analytics</h1>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <StatCard label="Total Incidents" value={data.total_incidents} />
                <StatCard label="Last 24 Hours" value={data.incidents_last_24h} accent="#FFD60A" />
                <StatCard label="Active Cameras" value={data.active_cameras} accent="#32D74B" />
                <StatCard label="Critical Incidents" value={data.incidents_by_level['CRITICAL'] || 0} accent="#FF3B30" />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="glass-card rounded-2xl p-5 space-y-3">
                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-2">Incidents by Threat Level</h3>
                    {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(lvl => (
                        <BarRow key={lvl} label={lvl} count={data.incidents_by_level[lvl] || 0}
                            max={maxLevel} color={LEVEL_HEX[lvl]} />
                    ))}
                </div>

                <div className="glass-card rounded-2xl p-5 space-y-3">
                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-2">Top Behavioural Events</h3>
                    {data.top_event_types.length === 0 && <p className="text-gray-500 text-sm">No events yet.</p>}
                    {data.top_event_types.map(e => (
                        <BarRow key={e.event_type} label={e.event_type} count={e.count}
                            max={maxEvent} color="#818cf8" />
                    ))}
                </div>
            </div>

            <div className="glass-card rounded-2xl p-5">
                <h3 className="text-xs font-bold text-gray-400 uppercase mb-4">Incidents per Day (14 days)</h3>
                {data.incidents_per_day.length === 0
                    ? <p className="text-gray-500 text-sm">No incident history yet.</p>
                    : (
                        <div className="flex items-end gap-2 h-40">
                            {data.incidents_per_day.map(d => (
                                <div key={d.date} className="flex-1 flex flex-col items-center gap-1">
                                    <span className="text-xs font-bold">{d.count}</span>
                                    <div className="w-full bg-gradient-to-t from-blue-600 to-purple-500 rounded-t"
                                        style={{ height: `${(d.count / maxDay) * 100}%`, minHeight: 4 }} />
                                    <span className="text-[9px] text-gray-500 font-mono rotate-0">{d.date.slice(5)}</span>
                                </div>
                            ))}
                        </div>
                    )}
            </div>
        </div>
    );
}
