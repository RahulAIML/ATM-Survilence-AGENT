"use client";
// Reconnecting WebSocket hook for AwareX real-time events.

import { useEffect, useRef } from "react";
import { WS_BASE } from "./api";

export interface WsMessage {
    type: "incident" | "timeline" | "alert" | "camera_status";
    data: any;
}

export function useEvents(onMessage: (msg: WsMessage) => void) {
    const handlerRef = useRef(onMessage);
    handlerRef.current = onMessage;

    useEffect(() => {
        let ws: WebSocket | null = null;
        let retry: ReturnType<typeof setTimeout>;
        let keepAlive: ReturnType<typeof setInterval>;
        let closed = false;

        const connect = () => {
            ws = new WebSocket(`${WS_BASE}/ws/events`);
            ws.onmessage = (event) => {
                try {
                    handlerRef.current(JSON.parse(event.data));
                } catch { /* ignore malformed */ }
            };
            ws.onopen = () => {
                keepAlive = setInterval(() => ws?.readyState === 1 && ws.send("ping"), 25000);
            };
            ws.onclose = () => {
                clearInterval(keepAlive);
                if (!closed) retry = setTimeout(connect, 3000);
            };
            ws.onerror = () => ws?.close();
        };
        connect();

        return () => {
            closed = true;
            clearTimeout(retry);
            clearInterval(keepAlive);
            ws?.close();
        };
    }, []);
}

export function notifyBrowser(title: string, body: string) {
    if (typeof window === "undefined" || !("Notification" in window)) return;
    if (Notification.permission === "granted") {
        new Notification(title, { body });
    } else if (Notification.permission !== "denied") {
        Notification.requestPermission().then((perm) => {
            if (perm === "granted") new Notification(title, { body });
        });
    }
}
