"use client";
import Link from "next/link";
import { ArrowUpRight, Search, Send, Sparkles, WandSparkles } from "lucide-react";
import { useEffect, useId, useRef, useState, useTransition } from "react";
import { askAssistant, type AssistantResult } from "@/app/assistant/actions";
import type { Locale } from "@/lib/translations";

type Kind = "recommend" | "search" | "ask";
type Message = { question: string; result: AssistantResult };

export function AssistantForm({ compact = false, locale = "en" }: { compact?: boolean; locale?: Locale }) {
  const ru = locale === "ru";
  const [kind, setKind] = useState<Kind>("ask");
  const [text, setText] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [pending, startTransition] = useTransition();
  const inputId = useId();
  const conversation = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const element = conversation.current;
    if (element) element.scrollTop = element.scrollHeight;
  }, [messages, pending]);
  const options: { value: Kind; label: string; icon: typeof Search }[] = [
    { value: "ask", label: ru ? "Спросить" : "Ask", icon: Sparkles },
    { value: "recommend", label: ru ? "Рекомендации" : "Recommend", icon: WandSparkles },
    { value: "search", label: ru ? "Поиск" : "Search", icon: Search },
  ];
  const guidance = {
    ask: {
      title: ru ? "Задайте вопрос о курсах" : "Ask a question about courses",
      description: ru ? "Расскажите, что хотите узнать, и я найду подходящие курсы." : "Tell me what you want to learn and I’ll find relevant courses.",
      examples: ru ? ["Как начать изучать frontend?", "Что изучить для работы с базами данных?"] : ["How do I start with frontend?", "What should I learn about databases?"],
      placeholder: ru ? "Задайте вопрос о курсах…" : "Ask a question about courses…",
    },
    recommend: {
      title: ru ? "Подберём курсы для вас" : "Get course recommendations",
      description: ru ? "Опишите свои интересы или цель, чтобы получить подборку курсов." : "Describe your interests or goals to get a selection of courses.",
      examples: ru ? ["Хочу изучать веб-разработку", "Интересуюсь базами данных"] : ["I want to learn web development", "I’m interested in databases"],
      placeholder: ru ? "Расскажите о ваших интересах…" : "Describe your interests…",
    },
    search: {
      title: ru ? "Найдите курс в каталоге" : "Search the course catalog",
      description: ru ? "Введите тему или название курса, чтобы увидеть результаты поиска." : "Enter a topic or course name to see matching courses.",
      examples: ru ? ["frontend", "базы данных"] : ["frontend", "databases"],
      placeholder: ru ? "Введите тему или название курса…" : "Enter a topic or course name…",
    },
  }[kind];
  function submit() {
    const question = text.trim();
    if (!question || question.length < (kind === "search" ? 2 : 3)) return;
    setText("");
    startTransition(async () => {
      const result = await askAssistant(kind, question);
      setMessages(previous => [...previous, { question, result }]);
    });
  }
  return <div className={`assistant-chat ${compact ? "assistant-chat-compact" : ""}`}>
    <div className="assistant-modes" aria-label={ru ? "Режим помощника" : "Assistant mode"}>
      {options.map(option => <button type="button" key={option.value} aria-pressed={kind === option.value} onClick={() => setKind(option.value)}><option.icon size={15} aria-hidden="true" />{option.label}</button>)}
    </div>
    <div ref={conversation} className="assistant-conversation" aria-live="polite" aria-relevant="additions text">
      <div className="assistant-message assistant-message-bot"><span className="assistant-avatar" aria-hidden="true">✳</span><div><strong>{guidance.title}</strong><p>{guidance.description}</p></div></div>
      {messages.length === 0 && <div className="assistant-suggestions"><span>{ru ? "Примеры запросов" : "TRY AN EXAMPLE"}</span>{guidance.examples.map(suggestion => <button type="button" key={suggestion} onClick={() => setText(suggestion)}>{suggestion} <ArrowUpRight size={14} aria-hidden="true" /></button>)}</div>}
      {messages.map((message, index) => <div className="assistant-exchange" key={`${index}-${message.question}`}><div className="assistant-message-user">{message.question}</div><div className="assistant-message assistant-message-bot"><span className="assistant-avatar" aria-hidden="true">✳</span><div className="assistant-answer">
        {message.result.error && <p role="alert">{message.result.error}</p>}
        {message.result.answer && <p>{message.result.answer}</p>}
        {message.result.items && message.result.items.length === 0 && <p>{ru ? "Подходящие курсы не найдены." : "No matching courses found."}</p>}
        {message.result.items && message.result.items.length > 0 && <ul>{message.result.items.map(item => <li key={item.courseId}><Link href={`/courses/${encodeURIComponent(item.courseId)}`}>{item.title ?? item.courseId}<ArrowUpRight size={14} aria-hidden="true" /></Link>{item.reason && <small>{item.reason}</small>}</li>)}</ul>}
      </div></div></div>)}
      {pending && <div className="assistant-typing" role="status">{ru ? "Подбираю ответ…" : "Finding an answer…"}</div>}
    </div>
    <form className="assistant-compose" onSubmit={event => { event.preventDefault(); submit(); }}>
      <label className="sr-only" htmlFor={inputId}>{ru ? "Сообщение помощнику" : "Message the assistant"}</label>
      <textarea id={inputId} value={text} onChange={event => setText(event.target.value)} onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} required minLength={kind === "search" ? 2 : 3} maxLength={kind === "search" ? 200 : 500} placeholder={guidance.placeholder} rows={2} />
      <button type="submit" disabled={pending} aria-label={ru ? "Отправить" : "Send message"}><Send size={18} aria-hidden="true" /></button>
    </form><p className="assistant-disclaimer">{ru ? "Ответы основаны на доступных курсах." : "Answers are based on the available catalog."}</p>
  </div>;
}
