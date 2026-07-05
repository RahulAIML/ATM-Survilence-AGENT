import { AlertTriangle, ShieldAlert, Sparkles } from 'lucide-react';
import { levelColor } from '@/lib/api';

interface ThreatCardProps {
    data: {
        summary?: string;
        threat_level?: string;
        threat_score?: number;
        reasoning?: string;
        prediction?: string;
        recommendation?: string;
    } | null;
}

export default function ThreatCard({ data }: ThreatCardProps) {
    if (!data) {
        return (
            <div className="h-full glass-card rounded-2xl p-8 flex flex-col items-center justify-center text-gray-500 border-dashed border-2 border-gray-700">
                <ShieldAlert className="w-16 h-16 mb-4 opacity-20" />
                <p>Waiting for analysis...</p>
            </div>
        )
    }

    const colorClass = levelColor(data.threat_level || 'LOW');

    return (
        <div className="glass-card rounded-2xl p-6 h-full flex flex-col gap-5 overflow-y-auto">
            <div className={`p-4 rounded-xl border ${colorClass} flex justify-between items-center`}>
                <div>
                    <p className="text-xs uppercase tracking-widest opacity-80">Threat Level</p>
                    <h2 className="text-3xl font-black uppercase">
                        {data.threat_level || "LOW"}
                        {data.threat_score !== undefined &&
                            <span className="text-base font-mono ml-2 opacity-70">{data.threat_score.toFixed(0)}/100</span>}
                    </h2>
                </div>
                <AlertTriangle className="w-10 h-10" />
            </div>

            <div className="space-y-4 text-sm">
                <div>
                    <h3 className="text-xs font-bold text-gray-400 mb-1 uppercase tracking-wider">Summary</h3>
                    <p className="text-base leading-relaxed">{data.summary}</p>
                </div>
                <div>
                    <h3 className="text-xs font-bold text-gray-400 mb-1 uppercase tracking-wider">Agent Reasoning</h3>
                    <p className="text-gray-300 whitespace-pre-line">{data.reasoning}</p>
                </div>
                {data.prediction && (
                    <div>
                        <h3 className="text-xs font-bold text-purple-400 mb-1 uppercase tracking-wider flex items-center gap-1">
                            <Sparkles className="w-3 h-3" /> Predicted Next Events
                        </h3>
                        <p className="text-gray-300">{data.prediction}</p>
                    </div>
                )}
                <div className="pt-3 border-t border-white/10">
                    <h3 className="text-xs font-bold text-neonRed mb-2 uppercase tracking-wider">Action Required</h3>
                    <p className="font-mono text-xs text-neonRed bg-neonRed/5 p-3 rounded border border-neonRed/20 whitespace-pre-line">
                        {data.recommendation}
                    </p>
                </div>
            </div>
        </div>
    );
}
