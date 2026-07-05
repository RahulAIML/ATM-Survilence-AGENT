"use client";
// Semicircular Threat Index gauge (0-100) with level coloring.

const LEVEL_HEX: Record<string, string> = {
    LOW: "#32D74B",
    MEDIUM: "#FFD60A",
    HIGH: "#FF9500",
    CRITICAL: "#FF3B30",
};

export default function ThreatGauge({ score, level }: { score: number; level: string }) {
    const clamped = Math.max(0, Math.min(100, score));
    const angle = (clamped / 100) * 180;
    const rad = ((180 - angle) * Math.PI) / 180;
    const needleX = 100 + 70 * Math.cos(rad);
    const needleY = 95 - 70 * Math.sin(rad);
    const color = LEVEL_HEX[level?.toUpperCase()] || "#9ca3af";

    return (
        <div className="glass-card rounded-2xl p-4 flex flex-col items-center">
            <h3 className="text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">
                Threat Index
            </h3>
            <svg viewBox="0 0 200 110" className="w-full max-w-[240px]">
                {[
                    { from: 0, to: 15, c: "#32D74B" },
                    { from: 15, to: 40, c: "#FFD60A" },
                    { from: 40, to: 70, c: "#FF9500" },
                    { from: 70, to: 100, c: "#FF3B30" },
                ].map((seg, i) => {
                    const a1 = ((180 - (seg.from / 100) * 180) * Math.PI) / 180;
                    const a2 = ((180 - (seg.to / 100) * 180) * Math.PI) / 180;
                    const x1 = 100 + 80 * Math.cos(a1), y1 = 95 - 80 * Math.sin(a1);
                    const x2 = 100 + 80 * Math.cos(a2), y2 = 95 - 80 * Math.sin(a2);
                    return (
                        <path key={i}
                            d={`M ${x1} ${y1} A 80 80 0 0 1 ${x2} ${y2}`}
                            stroke={seg.c} strokeWidth="12" fill="none"
                            strokeLinecap="butt" opacity="0.35" />
                    );
                })}
                <line x1="100" y1="95" x2={needleX} y2={needleY}
                    stroke={color} strokeWidth="3" strokeLinecap="round" />
                <circle cx="100" cy="95" r="5" fill={color} />
                <text x="100" y="80" textAnchor="middle" fill={color}
                    fontSize="26" fontWeight="bold">{clamped.toFixed(0)}</text>
            </svg>
            <span className="font-black text-lg tracking-widest" style={{ color }}>
                {level?.toUpperCase() || "LOW"}
            </span>
        </div>
    );
}
