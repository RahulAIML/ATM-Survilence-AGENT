import Link from 'next/link';

const FEATURES = [
    ['👁 Observe', 'YOLOv8 + ByteTrack multi-object tracking across webcam, video, RTSP and IP streams'],
    ['🧠 Remember', 'Temporal memory: dwell times, timelines and behaviour history across frames'],
    ['⚖️ Assess', 'Explainable dynamic Threat Index with configurable weights and decay'],
    ['🤖 Reason', '11 cooperating LangGraph agents with Gemini-powered reasoning and prediction'],
    ['📚 Ground', 'SOP knowledge base (ChromaDB RAG) grounds every recommendation'],
    ['📣 Act', 'PDF incident reports, e-mail / WhatsApp / browser alerts in real time'],
];

export default function Home() {
    return (
        <div className="flex flex-col items-center justify-center min-h-[80vh] text-center">
            <h1 className="text-5xl md:text-6xl font-black mb-6 bg-clip-text text-transparent bg-gradient-to-r from-neonRed via-white to-neonRed glow-text">
                AWAREX
            </h1>
            <p className="text-lg md:text-xl text-gray-400 max-w-2xl mb-10">
                Memory-Augmented Multi-Agent Autonomous Surveillance Intelligence.
                It observes, remembers, reasons, predicts — and explains every decision.
            </p>

            <Link href="/dashboard">
                <button className="px-8 py-4 bg-white text-black font-bold text-lg rounded-full hover:scale-105 transition-transform shadow-[0_0_20px_rgba(255,255,255,0.3)] mb-14">
                    LAUNCH COMMAND CENTER
                </button>
            </Link>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-4xl text-left">
                {FEATURES.map(([title, desc]) => (
                    <div key={title} className="glass-card rounded-xl p-4">
                        <h3 className="font-bold mb-1">{title}</h3>
                        <p className="text-xs text-gray-400 leading-relaxed">{desc}</p>
                    </div>
                ))}
            </div>
        </div>
    )
}
