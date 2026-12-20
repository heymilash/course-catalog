"use client";

import { useState, useTransition } from "react";
import { setLessonProgress } from "@/app/courses/actions";

export function LessonPlayer({ lessonId, courseId, completed, canComplete }: { lessonId: number; courseId: string; completed: boolean; canComplete: boolean }) {
  const [videoError, setVideoError] = useState(false);
  const [done, setDone] = useState(completed);
  const [error, setError] = useState("");
  const [pending, startTransition] = useTransition();
  return <div>
    <video controls preload="metadata" src={`/api/lessons/${lessonId}/video`} onError={() => setVideoError(true)} className="w-full" />
    {videoError && <p role="alert">The video could not be loaded.</p>}
    {canComplete && <button type="button" disabled={pending} onClick={() => startTransition(async () => {
      const result = await setLessonProgress(courseId, lessonId, !done);
      if (result.success) setDone(!done); else setError(result.error ?? "Could not save progress.");
    })} className="mt-4 rounded bg-orange-700 p-3 text-white">{pending ? "Saving…" : done ? "Mark incomplete" : "Mark completed"}</button>}
    {error && <p role="alert">{error}</p>}
  </div>;
}
