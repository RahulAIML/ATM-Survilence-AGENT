"use client";
import { useEffect, useState } from 'react';
import { api, API_BASE, Incident, TimelineEvent, levelColor, levelBadge, snapshotUrl } from '@/lib/api';
import { FileDown, HelpCircle, ChevronDown } from 'lucide-react';

export default function IncidentDetail({ params }: { params: { id: string } }) {
    const [incident, setIncident] = useState<Incident | null>(null);
    const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
    const [question, setQuestion] = useState('');
    const [answer, setAnswer] = useState('');
    const [asking, setAsking] = useState(false);
    const [showAgents, setShowAgents] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        api.get<Incident>(`/api/v1/incidents/${params.id}`)
            .then(setIncident).catch(e => setError(e.message));
        api.get<TimelineEvent[]>(`/api/v1/incidents/${params.id}/timeline`)
            .then(setTimeline).catch(() => { });
    }, [params.id]);

    const ask = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!question.trim()) return;
        setAsking(true);
        setAnswer('');
        try {
            const res = await api.post<{ answer: string }>(`/api/v1/incidents/${params.id}/ask`, { question });
            setAnswer(res.answer);
        } catch (err: any) { setAnswer(`Error: ${err.message}`); }
        finally { setAsking(false); }
    };

    if (error) return <div className="text-center text-gray-500 pt-20">Incident not found. {error}</div>;
    if (!incident) return <div className="text-center text-gray-500 pt-20 animate-pulse">Loading incident…</div>;

    return (
        <div className="space-y-6 max-w-5xl mx-auto">
            <div className="flex flex-wrap justify-between items-start gap-3">
                <div>
                    <h1 className="text-3xl font-bold">Incident #{incident.id}</h1>
                    <p className="text-gray-500 text-sm font-mono">{new Date(incident.created_at).toLocaleString()}</p>
                </div>
                <a href={`${API_BASE}/api/v1/incidents/${incident.id}/report`}
                    className="px-4 py-2 rounded-lg bg-white text-black font-bold text-sm flex items-center gap-2 hover:scale-[1.02] transition">
                    <FileDown className="w-4 h-4" /> DOWNLOAD PDF REPORT
                </a>
            </div>

            <div className={`p-5 rounded-2xl border ${levelColor(incident.threat_level)} flex justify-between items-center`}>
                <div>
                    <p className="text-xs uppercase tracking-widest opacity-80">Threat Level</p>
                    <h2 className="text-4xl font-black">{incident.threat_level}
                        <span className="text-lg font-mono ml-3 opacity-70">{incident.threat_score?.toFixed(1)}/100</span>
                    </h2>
                </div>
                <p className="text-sm max-w-md opacity-90">{incident.scene_context}</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {incident.snapshot_path && (
                    <div className="glass-card rounded-2xl overflow-hidden">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src={snapshotUrl(incident.snapshot_path)!} alt="Evidence snapshot" className="w-full" />
                        <p className="text-[11px] text-gray-500 p-2 text-center">Evidence snapshot (faces blurred for privacy)</p>
                    </div>
                )}
                <div className="glass-card rounded-2xl p-5 space-y-4 text-sm">
                    <div>
                        <h3 className="text-xs font-bold text-gray-400 uppercase mb-1">Summary</h3>
                        <p className="text-base">{incident.summary}</p>
                    </div>
                    <div>
                        <h3 className="text-xs font-bold text-gray-400 uppercase mb-1">Reasoning</h3>
                        <p className="text-gray-300 whitespace-pre-line">{incident.reasoning}</p>
                    </div>
                    <div>
                        <h3 className="text-xs font-bold text-purple-400 uppercase mb-1">Prediction</h3>
                        <p className="text-gray-300">{incident.prediction}</p>
                    </div>
                    <div>
                        <h3 className="text-xs font-bold text-neonRed uppercase mb-1">Recommended Actions</h3>
                        <p className="font-mono text-xs text-neonRed bg-neonRed/5 p-3 rounded border border-neonRed/20 whitespace-pre-line">{incident.recommendation}</p>
                    </div>
                    {incident.sop_references && incident.sop_references.length > 0 && (
                        <p className="text-xs text-gray-500">
                            SOPs consulted: {incident.sop_references.map(s => s.name).join(', ')}
                        </p>
                    )}
                </div>
            </div>

            {/* Threat breakdown */}
            {incident.threat_breakdown && incident.threat_breakdown.length > 0 && (
                <div className="glass-card rounded-2xl p-5">
                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-3">Explainable Threat Breakdown</h3>
                    <div className="overflow-x-auto">
                        <table className="w-full text-sm min-w-[500px]">
                            <thead><tr className="text-gray-500 text-xs text-left">
                                <th className="pb-2">Event</th><th className="pb-2">Weight</th>
                                <th className="pb-2">Age</th><th className="pb-2">Decay</th><th className="pb-2">Contribution</th>
                            </tr></thead>
                            <tbody className="divide-y divide-white/5">
                                {incident.threat_breakdown.map((c, i) => (
                                    <tr key={i}>
                                        <td className="py-2 font-mono text-xs">{c.event_type}</td>
                                        <td>{c.base_weight}</td>
                                        <td>{c.age_seconds}s</td>
                                        <td>×{c.decay_factor}</td>
                                        <td className="font-bold text-neonYellow">+{c.contribution}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            )}

            {/* Timeline */}
            {timeline.length > 0 && (
                <div className="glass-card rounded-2xl p-5">
                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-3">Event Timeline (10 min window)</h3>
                    <div className="space-y-1.5 max-h-72 overflow-y-auto">
                        {timeline.map(e => (
                            <div key={e.id} className="flex gap-3 text-sm">
                                <span className="font-mono text-xs text-gray-500 whitespace-nowrap pt-0.5">
                                    {new Date(e.created_at).toLocaleTimeString()}
                                </span>
                                <span className={`px-1.5 rounded text-[10px] font-bold h-fit mt-0.5 ${levelBadge(e.event_type.includes('weapon') || e.event_type.includes('fire') ? 'CRITICAL' : 'LOW')}`}>
                                    {e.event_type}
                                </span>
                                <span className="text-gray-300">{e.description}</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Agent trace */}
            {incident.agent_outputs && incident.agent_outputs.length > 0 && (
                <div className="glass-card rounded-2xl p-5">
                    <button onClick={() => setShowAgents(!showAgents)}
                        className="w-full flex justify-between items-center text-xs font-bold text-gray-400 uppercase">
                        Multi-Agent Trace ({incident.agent_outputs.length} agents)
                        <ChevronDown className={`w-4 h-4 transition-transform ${showAgents ? 'rotate-180' : ''}`} />
                    </button>
                    {showAgents && (
                        <div className="mt-4 space-y-3">
                            {incident.agent_outputs.map((a, i) => (
                                <div key={i} className="border-l-2 border-purple-500/50 pl-3">
                                    <div className="text-xs font-bold text-purple-400">{i + 1}. {a.agent}</div>
                                    <p className="text-xs text-gray-400 whitespace-pre-line">{a.output}</p>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}

            {/* Q&A */}
            <div className="glass-card rounded-2xl p-5">
                <h3 className="text-xs font-bold text-gray-400 uppercase mb-3 flex items-center gap-2">
                    <HelpCircle className="w-4 h-4" /> Ask about this incident
                </h3>
                <form onSubmit={ask} className="flex gap-2">
                    <input value={question} onChange={e => setQuestion(e.target.value)}
                        placeholder='e.g. "Why was this classified as HIGH risk?"'
                        className="flex-1 bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-white/30" />
                    <button disabled={asking}
                        className="px-5 py-2 rounded-lg bg-white text-black font-bold text-sm disabled:opacity-50">
                        {asking ? '…' : 'ASK'}
                    </button>
                </form>
                {answer && (
                    <p className="mt-4 text-sm text-gray-300 bg-white/5 rounded-lg p-4 whitespace-pre-line">{answer}</p>
                )}
            </div>
        </div>
    )
}
