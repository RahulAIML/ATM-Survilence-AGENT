"use client";
import Link from "next/link";
import { IncidentListItem, levelBadge } from "@/lib/api";

export default function IncidentList({ incidents }: { incidents: IncidentListItem[] }) {
    return (
        <div className="glass-card rounded-2xl overflow-hidden flex flex-col h-full">
            <div className="p-4 border-b border-white/10 bg-white/5 flex justify-between items-center">
                <h3 className="font-bold text-gray-300 text-sm">RECENT INCIDENTS</h3>
                <Link href="/history" className="text-xs text-blue-400 hover:text-white">View all →</Link>
            </div>
            <div className="overflow-y-auto flex-1 max-h-[400px]">
                {incidents.length === 0 ? (
                    <div className="p-8 text-center text-gray-500 text-sm">No incidents recorded yet.</div>
                ) : (
                    incidents.map((incident) => (
                        <Link key={incident.id} href={`/incident/${incident.id}`}
                            className="block p-4 border-b border-white/5 hover:bg-white/5 transition-colors group">
                            <div className="flex justify-between items-start mb-1">
                                <span className={`text-xs font-bold px-2 py-0.5 rounded ${levelBadge(incident.threat_level)}`}>
                                    {incident.threat_level?.toUpperCase()} · {incident.threat_score?.toFixed(0)}
                                </span>
                                <span className="text-xs text-gray-500">
                                    {new Date(incident.created_at).toLocaleTimeString()}
                                </span>
                            </div>
                            <p className="text-sm text-gray-300 group-hover:text-white line-clamp-2">
                                {incident.summary || "(no summary)"}
                            </p>
                        </Link>
                    ))
                )}
            </div>
        </div>
    );
}
