"use client";
import { useEffect, useState } from 'react';
import { api, Camera } from '@/lib/api';
import { Play, Square, Trash2, Upload, Plus, Video } from 'lucide-react';

const EMPTY_FORM = { name: '', source_type: 'webcam', source: '0', location: '' };

export default function CamerasPage() {
    const [cameras, setCameras] = useState<Camera[]>([]);
    const [form, setForm] = useState<any>(EMPTY_FORM);
    const [busy, setBusy] = useState<number | null>(null);
    const [error, setError] = useState('');
    const [uploading, setUploading] = useState(false);

    const refresh = () => api.get<Camera[]>('/api/v1/cameras').then(setCameras).catch(e => setError(String(e)));
    useEffect(() => { refresh(); }, []);

    const createCamera = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        try {
            await api.post('/api/v1/cameras', form);
            setForm(EMPTY_FORM);
            refresh();
        } catch (err: any) { setError(err.message); }
    };

    const action = async (id: number, verb: 'start' | 'stop') => {
        setBusy(id);
        try { await api.post(`/api/v1/cameras/${id}/${verb}`); refresh(); }
        catch (err: any) { setError(err.message); }
        finally { setBusy(null); }
    };

    const remove = async (id: number) => {
        if (!confirm('Delete this camera?')) return;
        await api.delete(`/api/v1/cameras/${id}`);
        refresh();
    };

    const uploadVideo = async (file: File) => {
        setUploading(true);
        setError('');
        try {
            const fd = new FormData();
            fd.append('file', file);
            await api.postForm('/api/v1/cameras/upload', fd);
            refresh();
        } catch (err: any) { setError(err.message); }
        finally { setUploading(false); }
    };

    return (
        <div className="space-y-6">
            <h1 className="text-3xl font-bold">Camera Management</h1>
            {error && <div className="text-neonRed text-sm p-3 rounded bg-neonRed/10 border border-neonRed/30">{error}</div>}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Add camera */}
                <form onSubmit={createCamera} className="glass-card rounded-2xl p-5 space-y-3">
                    <h3 className="font-bold text-sm text-gray-300 flex items-center gap-2"><Plus className="w-4 h-4" /> ADD CAMERA</h3>
                    <input required placeholder="Name (e.g. Main Entrance)" value={form.name}
                        onChange={e => setForm({ ...form, name: e.target.value })}
                        className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-white/30" />
                    <select value={form.source_type}
                        onChange={e => setForm({ ...form, source_type: e.target.value, source: e.target.value === 'webcam' ? '0' : '' })}
                        className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm outline-none">
                        <option value="webcam">Local webcam (device index)</option>
                        <option value="rtsp">RTSP stream</option>
                        <option value="http">HTTP / IP camera (e.g. IP Webcam app)</option>
                        <option value="file">Video file path</option>
                    </select>
                    <input required placeholder={form.source_type === 'webcam' ? '0' : form.source_type === 'rtsp' ? 'rtsp://user:pass@host:554/stream' : form.source_type === 'http' ? 'http://192.168.1.5:8080/video' : 'C:\\videos\\sample.mp4'}
                        value={form.source}
                        onChange={e => setForm({ ...form, source: e.target.value })}
                        className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm outline-none font-mono" />
                    <input placeholder="Location (optional)" value={form.location}
                        onChange={e => setForm({ ...form, location: e.target.value })}
                        className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm outline-none" />
                    <button className="w-full py-2.5 rounded-lg bg-white text-black font-bold text-sm hover:scale-[1.01] transition">
                        REGISTER CAMERA
                    </button>

                    <div className="pt-3 border-t border-white/10">
                        <label className="w-full py-2.5 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600 font-bold text-sm flex justify-center items-center gap-2 cursor-pointer hover:scale-[1.01] transition">
                            <Upload className="w-4 h-4" /> {uploading ? 'UPLOADING…' : 'UPLOAD VIDEO FILE'}
                            <input type="file" accept="video/*" className="hidden"
                                onChange={e => e.target.files?.[0] && uploadVideo(e.target.files[0])} />
                        </label>
                    </div>
                </form>

                {/* Camera list */}
                <div className="lg:col-span-2 space-y-3">
                    {cameras.length === 0 && (
                        <div className="glass-card rounded-2xl p-10 text-center text-gray-500">
                            <Video className="w-10 h-10 mx-auto mb-3 opacity-30" />
                            No cameras registered. Add a webcam, RTSP/IP stream, or upload a video.
                        </div>
                    )}
                    {cameras.map(cam => (
                        <div key={cam.id} className="glass-card rounded-2xl p-4 flex items-center gap-4">
                            <div className={`w-3 h-3 rounded-full ${cam.running ? 'bg-neonGreen animate-pulse' : 'bg-gray-600'}`} />
                            <div className="flex-1 min-w-0">
                                <div className="font-bold">{cam.name}</div>
                                <div className="text-xs text-gray-500 font-mono truncate">
                                    {cam.source_type} · {cam.source} {cam.location && `· ${cam.location}`}
                                </div>
                            </div>
                            {cam.running ? (
                                <button onClick={() => action(cam.id, 'stop')} disabled={busy === cam.id}
                                    className="px-4 py-2 rounded-lg bg-neonRed/20 text-neonRed text-xs font-bold flex items-center gap-1 hover:bg-neonRed/30">
                                    <Square className="w-3 h-3" /> STOP
                                </button>
                            ) : (
                                <button onClick={() => action(cam.id, 'start')} disabled={busy === cam.id}
                                    className="px-4 py-2 rounded-lg bg-neonGreen/20 text-neonGreen text-xs font-bold flex items-center gap-1 hover:bg-neonGreen/30">
                                    <Play className="w-3 h-3" /> START
                                </button>
                            )}
                            <button onClick={() => remove(cam.id)}
                                className="p-2 rounded-lg text-gray-500 hover:text-neonRed hover:bg-neonRed/10">
                                <Trash2 className="w-4 h-4" />
                            </button>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
