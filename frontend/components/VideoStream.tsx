"use client";
// Browser-webcam capture → single-frame analysis (manual trigger, preserves
// the original prototype workflow alongside backend-owned camera pipelines).

import { useRef, useEffect, useState } from 'react';
import { Camera, RefreshCw } from 'lucide-react';
import { API_BASE, getToken } from '@/lib/api';

interface VideoStreamProps {
    onFrameProcessed: (data: any) => void;
    isProcessing: boolean;
}

export default function VideoStream({ onFrameProcessed, isProcessing }: VideoStreamProps) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [cameraError, setCameraError] = useState<string | null>(null);
    const [annotated, setAnnotated] = useState<string | null>(null);

    useEffect(() => {
        let stream: MediaStream | null = null;
        navigator.mediaDevices.getUserMedia({ video: true })
            .then(s => {
                stream = s;
                if (videoRef.current) videoRef.current.srcObject = s;
            })
            .catch(() => setCameraError("Cannot access webcam — check browser permissions."));
        return () => stream?.getTracks().forEach(t => t.stop());
    }, []);

    const captureAndAnalyze = async () => {
        if (!videoRef.current || !canvasRef.current) return;
        const context = canvasRef.current.getContext('2d');
        if (!context) return;
        context.drawImage(videoRef.current, 0, 0, 640, 480);

        canvasRef.current.toBlob(async (blob) => {
            if (!blob) return;
            const formData = new FormData();
            formData.append('file', blob, 'capture.jpg');
            try {
                onFrameProcessed({ status: 'analyzing' });
                const token = getToken();
                const response = await fetch(`${API_BASE}/api/v1/analysis/reason`, {
                    method: 'POST',
                    body: formData,
                    headers: token ? { Authorization: `Bearer ${token}` } : {},
                });
                if (!response.ok) throw new Error(`HTTP ${response.status}`);
                const data = await response.json();
                if (data.annotated_image) setAnnotated(`data:image/jpeg;base64,${data.annotated_image}`);
                onFrameProcessed({ status: 'complete', data });
            } catch (error) {
                console.error("Analysis failed", error);
                onFrameProcessed({ status: 'error' });
            }
        }, 'image/jpeg', 0.85);
    };

    return (
        <div className="flex flex-col gap-4">
            <div className="relative rounded-2xl overflow-hidden glass-card border-neonRed/20">
                <video ref={videoRef} autoPlay muted className="w-full h-auto object-cover aspect-video bg-black" />
                <canvas ref={canvasRef} width="640" height="480" className="hidden" />
                {annotated && (
                    /* eslint-disable-next-line @next/next/no-img-element */
                    <img src={annotated} alt="Last analyzed frame"
                        className="absolute bottom-3 right-3 w-40 rounded-lg border border-white/20 shadow-lg" />
                )}
                <div className="absolute top-4 left-4 flex gap-2">
                    <div className="px-3 py-1 rounded-full bg-blue-500/80 text-xs font-bold flex items-center gap-1">
                        <div className="w-2 h-2 bg-white rounded-full" /> BROWSER WEBCAM
                    </div>
                </div>
                {cameraError && (
                    <div className="absolute inset-0 bg-black/70 flex items-center justify-center text-sm text-gray-400 p-4 text-center">
                        {cameraError}
                    </div>
                )}
                {isProcessing && (
                    <div className="absolute inset-0 bg-black/50 flex items-center justify-center backdrop-blur-sm z-10">
                        <div className="flex flex-col items-center">
                            <RefreshCw className="w-8 h-8 text-neonRed animate-spin mb-2" />
                            <span className="text-neonRed font-mono tracking-widest text-sm">
                                11 AGENTS ANALYZING...
                            </span>
                        </div>
                    </div>
                )}
            </div>

            <button
                onClick={captureAndAnalyze}
                disabled={isProcessing || !!cameraError}
                className="w-full py-4 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 hover:scale-[1.02] transition-all font-bold tracking-wide flex items-center justify-center gap-2 shadow-lg disabled:opacity-50"
            >
                <Camera className="w-5 h-5" />
                ANALYZE SCENE
            </button>
        </div>
    );
}
