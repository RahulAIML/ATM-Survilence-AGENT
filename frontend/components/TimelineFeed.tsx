"use client";
// Rolling behavioral event timeline (from WebSocket + REST backfill).

import { Activity } from "lucide-react";

export interface LiveEvent {
    event_type: string;
    description: string;
    timestamp?: number;
    created_at?: string;
}

const EVENT_ICONS: Record<string, string> = {
    weapon_detected: "🔪",
    fire_detected: "🔥",
    smoke_detected: "💨",
    fall_detected: "🚑",
    possible_fight: "⚠️",
    abandoned_object: "🎒",
    zone_intrusion: "🚧",
    crowd_gathering: "👥",
    running: "🏃",
    loitering: "🕐",
    object_entered: "➕",
    object_left: "➖",
};

export default function TimelineFeed({ events }: { events: LiveEvent[] }) {
    return (
        <div className="glass-card rounded-2xl overflow-hidden flex flex-col h-full">
            <div className="p-4 border-b border-white/10 bg-white/5 flex items-center gap-2">
                <Activity className="w-4 h-4 text-neonGreen" />
                <h3 className="font-bold text-gray-300 text-sm">EVENT TIMELINE</h3>
            </div>
            <div className="overflow-y-auto flex-1 max-h-[320px] p-2">
                {events.length === 0 ? (
                    <div className="p-6 text-center text-gray-500 text-sm">
                        No behavioural events yet.
                    </div>
                ) : (
                    events.map((e, i) => (
                        <div key={i} className="flex items-start gap-2 px-2 py-1.5 text-sm border-b border-white/5">
                            <span>{EVENT_ICONS[e.event_type] || "•"}</span>
                            <div className="flex-1 min-w-0">
                                <span className="text-gray-300">{e.description}</span>
                                <span className="block text-[10px] text-gray-500 font-mono">
                                    {e.created_at
                                        ? new Date(e.created_at).toLocaleTimeString()
                                        : e.timestamp
                                            ? new Date(e.timestamp * 1000).toLocaleTimeString()
                                            : ""}
                                    {" · "}{e.event_type}
                                </span>
                            </div>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}
