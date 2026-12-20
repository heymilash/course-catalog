"use client";

import { useState } from "react";
import { createTranslator, type Locale } from "@/lib/translations";
import { likeCourse } from "@/app/courses/actions";

type LikeButtonProps = {
  courseId: string;
  initialLikes: number;
  locale: Locale;
};

export default function LikeButton({ courseId, initialLikes, locale }: LikeButtonProps) {
  const t = createTranslator(locale);
  const [likes, setLikes] = useState<number>(initialLikes);
  const [failed, setFailed] = useState(false);
  const [pending, setPending] = useState(false);

  async function handleClick() {
    setFailed(false);
    setPending(true);
    try {
      const result = await likeCourse(courseId);
      if (result.likes === undefined) throw new Error(result.error);
      setLikes(result.likes);
    } catch {
      setFailed(true);
    } finally {
      setPending(false);
    }
  }

  return (
    <div>
    <button
      type="button"
      onClick={handleClick}
      disabled={pending}
      aria-busy={pending}
      className="like-button"
    >
      <span>{t("❤ Мне нравится")}</span>
      <span className="like-count" aria-live="polite">
        {likes}
      </span>
    </button>
    {failed && <p role="alert" className="form-error">{t("Не удалось поставить лайк")}</p>}
    </div>
  );
}
