"use client";

import { useEffect, useState } from "react";
import { getRealtimeTicket } from "@/app/courses/actions";

const PUBLIC_API = process.env.NEXT_PUBLIC_API_URL;
const WS_URL = process.env.NEXT_PUBLIC_WS_URL || (PUBLIC_API ? `${PUBLIC_API.replace(/^http/, "ws")}/ws` : "ws://localhost:8000/ws");

export function LiveCounters({ courseId, initialLikes, initialEnrolled, signedIn }: { courseId: string; initialLikes: number; initialEnrolled: number; signedIn: boolean }) {
  const [likes, setLikes] = useState(initialLikes);
  const [enrolled, setEnrolled] = useState(initialEnrolled);
  const [status, setStatus] = useState("offline");
  useEffect(() => {
    if (!signedIn) return;
    let stopped = false;
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let delay = 1000;
    async function refresh() {
      const [course, stats] = await Promise.all([
        fetch(`${PUBLIC_API}/courses/${encodeURIComponent(courseId)}`), fetch(`${PUBLIC_API}/stats/courses`),
      ]);
      if (course.ok) setLikes((await course.json()).likes);
      if (stats.ok) {
        const items: { courseId: string; enrolled: number }[] = await stats.json();
        setEnrolled(items.find(item => item.courseId === courseId)?.enrolled ?? 0);
      }
    }
    async function connect() {
      if (stopped) return;
      setStatus("reconnecting…");
      try {
        const ticket = await getRealtimeTicket();
        if (stopped) return;
        if (!ticket) throw new Error("No ticket");
        const url = new URL(WS_URL);
        url.searchParams.set("ticket", ticket);
        socket = new WebSocket(url);
        socket.onopen = () => { delay = 1000; setStatus("online"); void refresh().catch(() => {}); };
        socket.onmessage = event => {
          try {
            const data = JSON.parse(event.data);
            if (data.courseId !== courseId) return;
            if (data.type === "course.liked") setLikes(data.likes);
            if (data.type === "enrollment.created" || data.type === "enrollment.deleted") setEnrolled(data.enrolled);
          } catch { /* Ignore malformed messages. */ }
        };
        socket.onclose = () => { if (!stopped) { setStatus("reconnecting…"); timer = setTimeout(connect, delay); delay = Math.min(delay * 2, 30000); } };
      } catch {
        if (!stopped) { timer = setTimeout(connect, delay); delay = Math.min(delay * 2, 30000); }
      }
    }
    void connect();
    return () => { stopped = true; if (timer) clearTimeout(timer); socket?.close(); };
  }, [courseId, signedIn]);
  return <p aria-live="polite">Likes: {likes} · Enrolled: {enrolled} {signedIn && `· ${status}`}</p>;
}
