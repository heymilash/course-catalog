import Link from "next/link";
import { ArrowUpRight, Heart, Sparkles } from "lucide-react";
import { verifySession } from "@/lib/dal";
import { getI18n } from "@/lib/i18n";
import { favoriteCourses } from "@/lib/favorites";
import { FavoriteButton } from "@/components/FavoriteButton";
import CourseArtwork from "@/components/CourseArtwork";

export default async function FavoritesPage() {
  await verifySession("/favorites");
  const { locale } = await getI18n();
  const ru = locale === "ru";
  const courses = await favoriteCourses();
  if (courses === null) return <main className="shell workspace-page"><h1>Student account required</h1></main>;
  return <main id="main-content" className="shell workspace-page"><div className="workspace-hero favorite-hero"><div><span className="section-kicker"><Heart size={15} /> {ru ? "ВАША КОЛЛЕКЦИЯ" : "YOUR COLLECTION"}</span><h1>{ru ? <>Избранное <em>для вас.</em></> : <>Saved for <em>later.</em></>}</h1><p>{ru ? "Все курсы, которые вас заинтересовали, в одном месте." : "A little collection of the courses that caught your eye."}</p></div><div className="workspace-hero-art" aria-hidden="true"><span>♡</span><small>KEEP THE INSPIRATION</small></div></div>
    <div className="section-heading"><div><span className="section-kicker">{ru ? "ИЗБРАННЫЕ КУРСЫ" : "YOUR FAVORITES"}</span><h2>{ru ? "Сохранённые курсы" : "Your saved courses"}</h2></div><span className="count-pill">{courses.length} {ru ? "курсов" : "saved"}</span></div>
    {courses.length === 0 ? <div className="empty-state"><span className="empty-icon"><Heart size={25} /></span><h3>{ru ? "Пока здесь пусто" : "Nothing saved just yet"}</h3><p>{ru ? "Сохраняйте понравившиеся курсы, чтобы вернуться к ним позже." : "Save courses you love and come back whenever you’re ready."}</p><Link className="primary-action" href="/courses">{ru ? "Открыть каталог" : "Explore courses"} <ArrowUpRight size={17} /></Link></div> : <ul className="saved-grid">{courses.map(course => <li key={course.id} className="saved-card"><Link href={`/courses/${encodeURIComponent(course.id)}`} className="saved-card-link"><CourseArtwork id={course.id} /><div className="saved-card-content"><span className="section-kicker"><Sparkles size={13} /> {ru ? "ВАШ КУРС" : "YOUR COURSE"}</span><h3>{course.title}</h3><span>{ru ? "Подробнее" : "Explore course"} <ArrowUpRight size={16} /></span></div></Link><div className="saved-card-action"><FavoriteButton courseId={course.id} initial /></div></li>)}</ul>}
  </main>;
}
