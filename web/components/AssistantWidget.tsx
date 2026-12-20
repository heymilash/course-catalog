"use client";
import Link from "next/link";
import { MessageCircle, X } from "lucide-react";
import { useEffect, useState } from "react";
import { AssistantForm } from "@/components/AssistantForm";
import type { Locale } from "@/lib/translations";

export function AssistantWidget({ signedIn, locale }: { signedIn: boolean; locale: Locale }) {
  const [open, setOpen] = useState(false);
  const ru = locale === "ru";
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);
  return <aside className="assistant-widget" aria-label={ru ? "Помощник по курсам" : "Course assistant"}>
    {open && <section id="assistant-window" className="assistant-window" aria-label={ru ? "Окно помощника" : "Assistant window"}>
      <header className="assistant-window-header"><span className="assistant-window-icon" aria-hidden="true">✳</span><div><strong>{ru ? "Помощник Course" : "Course assistant"}</strong><small>{ru ? "Помогаем найти своё направление" : "Here to help you find your path"}</small></div><button type="button" onClick={() => setOpen(false)} aria-label={ru ? "Закрыть помощника" : "Close assistant"}><X size={19} aria-hidden="true" /></button></header>
      {signedIn ? <AssistantForm compact locale={locale} /> : <div className="assistant-guest"><span className="assistant-avatar" aria-hidden="true">✳</span><h2>{ru ? "Давайте знакомиться!" : "Let’s find your next course."}</h2><p>{ru ? "Войдите, чтобы задавать вопросы и получать рекомендации по курсам." : "Log in to ask questions and get course recommendations."}</p><Link href="/login?next=%2Fassistant" onClick={() => setOpen(false)} className="primary-action">{ru ? "Войти" : "Log in"} <span aria-hidden="true">↗</span></Link></div>}
      <Link href="/assistant" onClick={() => setOpen(false)} className="assistant-full-link">{ru ? "Открыть помощника на странице" : "Open full assistant"} ↗</Link>
    </section>}
    <button type="button" className="assistant-launcher" aria-label={open ? (ru ? "Помощник — закрыть" : "Ask us — close assistant") : (ru ? "Помощник — открыть" : "Ask us — open assistant")} aria-expanded={open} aria-controls={open ? "assistant-window" : undefined} onClick={() => setOpen(!open)}>{open ? <X size={23} aria-hidden="true" /> : <MessageCircle size={24} aria-hidden="true" />}<span>{ru ? "Помощник" : "Ask us"}</span></button>
  </aside>;
}
