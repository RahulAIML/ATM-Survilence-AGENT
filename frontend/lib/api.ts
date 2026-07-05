// Central API client — base URL from env, optional JWT, typed helpers.

export const API_BASE =
    process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const WS_BASE = API_BASE.replace(/^http/, "ws");

export function getToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("awarex_token");
}

export function setToken(token: string | null) {
    if (token) localStorage.setItem("awarex_token", token);
    else localStorage.removeItem("awarex_token");
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
        ...(init.headers as Record<string, string>),
    };
    if (!(init.body instanceof FormData)) headers["Content-Type"] = "application/json";
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
    if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `Request failed (${res.status})`);
    }
    return res.json();
}

export const api = {
    get: <T>(path: string) => request<T>(path),
    post: <T>(path: string, body?: unknown) =>
        request<T>(path, { method: "POST", body: body ? JSON.stringify(body) : undefined }),
    postForm: <T>(path: string, form: FormData) =>
        request<T>(path, { method: "POST", body: form }),
    patch: <T>(path: string, body: unknown) =>
        request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
    put: <T>(path: string, body: unknown) =>
        request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
    delete: (path: string) =>
        fetch(`${API_BASE}${path}`, {
            method: "DELETE",
            headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {},
        }),
};

// ---- Types mirrored from backend schemas ----

export interface Camera {
    id: number;
    name: string;
    source_type: "webcam" | "file" | "rtsp" | "http";
    source: string;
    location: string;
    enabled: boolean;
    zones: { name: string; polygon: number[][] }[] | null;
    running: boolean;
    created_at: string;
}

export interface IncidentListItem {
    id: number;
    camera_id: number | null;
    summary: string;
    threat_level: string;
    threat_score: number;
    snapshot_path: string | null;
    created_at: string;
}

export interface Incident extends IncidentListItem {
    threat_breakdown: {
        event_type: string;
        description: string;
        base_weight: number;
        age_seconds: number;
        decay_factor: number;
        contribution: number;
    }[] | null;
    reasoning: string;
    prediction: string;
    recommendation: string;
    scene_context: string;
    detections: { class: string; confidence: number; track_id: number | null }[] | null;
    agent_outputs: { agent: string; output: string }[] | null;
    sop_references: { name: string; score: number | null }[] | null;
}

export interface TimelineEvent {
    id: number;
    camera_id: number | null;
    incident_id: number | null;
    event_type: string;
    description: string;
    track_id: number | null;
    created_at: string;
}

export interface Analytics {
    total_incidents: number;
    incidents_by_level: Record<string, number>;
    incidents_last_24h: number;
    events_by_type: Record<string, number>;
    incidents_per_day: { date: string; count: number }[];
    top_event_types: { event_type: string; count: number }[];
    active_cameras: number;
}

export const levelColor = (level: string) =>
    ({
        CRITICAL: "text-neonRed border-neonRed/50 bg-neonRed/10",
        HIGH: "text-orange-400 border-orange-400/50 bg-orange-400/10",
        MEDIUM: "text-neonYellow border-neonYellow/50 bg-neonYellow/10",
        LOW: "text-neonGreen border-neonGreen/50 bg-neonGreen/10",
    })[level?.toUpperCase()] || "text-gray-400 border-gray-500 bg-gray-500/10";

export const levelBadge = (level: string) =>
    ({
        CRITICAL: "bg-neonRed text-black",
        HIGH: "bg-orange-400 text-black",
        MEDIUM: "bg-neonYellow text-black",
        LOW: "bg-neonGreen text-black",
    })[level?.toUpperCase()] || "bg-gray-500 text-black";

export const snapshotUrl = (path: string | null) =>
    path ? `${API_BASE}/media/${path}` : null;
