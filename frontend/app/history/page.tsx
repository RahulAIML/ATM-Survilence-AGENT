"use client";
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { api, API_BASE, IncidentListItem, levelBadge, snapshotUrl } from '@/lib/api';
import { FileDown } from 'lucide-react';

const LEVELS = ['ALL', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'];

export default function HistoryPage() {
    const [incidents, setIncidents] = useState<IncidentListItem[]>([]);
    const [filter, setFilter] = useState('ALL');

    useEffect(() => {
        const query = filter === 'ALL' ? '' : `&threat_level=${filter}`;
        api.get<IncidentListItem[]>(`/api/v1/incidents?limit=100${query}`)
            .then(setIncidents).catch(console.error);
    }, [filter]);

    return (
        <div className="space-y-6">
            <div className="flex flex-wrap justify-between items-center gap-3">
                <h1 className="text-3xl font-bold">Incident History</h1>
                <div className="flex gap-2">
                    {LEVELS.map(lvl => (
                        <button key={lvl} onClick={() => setFilter(lvl)}
                            className={`px-3 py-1.5 rounded-full text-xs font-bold ${filter === lvl ? 'bg-white text-black' : 'bg-white/10 text-gray-300 hover:bg-white/20'}`}>
                            {lvl}
                        </button>
                    ))}
                </div>
            </div>

            <div className="glass-card rounded-2xl overflow-hidden overflow-x-auto">
                <table className="w-full text-left min-w-[720px]">
                    <thead className="bg-white/5">
                        <tr className="text-gray-400 text-sm">
                            <th className="p-4">Snapshot</th>
                            <th className="p-4">Time</th>
                            <th className="p-4">Threat</th>
                            <th className="p-4">Summary</th>
                            <th className="p-4">Actions</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-white/10">
                        {incidents.length === 0 && (
                            <tr><td colSpan={5} className="p-10 text-center text-gray-500">No incidents match this filter.</td></tr>
                        )}
                        {incidents.map((incident) => (
                            <tr key={incident.id} className="hover:bg-white/5">
                                <td className="p-3">
                                    {incident.snapshot_path ? (
                                        /* eslint-disable-next-line @next/next/no-img-element */
                                        <img src={snapshotUrl(incident.snapshot_path)!} alt=""
                                            className="w-20 h-12 object-cover rounded-md border border-white/10" />
                                    ) : <div className="w-20 h-12 rounded-md bg-white/5" />}
                                </td>
                                <td className="p-4 font-mono text-sm text-gray-400 whitespace-nowrap">
                                    {new Date(incident.created_at).toLocaleString()}
                                </td>
                                <td className="p-4">
                                    <span className={`px-2 py-1 rounded text-xs font-bold uppercase ${levelBadge(incident.threat_level)}`}>
                                        {incident.threat_level} {incident.threat_score?.toFixed(0)}
                                    </span>
                                </td>
                                <td className="p-4 text-gray-300 max-w-md">
                                    <span className="line-clamp-2">{incident.summary || '(no summary)'}</span>
                                </td>
                                <td className="p-4 whitespace-nowrap">
                                    <Link href={`/incident/${incident.id}`}
                                        className="text-blue-400 hover:text-white text-sm font-medium mr-4">
                                        View
                                    </Link>
                                    <a href={`${API_BASE}/api/v1/incidents/${incident.id}/report`}
                                        className="text-gray-400 hover:text-white text-sm inline-flex items-center gap-1">
                                        <FileDown className="w-3.5 h-3.5" /> PDF
                                    </a>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    )
}
