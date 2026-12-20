"use client";

import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";
import { useActionState } from "react";
import { PasswordField } from "@/components/PasswordField";
import { register } from "./actions";
import type { Locale } from "@/lib/translations";

export default function RegisterPage({ locale }: { locale: Locale }) {
  const ru = locale === "ru";
  const [state, action, pending] = useActionState(register, undefined);
  function error(field: string) { return state?.errors?.filter(e => e.field === field).map(e => <span className="field-error" key={e.message} role="alert">{e.message}</span>); }
  return <main id="main-content" className="shell auth-page">
    <div className="auth-layout">
      <div className="auth-copy"><span className="section-kicker"><Sparkles size={15} /> {ru ? "ПРОСТРАНСТВО ДЛЯ ОБУЧЕНИЯ" : "YOUR LEARNING SPACE"}</span><p className="auth-display">{ru ? <>Любопытство — <em>ваша суперсила.</em></> : <>Curiosity looks <em>good on you.</em></>}</p><p>{ru ? "Создайте аккаунт и осваивайте новые навыки шаг за шагом." : "Create your account and start building skills, one course at a time."}</p><div className="auth-illustration" aria-hidden="true"><span>✳</span><strong>learn.<br />build.<br /><i>grow.</i></strong><small>YOUR NEXT CHAPTER ↗</small></div></div>
      <section className="auth-card"><span className="section-kicker">{ru ? "НАЧНЁМ ЗНАКОМСТВО" : "LET’S GET STARTED"}</span><h1>{ru ? "Создать аккаунт" : "Create an account"}</h1><p className="auth-subtitle">{ru ? "Несколько деталей — и всё готово." : "A few details and you’re ready to explore."}</p>
        <form action={action} className="auth-form">
          <label htmlFor="name">{ru ? "Имя" : "Name"}</label><input id="name" name="name" autoComplete="name" minLength={2} maxLength={120} required placeholder={ru ? "Ваше имя" : "Your name"} />{error("name")}
          <label htmlFor="email">E-mail</label><input id="email" name="email" type="email" autoComplete="email" required placeholder="you@example.com" />{error("email")}
          <label htmlFor="password">{ru ? "Пароль" : "Password"}</label><PasswordField autoComplete="new-password" minLength={8} describedBy="password-help" locale={locale} /><p id="password-help" className="field-help">{ru ? "Не менее 8 символов. Длинный и уникальный пароль надёжнее." : "At least 8 characters. A longer, unique password is safer."}</p>{error("password")}
          {state?.error && <p className="field-error" role="alert">{state.error}</p>}
          <button disabled={pending} className="primary-action">{pending ? (ru ? "Создаём аккаунт…" : "Creating account…") : (ru ? "Создать аккаунт" : "Create account")} <ArrowRight size={18} aria-hidden="true" /></button>
        </form><p className="auth-switch">{ru ? "Уже есть аккаунт? " : "Already have an account? "}<Link href="/login">{ru ? "Войти" : "Log in"}</Link></p>
      </section>
    </div>
  </main>;
}
