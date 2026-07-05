"use client";
import { useState, useEffect, useCallback } from 'react';
import VideoStream from '@/components/VideoStream';
import ThreatCard from '@/components/ThreatCard';
import IncidentList from '@/components/IncidentList';
import ThreatGauge from '@/components/ThreatGauge';
import LiveFeed from '@/components/LiveFeed';
import TimelineFeed, { LiveEvent } from '@/components/TimelineFeed';
import { api, Camera, IncidentListItem } from '@/lib/api';
import { useEvents, notifyBrowser } from '@/lib/useEvents';

export default function Dashboard() {
    const [currentAnalysis, setCurrentAnalysis] = useState<any>(null);
    const [isProcessing, setIsProcessing] = useState(false);
    const [incidents, setIncidents] = useState<IncidentListItem[]>([]);
    const [cameras, setCameras] = useState<Camera[]>([]);
    const [selectedCam, setSelectedCam] = useState<Camera | null>(null);
    const [events, setEvents] = useState<LiveEvent[]>([]);
    const [threat, setThreat] = useState({ score: 0, level: 'LOW' });
    const [feedMode, setFeedMode] = useState<'webcam' | 'camera'>('webcam');

    useEffect(() => {
        api.get<IncidentListItem[]>('/api/v1/incidents?limit=25')
            .then(setIncidents).catch(console.error);
        api.get<Camera[]>('/api/v1/cameras')
            .then(cams => {
                setCameras(cams);
                const running = cams.find(c => c.running);
                if (running) { setSelectedCam(running); setFeedMode('camera'); }
            }).catch(console.error);
    }, []);

    useEvents(useCallback((msg) => {
        if (msg.type === 'incident') {
            setIncidents(prev => [{
                id: msg.data.id,
                camera_id: msg.data.camera_id,
                summary: msg.data.summary,
                threat_level: msg.data.threat_level,
                threat_score: msg.data.threat_score ?? 0,
                snapshot_path: msg.data.snapshot_path ?? null,
                created_at: msg.data.timestamp,
            }, ...prev].slice(0, 50));
            setCurrentAnalysis(msg.data);
        } else if (msg.type === 'timeline') {
            setEvents(prev => [...msg.data.events, ...prev].slice(0, 100));
            if (msg.data.threat) setThreat(msg.data.threat);
        } else if (msg.type === 'alert') {
            notifyBrowser(`AwareX ${msg.data.threat_level} ALERT`, msg.data.summary);
        }
    }, []));

    const handleFrameProcessed = (result: any) => {
        if (result.status === 'analyzing') setIsProcessing(true);
        else {
            setIsProcessing(false);
            if (result.status === 'complete') {
                setCurrentAnalysis(result.data);
                if (result.data.threat_score !== undefined)
                    setThreat({ score: result.data.threat_score, level: result.data.threat_level });
            }
        }
    };

    return (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Left: video feed */}
            <div className="lg:col-span-7 flex flex-col gap-4">
                <div className="flex gap-2 items-center flex-wrap">
                    <button onClick={() => setFeedMode('webcam')}
                        className={`px-4 py-1.5 rounded-full text-xs font-bold ${feedMode === 'webcam' ? 'bg-white text-black' : 'bg-white/10 text-gray-300'}`}>
                        BROWSER WEBCAM
                    </button>
                    <button onClick={() => setFeedMode('camera')}
                        className={`px-4 py-1.5 rounded-full text-xs font-bold ${feedMode === 'camera' ? 'bg-white text-black' : 'bg-white/10 text-gray-300'}`}>
                        MANAGED CAMERAS
                    </button>
                    {feedMode === 'camera' && (
                        <select
                            className="bg-white/10 rounded-full px-3 py-1.5 text-xs outline-none"
                            value={selectedCam?.id ?? ''}
                            onChange={e => setSelectedCam(cameras.find(c => c.id === Number(e.target.value)) || null)}>
                            <option value="">Select camera…</option>
                            {cameras.map(c => (
                                <option key={c.id} value={c.id}>
                                    {c.name} {c.running ? '● live' : '○ stopped'}
                                </option>
                            ))}
                        </select>
                    )}
                </div>

                {feedMode === 'webcam'
                    ? <VideoStream onFrameProcessed={handleFrameProcessed} isProcessing={isProcessing} />
                    : <LiveFeed camera={selectedCam} />}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <ThreatGauge score={threat.score} level={threat.level} />
                    <TimelineFeed events={events} />
                </div>
            </div>

            {/* Right: analysis + incidents */}
            <div className="lg:col-span-5 flex flex-col gap-6">
                <div className="flex-[3] min-h-[340px]">
                    <ThreatCard data={currentAnalysis} />
                </div>
                <div className="flex-[2] min-h-0">
                    <IncidentList incidents={incidents} />
                </div>
            </div>
        </div>
    )
}
