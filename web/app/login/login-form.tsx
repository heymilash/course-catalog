"use client";

import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";
import { useActionState } from "react";
import { PasswordField } from "@/components/PasswordField";
import type { Locale } from "@/lib/translations";
import { login } from "./actions";

export default function LoginForm({ next, expired, locale }: { next: string; expired: boolean; locale: Locale }) {
  const ru = locale === "ru";
  const [state, action, pending] = useActionState(login, undefined);
  return <main id="main-content" className="shell auth-page"><div className="auth-layout">
    <div className="auth-copy"><span className="section-kicker"><Sparkles size={15} /> {ru ? "ПРОСТРАНСТВО ДЛЯ ОБУЧЕНИЯ" : "YOUR LEARNING SPACE"}</span><p className="auth-display">{ru ? <>С возвращением<em>!</em></> : <>Welcome <em>back.</em></>}</p><p>{ru ? "Продолжайте обучение с того места, где остановились." : "Pick up where you left off and keep making progress."}</p><div className="auth-illustration" aria-hidden="true"><span>✳</span><strong>keep<br /><i>going.</i></strong><small>YOUR NEXT CHAPTER ↗</small></div></div>
    <section className="auth-card"><span className="section-kicker">{ru ? "РАДЫ ВАС ВИДЕТЬ" : "GOOD TO SEE YOU"}</span><h1>{ru ? "Войти" : "Log in"}</h1><p className="auth-subtitle">{ru ? "Ваши курсы и избранное уже ждут." : "Your courses and favorites are waiting."}</p>
      {expired && <p role="status" className="form-notice">{ru ? "Сессия завершилась. Пожалуйста, войдите снова." : "Session expired. Please sign in again."}</p>}
      <form action={action} className="auth-form"><input type="hidden" name="next" value={next} />
        <label htmlFor="email">E-mail</label><input id="email" name="email" type="email" autoComplete="email" required defaultValue={state?.email} placeholder="you@example.com" />
        <label htmlFor="password">{ru ? "Пароль" : "Password"}</label><PasswordField autoComplete="current-password" locale={locale} />
        {state?.error && <p role="alert" className="field-error">{state.error}</p>}
        <button disabled={pending} className="primary-action">{pending ? (ru ? "Входим…" : "Logging in…") : (ru ? "Войти" : "Log in")} <ArrowRight size={18} aria-hidden="true" /></button>
      </form><p className="auth-switch">{ru ? "Впервые здесь? " : "New here? "}<Link href="/register">{ru ? "Создать аккаунт" : "Create an account"}</Link></p>
    </section></div></main>;
}
