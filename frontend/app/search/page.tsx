"use client";
import { useState } from 'react';
import Link from 'next/link';
import { api, IncidentListItem, levelBadge } from '@/lib/api';
import { Search, Sparkles } from 'lucide-react';

const EXAMPLES = [
    "Show all abandoned bag incidents",
    "Show weapon detections this week",
    "Summarize today's incidents",
    "Show all critical incidents",
];

interface SearchResult {
    interpretation: Record<string, any>;
    results: IncidentListItem[];
    answer: string | null;
}

export default function SearchPage() {
    const [query, setQuery] = useState('');
    const [result, setResult] = useState<SearchResult | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const run = async (q: string) => {
        if (!q.trim()) return;
        setLoading(true);
        setError('');
        try {
            setResult(await api.post<SearchResult>('/api/v1/search', { query: q }));
        } catch (err: any) { setError(err.message); }
        finally { setLoading(false); }
    };

    return (
        <div className="max-w-4xl mx-auto space-y-6">
            <h1 className="text-3xl font-bold">Natural Language Search</h1>

            <form onSubmit={e => { e.preventDefault(); run(query); }} className="flex gap-2">
                <div className="flex-1 relative">
                    <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                    <input value={query} onChange={e => setQuery(e.target.value)}
                        placeholder='Ask in plain English — "show high threat incidents today"'
                        className="w-full bg-white/5 border border-white/10 rounded-xl pl-10 pr-4 py-3 outline-none focus:border-white/30" />
                </div>
                <button disabled={loading}
                    className="px-6 rounded-xl bg-white text-black font-bold disabled:opacity-50">
                    {loading ? '…' : 'SEARCH'}
                </button>
            </form>

            <div className="flex flex-wrap gap-2">
                {EXAMPLES.map(ex => (
                    <button key={ex} onClick={() => { setQuery(ex); run(ex); }}
                        className="px-3 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs text-gray-400 hover:text-white hover:border-white/30">
                        {ex}
                    </button>
                ))}
            </div>

            {error && <div className="text-neonRed text-sm">{error}</div>}

            {result && (
                <div className="space-y-4">
                    {result.answer && (
                        <div className="glass-card rounded-2xl p-5 border border-purple-500/30">
                            <h3 className="text-xs font-bold text-purple-400 uppercase mb-2 flex items-center gap-1">
                                <Sparkles className="w-3.5 h-3.5" /> AI Answer
                            </h3>
                            <p className="text-sm text-gray-200 whitespace-pre-line">{result.answer}</p>
                        </div>
                    )}
                    <p className="text-xs text-gray-500 font-mono">
                        Interpreted as: {JSON.stringify(result.interpretation)}
                    </p>
                    <div className="glass-card rounded-2xl divide-y divide-white/5">
                        {result.results.length === 0 && (
                            <div className="p-8 text-center text-gray-500">No matching incidents.</div>
                        )}
                        {result.results.map(incident => (
                            <Link key={incident.id} href={`/incident/${incident.id}`}
                                className="flex items-center gap-4 p-4 hover:bg-white/5">
                                <span className={`px-2 py-1 rounded text-xs font-bold ${levelBadge(incident.threat_level)}`}>
                                    {incident.threat_level}
                                </span>
                                <span className="flex-1 text-sm text-gray-300 line-clamp-1">{incident.summary}</span>
                                <span className="text-xs text-gray-500 font-mono whitespace-nowrap">
                                    {new Date(incident.created_at).toLocaleString()}
                                </span>
                            </Link>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
