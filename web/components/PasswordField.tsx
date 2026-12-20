"use client";

import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import type { Locale } from "@/lib/translations";

export function PasswordField({ autoComplete, minLength, describedBy, locale = "en" }: { autoComplete: "new-password" | "current-password"; minLength?: number; describedBy?: string; locale?: Locale }) {
  const [visible, setVisible] = useState(false);
  return <div className="password-field">
    <input id="password" name="password" type={visible ? "text" : "password"} autoComplete={autoComplete} minLength={minLength} maxLength={128} required aria-describedby={describedBy} />
    <button type="button" aria-label={locale === "ru" ? (visible ? "Скрыть пароль" : "Показать пароль") : (visible ? "Hide password" : "Show password")} aria-pressed={visible} onClick={() => setVisible(!visible)}>
      {visible ? <EyeOff size={19} aria-hidden="true" /> : <Eye size={19} aria-hidden="true" />}
    </button>
  </div>;
}
