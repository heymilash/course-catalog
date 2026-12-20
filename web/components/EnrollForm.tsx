"use client";

import { useState, useTransition } from "react";
import { enrollCourse } from "@/app/courses/actions";
import { createTranslator, type Locale } from "@/lib/translations";
import { useRouter } from "next/navigation";

export function EnrollForm({ courseId, locale }: { courseId: string; locale: Locale }) {
  const t = createTranslator(locale);
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const [message, setMessage] = useState("");
  const [error, setError] = useState(false);
  function submit() {
    startTransition(async () => {
      const result = await enrollCourse(courseId);
      setError(!result.success);
      setMessage(result.success ? t("Вы записаны.") : result.error ?? "Unable to enroll.");
      if (result.success) router.refresh();
    });
  }
  return <section className="enrollment-section" aria-labelledby="enrollment-heading">
    <h3 id="enrollment-heading">{t("Записаться на курс")}</h3>
    <button type="button" className="button button-primary" onClick={submit} disabled={pending}>
      {pending ? t("Отправка…") : t("Записаться")}
    </button>
    {message && <p role={error ? "alert" : "status"}>{message}</p>}
  </section>;
}
