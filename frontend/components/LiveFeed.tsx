"use client";
// Live MJPEG feed from a backend camera pipeline.

import { useState } from "react";
import { API_BASE, Camera } from "@/lib/api";
import { VideoOff } from "lucide-react";

export default function LiveFeed({ camera }: { camera: Camera | null }) {
    const [error, setError] = useState(false);

    if (!camera || !camera.running) {
        return (
            <div className="relative rounded-2xl overflow-hidden glass-card aspect-video flex flex-col items-center justify-center text-gray-500 gap-2">
                <VideoOff className="w-10 h-10 opacity-40" />
                <p className="text-sm">
                    {camera ? `Camera "${camera.name}" is not running` : "No camera selected"}
                </p>
            </div>
        );
    }

    return (
        <div className="relative rounded-2xl overflow-hidden glass-card border-neonRed/20">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
                key={camera.id}
                src={`${API_BASE}/api/v1/streams/${camera.id}/mjpeg`}
                alt={`Live feed: ${camera.name}`}
                className="w-full h-auto object-cover aspect-video bg-black"
                onError={() => setError(true)}
            />
            <div className="absolute top-4 left-4 flex gap-2">
                <div className="px-3 py-1 rounded-full bg-red-500/80 text-xs font-bold animate-pulse flex items-center gap-1">
                    <div className="w-2 h-2 bg-white rounded-full" /> LIVE — {camera.name}
                </div>
            </div>
            {error && (
                <div className="absolute inset-0 bg-black/70 flex items-center justify-center text-sm text-gray-400">
                    Stream unavailable — is the camera pipeline running?
                </div>
            )}
        </div>
    );
}
