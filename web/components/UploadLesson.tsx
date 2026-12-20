"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";

export function UploadLesson({ id, maxMB }: { id: number; maxMB: number }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  return <form className="my-2" onSubmit={async event => {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get("video");
    if (!(file instanceof File) || !file.size) return;
    setPending(true); setError("");
    try {
      const response = await fetch(`/api/lessons/${id}/video`, { method: "PUT", body: file });
      if (!response.ok) setError(`Upload failed (${response.status}).`); else router.refresh();
    } catch { setError("Upload failed."); } finally { setPending(false); }
  }}>
    <label>MP4 or WebM (maximum {maxMB} MB) <input name="video" type="file" accept="video/mp4,video/webm" required /></label>
    <button type="submit" disabled={pending} className="ml-2 underline">{pending ? "Uploading…" : "Upload or replace video"}</button>
    {error && <p role="alert">{error}</p>}
  </form>;
}
