import { Sparkles, Compass, MessageCircle, Search } from "lucide-react";
import { verifySession } from "@/lib/dal";
import { getI18n } from "@/lib/i18n";
import { AssistantForm } from "@/components/AssistantForm";

export default async function AssistantPage() {
  await verifySession("/assistant");
  const { locale } = await getI18n();
  const ru = locale === "ru";
  return <main id="main-content" className="shell workspace-page assistant-page">
    <div className="workspace-hero"><div><span className="section-kicker"><Sparkles size={15} /> {ru ? "ВАШ НАВИГАТОР ПО КУРСАМ" : "YOUR LEARNING COMPANION"}</span><h1>{ru ? <>Найдём ваш <em>следующий шаг.</em></> : <>Find your <em>next step.</em></>}</h1><p>{ru ? "Расскажите о своих интересах — помощник подскажет, что изучить, и поможет разобраться в каталоге." : "Tell us what sparks your curiosity. Your assistant can help you explore the catalog and find a place to start."}</p></div><div className="workspace-hero-art" aria-hidden="true"><span>✳</span><small>ASK. EXPLORE. LEARN.</small></div></div>
    <div className="assistant-layout"><section className="assistant-panel" aria-label={ru ? "Чат с помощником" : "Chat with assistant"}><div className="assistant-panel-title"><span className="assistant-avatar" aria-hidden="true">✳</span><div><h2>{ru ? "Помощник Course" : "Course assistant"}</h2><p>{ru ? "Исследуем каталог вместе" : "Let’s explore the catalog together"}</p></div></div><AssistantForm locale={locale} /></section>
      <aside className="assistant-aside"><span className="section-kicker">{ru ? "ЧТО Я УМЕЮ" : "HOW I CAN HELP"}</span><h2>{ru ? "Маленький вопрос. Большой шаг." : "A little help goes a long way."}</h2><div className="assistant-feature"><Compass /><div><strong>{ru ? "Подобрать направление" : "Find your direction"}</strong><p>{ru ? "Расскажите о своих интересах." : "Share the topics you’re curious about."}</p></div></div><div className="assistant-feature"><Search /><div><strong>{ru ? "Найти курс" : "Discover a course"}</strong><p>{ru ? "Ищите подходящие темы в каталоге." : "Search the subjects in our catalog."}</p></div></div><div className="assistant-feature"><MessageCircle /><div><strong>{ru ? "Ответить на вопрос" : "Ask a question"}</strong><p>{ru ? "Узнайте больше о доступных курсах." : "Learn more about what’s available."}</p></div></div></aside>
    </div>
  </main>;
}
