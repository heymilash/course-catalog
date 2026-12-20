"use client";
import { useState, useTransition } from "react";
import { setFavorite } from "@/app/favorites/actions";
import { useRouter } from "next/navigation";

export function FavoriteButton({ courseId, initial }: { courseId: string; initial: boolean }) {
  const [favorite, setSelected] = useState(initial);
  const [error, setError] = useState(false);
  const [pending, startTransition] = useTransition();
  const router = useRouter();
  return <div><button type="button" disabled={pending} aria-pressed={favorite} className="underline" onClick={() => startTransition(async () => {
    if (await setFavorite(courseId, !favorite)) { setSelected(!favorite); setError(false); router.refresh(); }
    else setError(true);
  })}>{pending ? "Saving…" : favorite ? "Remove from favorites" : "Add to favorites"}</button>{error && <p role="alert">Unable to update favorites.</p>}</div>;
}
