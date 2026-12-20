"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { cancelEnrollment } from "@/app/courses/actions";

export function CancelEnrollment({ id }: { id: string }) {
  const [pending, startTransition] = useTransition();
  const [error, setError] = useState("");
  const router = useRouter();
  function cancel() {
    if (!window.confirm("Cancel this enrollment?")) return;
    startTransition(async () => {
      const result = await cancelEnrollment(id);
      if (result.success) router.refresh();
      else setError(result.error ?? "Could not cancel the enrollment.");
    });
  }
  return <div><button type="button" onClick={cancel} disabled={pending} className="underline">{pending ? "Cancelling…" : "Cancel enrollment"}</button>{error && <p role="alert">{error}</p>}</div>;
}
